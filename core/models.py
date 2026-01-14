from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    ROLE_CHOICES = (
        ('DOCTOR', 'Doctor'),
        ('PATIENT', 'Patient'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='PATIENT')
    # Making email unique is best practice for modern apps
    email = models.EmailField(unique=True)

    def __str__(self):
        return f"{self.username} ({self.role})"

class Availability(models.Model):
    # limit_choices_to ensures the admin panel/forms only show Doctors here
    doctor = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='doctor_slots',
        limit_choices_to={'role': 'DOCTOR'}
    )
    
    # Link to the patient who books the slot
    patient = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='patient_appointments',
        limit_choices_to={'role': 'PATIENT'}
    )
    
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)
    
    # Store when the appointment was actually booked
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Availabilities"
        # Prevent a doctor from having two slots at the exact same time
        unique_together = ('doctor', 'date', 'start_time')

    def __str__(self):
        status = "Booked" if self.is_booked else "Available"
        return f"Dr. {self.doctor.username} | {self.date} @ {self.start_time} | {status}"

class GoogleCalendarToken(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='google_token')
    token_json = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Google token for {self.user.username}"