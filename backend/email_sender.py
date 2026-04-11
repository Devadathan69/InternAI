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

def schedule_emails(user_id, bridge_url, selected_company_ids, contents, resume_path):
    from supabase_client import supabase
    
    def process_queue():
        print(f"[SERVICE] Background Bridge Queue Started for User {user_id}")
        for cid, content in zip(selected_company_ids, contents):
            try:
                company_res = supabase.table('companies').select('*').eq('id', cid).execute()
                if not company_res.data: continue
                company = company_res.data[0]
                
                log_res = supabase.table('email_logs').insert({
                    'user_id': user_id,
                    'company_id': cid,
                    'status': 'pending',
                    'generated_content': content
                }).execute()
                log_id = log_res.data[0]['id']
                
                subject = f"Internship Application - {company['name']}"
                
                t = threading.Thread(
                    target=send_real_email_job,
                    args=(log_id, bridge_url, company['email'], subject, content, resume_path)
                )
                t.daemon = True
                t.start()
            except Exception as e:
                print(f"[SERVICE] Queue error: {e}")
                
    # Start the queue processor in one background thread
    global_thread = threading.Thread(target=process_queue)
    global_thread.daemon = True
    global_thread.start()
