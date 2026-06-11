import os
import sys

# PyInstaller compatibility: Set working directory to the temp folder where bundled files are extracted
if getattr(sys, 'frozen', False):
    os.chdir(sys._MEIPASS)

import re
import json
import time
import difflib
import json
import google_auth_oauthlib.flow
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from ai import evaluate_post
from Email import send_notification_email
from avoid import is_spam

app = Flask(__name__)

# Load environment variables from .env file
if os.path.exists('.env'):
    with open('.env', 'r', encoding='utf-8') as f:
        for line in f:
            if '=' in line and not line.strip().startswith('#'):
                k, v = line.strip().split('=', 1)
                os.environ[k] = v

app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'default_fallback_key')

# Global list to store logs for the UI
global_logs = []

def add_log(msg):
    """Prints to the terminal AND saves to the global UI log stream."""
    print(msg, flush=True)
    global_logs.append(msg)

def is_duplicate(post_text, history_list):
    """Checks if the post_text is 85% or more similar to any post in the history_list."""
    for past_post in history_list:
        if difflib.SequenceMatcher(None, post_text, past_post).ratio() >= 0.85:
            return True
    return False

def save_json(filepath, data):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)

def clean_and_extract(content, keywords, ai_key, receiver_email, already_done_list, already_done_path):
    # Split the content by the marker "Feed post number " followed by digits or just "Feed post"
    posts_raw = re.split(r'Feed post(?: number \d+)?\n?', content)
    
    if len(posts_raw) > 1:
        posts = posts_raw[1:]
    else:
        posts = []

    final_data = []
    
    # Simple regex to extract emails
    email_regex = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')

    add_log(f"\n[{time.strftime('%H:%M:%S')}] --- Started Processing {len(posts)} Blocks of Text ---")
    
    for i, post in enumerate(posts, 1):
        add_log(f"\n[{time.strftime('%H:%M:%S')}] [Post {i}] Extracting data...")
        post = post.replace('Skip to Groups Members Card', '').strip()
        lines = post.split('\n')
        
        main_post_lines = []
        passed_header = False
        posted_date = "Unknown"
        
        for line in lines:
            line_stripped = line.strip()
            
            if not line_stripped:
                continue
                
            if line_stripped == 'Send':
                break
                
            if not passed_header:
                # Matches standard groups (ago • / Visible to anyone) and Feed/Search (1m •, 5h •, now •, etc.)
                date_match = re.search(r'^(now|\d+[smhdwy](o|r)?)\s*•', line_stripped)
                if 'Visible to anyone' in line_stripped or 'ago •' in line_stripped or date_match:
                    if date_match:
                        posted_date = date_match.group(1)
                    elif '•' in line_stripped:
                        posted_date = line_stripped.split('•')[0].strip()
                    passed_header = True
                    continue
                continue
                
            ui_elements = [
                'Like', 'Comment', 'Repost', '…more', 'Follow', 
                'timeline', 'See content credentials', 'Activate to view larger image,',
                'diagram, text', 'likesupportlove', 'likesupport', 'like', 'love', 'celebrate'
            ]
            
            if re.match(r'^\d+ (comment|comments|repost|reposts)$', line_stripped):
                continue
            if line_stripped.isdigit():
                continue
            if line_stripped in ui_elements:
                continue
            if line_stripped.startswith('View ') and 'graphic link' in line_stripped:
                continue
                
            main_post_lines.append(line_stripped)
            
        if main_post_lines:
            cleaned_post_text = '\n'.join(main_post_lines)
            
            # Find all emails in the text
            emails_found = email_regex.findall(cleaned_post_text)
            
            # Only store if at least one email is found
            if emails_found:
                add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] Found Emails: {emails_found}")
                
                # Check for spam/vendor/bench candidates BEFORE anything else
                is_spam_match, spam_word = is_spam(cleaned_post_text)
                if is_spam_match:
                    add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [!] SPAM DETECTED: Matched word '{spam_word}'. Skipping...")
                    continue
                
                # Fuzzy duplicate check
                if is_duplicate(cleaned_post_text, already_done_list):
                    add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [!] DUPLICATE DETECTED (Fuzzy Match >= 85%). Skipping...")
                    continue  # Skip processing entirely
                
                # Instantly save to history list and immediately to the file
                already_done_list.append(cleaned_post_text)
                save_json(already_done_path, already_done_list)
                add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [Saved] Added to already_done.json database instantly.")
                
                unique_emails = list(set(emails_found))
                email_str = ", ".join(unique_emails)
                
                # Check with AI if we have the key and keywords
                if ai_key and keywords:
                    add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] Sending to AI for evaluation...")
                    is_match, role = evaluate_post(cleaned_post_text, keywords, ai_key)
                    
                    if not is_match:
                        add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [-] AI Decision: REJECTED")
                        time.sleep(4)  # Rate limiting delay
                        continue  # AI rejected this post
                        
                    add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [+] AI Decision: ACCEPTED! Role: {role}")
                    
                    # AI accepted this post, let's send an email!
                    if not receiver_email.lower().endswith('@srimatech.com'):
                        add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [!] SECURITY BLOCK: Please add a Good Destination mail. Skipping email send.")
                        continue
                        
                    recruiter_email = unique_emails[0] if unique_emails else None
                    add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [>] Sending Email Notification...")
                    send_notification_email(
                        receiver_email, 
                        recruiter_email, 
                        role, 
                        cleaned_post_text
                    )
                    time.sleep(4)  # Rate limiting delay
                
                add_log(f"[{time.strftime('%H:%M:%S')}] [Post {i}] [*] Saving to main_data.json instantly...")
                post_data = {
                    "Post": i,
                    "Posted Date": posted_date,
                    "total Post": cleaned_post_text,
                    "Email id": email_str
                }
                final_data.append(post_data)
                
                # Save immediately to main_data.json
                save_json('main_data.json', final_data)

    return final_data

@app.route('/')
def index():
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    config_data = {}
    token_exists = False
    if local_app_data:
        config_path = os.path.join(local_app_data, 'Automation Linkedin Folder', 'config.json')
        token_path = os.path.join(local_app_data, 'Automation Linkedin Folder', 'token.json')
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
            except Exception:
                pass
        if os.path.exists(token_path):
            token_exists = True
    return render_template('index.html', config=config_data, token_exists=token_exists)

@app.route('/process', methods=['POST'])
def process():
    global global_logs
    global_logs.clear()  # Clear old logs when starting a new run
    
    data = request.json
    receiver_email = data.get('receiver_email')
    ai_key = data.get('ai_key', '')
    keywords = data.get('keywords', '')
    raw_text = data.get('raw_text', '')
    
    # Load already_done.json from LOCALAPPDATA
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    app_folder = os.path.join(local_app_data, 'Automation Linkedin Folder')
    os.makedirs(app_folder, exist_ok=True)
    already_done_path = os.path.join(app_folder, 'already_done.json')
    
    if os.path.exists(already_done_path):
        with open(already_done_path, 'r', encoding='utf-8') as f:
            already_done_list = json.load(f)
    else:
        already_done_list = []
    
    extracted_posts = clean_and_extract(raw_text, keywords, ai_key, receiver_email, already_done_list, already_done_path)
    
    return jsonify({
        "status": "success", 
        "message": f"Success! Found {len(extracted_posts)} posts containing emails. Data saved to main_data.json."
    })

@app.route('/stream_logs', methods=['GET'])
def stream_logs():
    # Return the current list of logs as JSON
    return jsonify({"logs": global_logs})

@app.route('/save_config', methods=['POST'])
def save_config():
    data = request.json
    
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    if not local_app_data:
        return jsonify({"status": "error", "message": "LOCALAPPDATA environment variable not found on this system."})
        
    folder_path = os.path.join(local_app_data, 'Automation Linkedin Folder')
    os.makedirs(folder_path, exist_ok=True)
    
    config_path = os.path.join(folder_path, 'config.json')
    
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)
        
    return jsonify({
        "status": "success", 
        "message": "Save Successful"
    })

CLIENT_SECRETS_FILE = "google.json"
SCOPES = ['https://www.googleapis.com/auth/gmail.send']

@app.route('/login')
def login():
    flow = google_auth_oauthlib.flow.Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES)
    flow.redirect_uri = url_for('oauth2callback', _external=True)
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent')
    session['state'] = state
    return redirect(authorization_url)

@app.route('/logout')
def logout():
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    if local_app_data:
        token_path = os.path.join(local_app_data, 'Automation Linkedin Folder', 'token.json')
        if os.path.exists(token_path):
            os.remove(token_path)
    return redirect(url_for('index'))

@app.route('/oauth2callback')
def oauth2callback():
    state = session['state']
    flow = google_auth_oauthlib.flow.Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES, state=state)
    flow.redirect_uri = url_for('oauth2callback', _external=True)
    
    authorization_response = request.url
    flow.fetch_token(authorization_response=authorization_response)
    credentials = flow.credentials
    
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    app_folder = os.path.join(local_app_data, 'Automation Linkedin Folder')
    os.makedirs(app_folder, exist_ok=True)
    token_path = os.path.join(app_folder, 'token.json')
    
    with open(token_path, 'w', encoding='utf-8') as token_file:
        token_file.write(credentials.to_json())
        
    return redirect(url_for('index'))

if __name__ == '__main__':
    import webbrowser
    import threading
    
    def open_browser():
        print(">>> Launching Browser UI <<<", flush=True)
        webbrowser.open_new("http://127.0.0.1:1111")
        
    # Wait 1.5 seconds for Flask to start, then open the browser automatically
    threading.Timer(1.5, open_browser).start()

    print(">>> FLASK SERVER STARTING. LOGS WILL APPEAR BELOW <<<", flush=True)
    # Running on port 1111 with reloader disabled so Windows terminal shows logs
    app.run(debug=True, use_reloader=False, port=1111)
