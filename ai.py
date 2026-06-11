import requests
import json
import time

def evaluate_post(post_text, technologies, api_key):
    """
    Sends the post to the AI to determine if it is a valid hiring post
    for the specified technologies.
    """
    if not api_key:
        print("No API key provided.")
        return False, ""
        
    url = "https://api.groq.com/openai/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    system_prompt = f"""You are an expert IT Recruiter assistant. 
The user is looking ONLY for jobs where the PRIMARY JOB TITLE or CORE ROLE directly matches one of these specific target roles: {technologies}. 

Analyze the provided LinkedIn post and determine if it passes ALL of these strict criteria:
1. The PRIMARY JOB TITLE or CORE ROLE of the hiring post MUST strongly match one of the exact roles listed above. DO NOT accept random roles (like 'RegOps Lead' or 'Infrastructure Automation Engineer') just because they happen to list one of the target technologies (like 'Python' or 'DevOps') as a secondary skill in the bullet points! The core focus of the job must be a direct match to the user's list.
2. It is a genuine HIRING opportunity for the specified roles.
3. The job MUST be located IN the USA. Reject jobs that are hiring for "USA shift timings", "USA bench sales", or offshore positions.
4. Reject ANY posts that are offering services, selling candidates, or sharing a "Hotlist" / "bench" of available consultants. We only want posts from people who are HIRING.

If it fails ANY criteria, reply ONLY with the exact word "NO".
If it passes ALL criteria, reply with "YES:" followed by the exact Job Title/Role (e.g., "YES: Pega Architect" or "YES: Senior Python Developer")."""

    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": post_text}
        ],
        "temperature": 0.1
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            reply = data['choices'][0]['message']['content'].strip().upper()
            
            # Parse the response for YES and the job role
            if "YES:" in reply:
                role = reply.split("YES:")[1].strip()
                return True, role
            elif "YES" in reply:
                return True, "Unknown Role"
            return False, ""
        else:
            print(f"API Error {response.status_code}: {response.text}")
            return False, ""
            
    except Exception as e:
        print(f"Exception during AI call: {e}")
        return False, ""
