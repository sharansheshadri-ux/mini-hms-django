from django.urls import path
from . import views

urlpatterns = [
    # --- General / Home ---
    # Redirecting the root URL to signup as the starting point
    path('', views.signup_view, name='home'),

    # --- Authentication ---
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # --- Doctor Routes ---
    path('doctor/dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('doctor/availability/add/', views.add_availability, name='add_availability'),
    
    # Edit route: allows doctors to modify unbooked slots
    path(
        'doctor/availability/edit/<int:slot_id>/', 
        views.edit_availability, 
        name='edit_availability'
    ),
    
    # Delete route: using <int:slot_id> ensures only valid IDs reach the view
    path(
        'doctor/availability/delete/<int:slot_id>/', 
        views.delete_availability, 
        name='delete_availability'
    ),

    # --- Patient Routes ---
    path('patient/dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('patient/slots/', views.available_slots, name='available_slots'),
    path('patient/book/<int:slot_id>/', views.book_slot, name='book_slot'),

    # --- Google Calendar API Routes ---
    path('google/connect/', views.google_connect, name='google_connect'),
    path('google/callback/', views.google_callback, name='google_callback'),
]