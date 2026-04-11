import base64
import requests
import threading
import os

def send_real_email_job(log_id, bridge_url, recipient_email, subject, content, resume_path):
    print(f"[SERVICE] Starting Bridge job for {recipient_email} (Log: {log_id})")
    from supabase_client import supabase
    
    # Check if still pending
    log_res = supabase.table('email_logs').select('*').eq('id', log_id).execute()
    if not log_res.data or log_res.data[0]['status'] != 'pending':
        return
        
    try:
        payload = {
            "to": recipient_email,
            "subject": subject,
            "body": content
        }
        
        if resume_path and os.path.exists(resume_path):
            with open(resume_path, 'rb') as f:
                payload["attachment"] = base64.b64encode(f.read()).decode('utf-8')
                payload["filename"] = os.path.basename(resume_path)
            
        print(f"[SERVICE] Sending POST to Google Bridge at {bridge_url[:30]}...")
        response = requests.post(bridge_url, json=payload, timeout=30)
        
        if response.status_code == 200:
            supabase.table('email_logs').update({'status': 'sent'}).eq('id', log_id).execute()
            print(f"[EMAIL SUCCESS] Sent to {recipient_email} via Bridge")
        else:
            raise Exception(f"Bridge returned {response.status_code}: {response.text}")
            
    except Exception as e:
        error_msg = str(e)
        print(f"[EMAIL ERROR] Bridge failed for {recipient_email}: {error_msg}")
        status_update = f'failed: {error_msg}'[:200] 
        supabase.table('email_logs').update({'status': status_update}).eq('id', log_id).execute()

def schedule_emails(user_id, bridge_url, company_ids, resume, dates, duration, gemini_key):
    from supabase_client import supabase
    from ai_generator import generate_email_content
    import time
    
    def process_queue():
        print(f"[SERVICE] Background Generation & Queue Started for User {user_id}")
        for i, cid in enumerate(company_ids):
            try:
                company_res = supabase.table('companies').select('*').eq('id', cid).execute()
                if not company_res.data: continue
                company = company_res.data[0]
                
                if not company.get('email'):
                    continue
                
                # Insert pending log to show something on UI
                log_res = supabase.table('email_logs').insert({
                    'user_id': user_id,
                    'company_id': cid,
                    'status': 'generating...',
                    'generated_content': 'AI is currently writing the email...'
                }).execute()
                log_id = log_res.data[0]['id']
                
                print(f"[SERVICE] ({i+1}/{len(company_ids)}) Generating for {company['name']}...")
                content = generate_email_content(resume, company, dates, duration, gemini_key)
                
                if content.startswith("Error"):
                    print(f"[SERVICE] AI Failed for {company['name']}: {content}")
                    supabase.table('email_logs').update({'status': f'failed: {content}'[:200]}).eq('id', log_id).execute()
                else:
                    # Update log with generated content and set to pending
                    supabase.table('email_logs').update({
                        'status': 'pending',
                        'generated_content': content
                    }).eq('id', log_id).execute()
                    
                    subject = f"Internship Application - {company['name']}"
                    
                    # Spawn thread to send email
                    t = threading.Thread(
                        target=send_real_email_job,
                        args=(log_id, bridge_url, company['email'], subject, content, resume.get('file_path'))
                    )
                    t.daemon = True
                    t.start()

                # Rate limit protection
                if i < len(company_ids) - 1:
                    time.sleep(1.5)
                    
            except Exception as e:
                print(f"[SERVICE] Queue error for company {cid}: {e}")
                
    # Start the queue processor in one background thread
    global_thread = threading.Thread(target=process_queue)
    global_thread.daemon = True
    global_thread.start()
