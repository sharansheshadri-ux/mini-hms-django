import os
import json
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from datetime import datetime

# 1. Path Configuration
# This looks for 'credentials.json' (the file you download from Google Cloud Console)
# inside your 'core' app folder.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT_SECRETS_FILE = os.path.join(BASE_DIR, 'core', 'credentials.json')

# 2. Scopes Definition
# 'calendar' gives full access; 'calendar.events' is more restricted. 
# Using 'calendar' ensures we don't run into permission issues during sync.
SCOPES = ['https://www.googleapis.com/auth/calendar']

def get_oauth_flow():
    """
    Initializes the Google OAuth 2.0 flow using the client secrets file.
    The redirect_uri MUST match what you entered in the Google Cloud Console.
    """
    if not os.path.exists(CLIENT_SECRETS_FILE):
        raise FileNotFoundError(
            f"Missing {CLIENT_SECRETS_FILE}. Please download your OAuth client "
            f"JSON from Google Cloud Console and place it in the core folder."
        )

    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri='http://127.0.0.1:8000/google/callback/'
    )
    return flow

def build_calendar_service(token_json):
    """
    Creates a Google Calendar service instance using the JSON token stored in your database.
    """
    credentials = Credentials(
        token=token_json.get('token'),
        refresh_token=token_json.get('refresh_token'),
        token_uri=token_json.get('token_uri'),
        client_id=token_json.get('client_id'),
        client_secret=token_json.get('client_secret'),
        scopes=token_json.get('scopes'),
    )

    # Build the service using the Calendar API v3
    service = build('calendar', 'v3', credentials=credentials)
    return service

def create_calendar_event(service, title, description, start_dt, end_dt):
    """
    Inserts a new event into the user's primary Google Calendar.
    start_dt and end_dt must be ISO formatted strings: 'YYYY-MM-DDTHH:MM:SS'
    """
    event_body = {
        'summary': title,
        'description': description,
        'start': {
            'dateTime': start_dt,  
            'timeZone': 'Asia/Kolkata', # Change this if your clinic is in a different zone
        },
        'end': {
            'dateTime': end_dt,    
            'timeZone': 'Asia/Kolkata',
        },
        'reminders': {
            'useDefault': True,
        },
    }

    try:
        # insert() sends the data, execute() runs the command
        event_result = service.events().insert(calendarId='primary', body=event_body).execute()
        return event_result
    except Exception as e:
        print(f"Error creating calendar event: {e}")
        return None