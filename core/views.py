import json
from datetime import datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.utils.timezone import now
from django.db import transaction
from django.http import HttpResponse
from django.contrib import messages

# Models and Utility Clients
from .models import User, Availability, GoogleCalendarToken
from .email_client import send_email_notification
from .google_calendar import (
    get_oauth_flow, 
    build_calendar_service, 
    create_calendar_event
)

# --- 1. Authentication Views ---

def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        role = request.POST.get('role')
        email = request.POST.get('email')

        user = User.objects.create_user(
            username=username,
            password=password,
            email=email
        )
        user.role = role
        user.save()

        try:
            send_email_notification(
                "SIGNUP_WELCOME",
                to_email=user.email,
                context={"username": user.username}
            )
        except Exception as e:
            print(f"ERROR: Signup Email failed: {e}")

        return redirect('login')

    return render(request, 'core/signup.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            try:
                send_email_notification(
                    "LOGIN_ALERT",
                    to_email=user.email,
                    context={"username": user.username}
                )
            except Exception as e:
                print(f"DEBUG: Login email failed: {e}")

            return redirect('doctor_dashboard' if user.role == 'DOCTOR' else 'patient_dashboard')
            
    return render(request, 'core/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


# --- 2. Doctor Dashboard & Availability Management ---

@login_required
def doctor_dashboard(request):
    if request.user.role != 'DOCTOR': 
        return redirect('login')

    # Unbooked slots (can be deleted/edited)
    available_slots = Availability.objects.filter(
        doctor=request.user,
        is_booked=False
    ).order_by('date', 'start_time')

    # Booked appointments (read-only tasks)
    booked_slots = Availability.objects.filter(
        doctor=request.user,
        is_booked=True
    ).select_related('patient').order_by('date', 'start_time')

    return render(request, 'core/doctor_dashboard.html', {
        'available_slots': available_slots,
        'booked_slots': booked_slots,
        'total_slots_count': available_slots.count() + booked_slots.count(),
        'booked_slots_count': booked_slots.count(),
    })


@login_required
def add_availability(request):
    if request.user.role != 'DOCTOR': 
        return redirect('login')
    
    if request.method == 'POST':
        Availability.objects.create(
            doctor=request.user,
            date=request.POST.get('date'),
            start_time=request.POST.get('start_time'),
            end_time=request.POST.get('end_time')
        )
        messages.success(request, "Availability slot added successfully.")
        return redirect('doctor_dashboard')
    
    context = {'today': now().date().isoformat()}
    return render(request, 'core/add_availability.html', context)


@login_required
def edit_availability(request, slot_id):
    """Allows doctors to update time/date of unbooked slots."""
    if request.user.role != 'DOCTOR':
        return redirect('login')

    slot = get_object_or_404(Availability, id=slot_id, doctor=request.user)

    # Security check: Don't allow editing if already booked
    if slot.is_booked:
        messages.error(request, "This slot is already booked and cannot be edited.")
        return redirect('doctor_dashboard')

    if request.method == 'POST':
        slot.date = request.POST.get('date')
        slot.start_time = request.POST.get('start_time')
        slot.end_time = request.POST.get('end_time')
        slot.save()
        messages.success(request, "Slot updated successfully.")
        return redirect('doctor_dashboard')

    return render(request, 'core/edit_availability.html', {
        'slot': slot,
        'today': now().date().isoformat()
    })


@login_required
def delete_availability(request, slot_id):
    if request.user.role != 'DOCTOR':
        return redirect('login')

    slot = get_object_or_404(Availability, id=slot_id, doctor=request.user)

    if slot.is_booked:
        messages.error(request, "Cannot delete a booked slot.")
        return redirect('doctor_dashboard')

    slot.delete()
    messages.success(request, "Slot removed successfully.")
    return redirect('doctor_dashboard')


# --- 3. Patient Dashboard & Booking ---

@login_required
def patient_dashboard(request):
    if request.user.role != 'PATIENT': 
        return redirect('login')
    return render(request, 'core/patient_dashboard.html')


@login_required
def available_slots(request):
    if request.user.role != 'PATIENT': 
        return redirect('login')

    current_time = now()
    slots = Availability.objects.filter(
        is_booked=False,
        date__gte=current_time.date()
    ).select_related('doctor').order_by('date', 'start_time')

    filtered_slots = [
        slot for slot in slots 
        if slot.date > current_time.date() or slot.start_time > current_time.time()
    ]

    return render(request, 'core/available_slots.html', {'slots': filtered_slots})


@login_required
def book_slot(request, slot_id):
    if request.user.role != 'PATIENT':
        return redirect('login')

    # Atomic transaction with row-level locking (prevents double-booking)
    with transaction.atomic():
        slot = get_object_or_404(Availability.objects.select_for_update(), id=slot_id)
        
        if slot.is_booked:
            messages.error(request, "This slot was just taken by another patient.")
            return redirect('available_slots')
        
        slot.patient = request.user
        slot.is_booked = True
        slot.save()

    # Async Notifications (Email & Google)
    try:
        send_email_notification(
            "BOOKING_CONFIRMATION",
            to_email=request.user.email,
            context={
                "doctor": slot.doctor.username,
                "date": str(slot.date),
                "time": f"{slot.start_time} - {slot.end_time}"
            }
        )
    except Exception as e:
        print(f"Email Error: {e}")

    try:
        st = datetime.combine(slot.date, slot.start_time)
        et = datetime.combine(slot.date, slot.end_time)
        if st == et:
            et = st + timedelta(minutes=30)
        
        start_iso, end_iso = st.isoformat(), et.isoformat()

        # Sync Patient Calendar
        p_token = GoogleCalendarToken.objects.filter(user=request.user).first()
        if p_token:
            p_service = build_calendar_service(p_token.token_json)
            create_calendar_event(p_service, f"Dr. {slot.doctor.username}", "HMS Consultation", start_iso, end_iso)

        # Sync Doctor Calendar
        d_token = GoogleCalendarToken.objects.filter(user=slot.doctor).first()
        if d_token:
            d_service = build_calendar_service(d_token.token_json)
            create_calendar_event(d_service, f"Patient: {request.user.username}", "HMS Patient", start_iso, end_iso)

    except Exception as e:
        print(f"Calendar Sync Error: {e}")

    return render(request, 'core/booking_success.html', {'slot': slot})


# --- 4. Google Calendar OAuth ---

@login_required
def google_connect(request):
    flow = get_oauth_flow()
    authorization_url, _ = flow.authorization_url(access_type='offline', prompt='consent')
    return redirect(authorization_url)


@login_required
def google_callback(request):
    flow = get_oauth_flow()
    flow.fetch_token(authorization_response=request.build_absolute_uri())
    credentials = flow.credentials
    
    token_data = {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }
    
    GoogleCalendarToken.objects.update_or_create(
        user=request.user, 
        defaults={'token_json': token_data}
    )
    
    return redirect('doctor_dashboard' if request.user.role == 'DOCTOR' else 'patient_dashboard')