import os
import base64
from email.message import EmailMessage
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

def send_notification_email(receiver_email, recruiter_email, role, post_content):
    """
    Sends an email notification via Gmail API.
    Includes the recruiter's email as the Reply-To address.
    """
    if not receiver_email:
        print("Receiver email missing. Skipping notification.")
        return False
        
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    token_path = os.path.join(local_app_data, 'Automation Linkedin Folder', 'token.json')
    
    if not os.path.exists(token_path):
        print("Google OAuth token.json not found! Please login via the UI first.")
        return False
        
    try:
        creds = Credentials.from_authorized_user_file(token_path)
        
        # Aggressively force token refresh before EVERY single email as requested
        print("Refreshing the token...")
        creds.refresh(Request())
        
        # Save the refreshed token back to disk so we don't lose the new access token
        with open(token_path, 'w', encoding='utf-8') as token_file:
            token_file.write(creds.to_json())
            
        service = build('gmail', 'v1', credentials=creds)
        
        msg = EmailMessage()
        
        # Generate unique ID: Month, Day, Hour, Minute, Second (e.g., 0610143045)
        unique_id = datetime.now(timezone.utc).strftime("%m%d%H%M%S")
        
        msg['Subject'] = f"{{Linkedin }} New Job Found : Role [ {role} ] & ID [{unique_id}]"
        msg['To'] = receiver_email
        
        # Set the Reply-To header so the user can reply directly to the recruiter
        if recruiter_email:
            msg.add_header('Reply-To', recruiter_email)
            
        # The body of the email is the raw post content
        msg.set_content(post_content)
        
        encoded_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        create_message = {'raw': encoded_message}
        
        service.users().messages().send(userId="me", body=create_message).execute()
        print(f"Email sent successfully via Gmail API for role: {role}")
        return True
        
    except Exception as e:
        print(f"Failed to send email via Gmail API: {e}")
        return False
