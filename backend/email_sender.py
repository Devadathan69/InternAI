import smtplib
from email.message import EmailMessage
import os
import random
import threading
from datetime import datetime

def send_real_email_job(log_id, user_email, app_password, recipient_email, subject, content, resume_path):
    print(f"[SERVICE] Starting email job for {recipient_email} (Log: {log_id})")
    from supabase_client import supabase
    
    # Check if still pending
    log_res = supabase.table('email_logs').select('*').eq('id', log_id).execute()
    if not log_res.data or log_res.data[0]['status'] != 'pending':
        print(f"[SERVICE] Job {log_id} is no longer pending or doesn't exist.")
        return
        
    try:
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = user_email
        msg['To'] = recipient_email
        msg.set_content(content)
        
        if resume_path and os.path.exists(resume_path):
            with open(resume_path, 'rb') as f:
                pdf_data = f.read()
                pdf_name = os.path.basename(resume_path)
            msg.add_attachment(pdf_data, maintype='application', subtype='pdf', filename=pdf_name)
            
        print(f"[SERVICE] Connecting to SMTP for {recipient_email}...")
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(user_email, app_password)
        server.send_message(msg)
        server.quit()
        
        supabase.table('email_logs').update({'status': 'sent'}).eq('id', log_id).execute()
        print(f"[EMAIL SUCCESS] Sent to {recipient_email}")
    except Exception as e:
        error_msg = str(e)
        print(f"[EMAIL ERROR] Failed for {recipient_email}: {error_msg}")
        status_update = f'failed: {error_msg}'[:200] 
        supabase.table('email_logs').update({'status': status_update}).eq('id', log_id).execute()

def schedule_emails(user_id, user_email, app_password, selected_company_ids, contents, resume_path):
    from supabase_client import supabase
    
    def process_queue():
        print(f"[SERVICE] Background Queue Processor Started for User {user_id}")
        for cid, content in zip(selected_company_ids, contents):
            try:
                company_res = supabase.table('companies').select('*').eq('id', cid).execute()
                if not company_res.data:
                    print(f"[SERVICE] Company {cid} not found.")
                    continue
                company = company_res.data[0]
                
                log_res = supabase.table('email_logs').insert({
                    'user_id': user_id,
                    'company_id': cid,
                    'status': 'pending',
                    'generated_content': content
                }).execute()
                log_id = log_res.data[0]['id']
                
                subject = f"Internship Application - {company['name']}"
                
                # Immediate background task for this specific email
                t = threading.Thread(
                    target=send_real_email_job,
                    args=(log_id, user_email, app_password, company['email'], subject, content, resume_path)
                )
                t.daemon = True # Ensure thread doesn't block shutdown
                t.start()
            except Exception as e:
                print(f"[SERVICE] Queue error for company {cid}: {e}")
                
    # Start the queue processor in one background thread
    global_thread = threading.Thread(target=process_queue)
    global_thread.daemon = True
    global_thread.start()
