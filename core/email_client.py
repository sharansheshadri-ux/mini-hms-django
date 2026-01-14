import requests

# This URL points to your local Serverless offline service (port 3000)
# When you deploy to production (AWS), change this to your actual API Gateway URL
EMAIL_SERVICE_URL = "http://localhost:3000/dev/send-email"

def send_email_notification(email_type, to_email, context=None):
    """
    Sends a POST request to the serverless email service.
    
    :param email_type: 'SIGNUP_WELCOME', 'LOGIN_ALERT', or 'BOOKING_CONFIRMATION'
    :param to_email: Recipient's email address
    :param context: Dict containing data like username, doctor, date, etc.
    """
    payload = {
        "type": email_type,
        "to_email": to_email,
        "context": context or {}
    }
    
    try:
        # Timeout is critical: if your email service is slow, 
        # we don't want the Django user waiting forever.
        response = requests.post(EMAIL_SERVICE_URL, json=payload, timeout=3)
        
        # Returns True if the Lambda service says "Sent" (200 OK)
        return response.status_code == 200
        
    except requests.exceptions.RequestException as e:
        # This will show up in your Django terminal for debugging
        print(f"Email service connection error: {e}")
        return False