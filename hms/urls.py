from django.contrib import admin
from django.urls import path, include
from core import views  # Import core views to access signup_view

urlpatterns = [
    # Admin Panel
    path('admin/', admin.site.urls),
    
    # Homepage: Redirects the root URL (http://127.0.0.1:8000/) to the signup page
    path('', views.signup_view, name='home'), 
    
    # App-specific URLs: Includes all patterns from core/urls.py
    path('', include('core.urls')), 
]