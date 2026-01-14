import json
import smtplib
from email.message import EmailMessage

def send_email(event, context):
    # 1. Parse the incoming request (Handles both stringified and dict bodies)
    try:
        body = event.get('body', '{}')
        if isinstance(body, str):
            body = json.loads(body)
    except Exception:
        return {"statusCode": 400, "body": json.dumps({"error": "Invalid JSON format"})}

    email_type = body.get('type')
    to_email = body.get('to_email')
    email_context = body.get('context', {})

    if not to_email:
        return {"statusCode": 400, "body": json.dumps({"error": "Recipient email (to_email) is required"})}

    msg = EmailMessage()

    # 2. Email Templates Logic
    if email_type == 'SIGNUP_WELCOME':
        msg['Subject'] = 'Welcome to HMS'
        username = email_context.get('username', 'User')
        msg.set_content(f"Hi {username},\n\nWelcome! Your account has been created successfully.")

    elif email_type == 'LOGIN_ALERT':
        msg['Subject'] = 'New Login Detected'
        username = email_context.get('username', 'User')
        msg.set_content(f"Hi {username},\n\nA new login was detected for your Mini HMS account. If this wasn't you, please change your password immediately.")

    elif email_type == 'BOOKING_CONFIRMATION':
        msg['Subject'] = 'Appointment Confirmed'
        doctor = email_context.get('doctor')
        if doctor:
            msg.set_content(
                f"Your appointment is confirmed.\n\n"
                f"Doctor: {doctor}\n"
                f"Date: {email_context.get('date')}\n"
                f"Time: {email_context.get('time')}\n"
            )
        else:
            msg.set_content('Your appointment has been successfully booked.')

    else:
        return {
            "statusCode": 400,
            "body": json.dumps({"message": f"Invalid email type: {email_type}"})
        }

    # 3. SMTP Configuration
    # NOTE: Move these to environment variables (AWS Lambda/Serverless) for security!
    SENDER_EMAIL = 'sharansheshadri123@gmail.com'
    SENDER_PASSWORD = 'dzre yunz pjes mkpx' 

    msg['From'] = SENDER_EMAIL
    msg['To'] = to_email

    # 4. Sending the Email via Gmail SMTP
    try:
        # Port 587 is standard for STARTTLS
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()  
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        # Logging error to cloud logs (e.g., CloudWatch)
        print(f"SMTP Error: {str(e)}") 
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Failed to send email", "details": str(e)})
        }

    return {
        "statusCode": 200,
        "body": json.dumps({"message": "Email sent successfully"})
    }