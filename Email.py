import os
import smtplib
import base64
from email.message import EmailMessage
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

def send_notification_email(sender_email, app_password, receiver_email, recruiter_email, role, post_content):
    """
    Sends an email notification via Gmail SMTP.
    Includes the recruiter's email as the Reply-To address.
    """
    if not sender_email or not app_password or not receiver_email:
        print("Email credentials missing. Skipping notification.")
        return False
        
    msg = EmailMessage()
    
    # Generate unique ID: Month, Day, Hour, Minute, Second (e.g., 0610143045)
    unique_id = datetime.now(timezone.utc).strftime("%m%d%H%M%S")
    
    msg['Subject'] = f"{{Linkedin }} New Job Found : Role [ {role} ] & ID [{unique_id}]"
    msg['From'] = sender_email
    msg['To'] = receiver_email
    
    # Set the Reply-To header so the user can reply directly to the recruiter
    if recruiter_email:
        msg.add_header('Reply-To', recruiter_email)
        
    # The body of the email is the raw post content
    msg.set_content(post_content)
    
    token_path = r"C:\Users\Palle\AppData\Local\DICE\tokens.json"
    
    # Try using Gmail API first
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path)
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
                
            service = build('gmail', 'v1', credentials=creds)
            encoded_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            create_message = {'raw': encoded_message}
            
            service.users().messages().send(userId="me", body=create_message).execute()
            print(f"Email sent successfully via Gmail API for role: {role}")
            return True
        except Exception as e:
            print(f"Gmail API failed ({e}), falling back to SMTP...")
            
    # Fallback to standard SMTP
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(sender_email, app_password)
            smtp.send_message(msg)
        print(f"Email sent successfully via SMTP for role: {role}")
        return True
    except Exception as e:
        print(f"Failed to send email via both methods: {e}")
        return False
