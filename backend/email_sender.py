import smtplib
from email.message import EmailMessage
import os
import random
from datetime import datetime, timedelta
from extensions import scheduler

def send_real_email_job(log_id, user_email, app_password, recipient_email, subject, content, resume_path):
    from app import app
    with app.app_context():
        from supabase_client import supabase
        log_res = supabase.table('email_logs').select('*').eq('id', log_id).execute()
        if not log_res.data or log_res.data[0]['status'] != 'pending':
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
                
            server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
            server.login(user_email, app_password)
            server.send_message(msg)
            server.quit()
            
            supabase.table('email_logs').update({'status': 'sent'}).eq('id', log_id).execute()
        except Exception as e:
            print(f"Failed to send email to {recipient_email}: {e}")
            supabase.table('email_logs').update({'status': 'failed'}).eq('id', log_id).execute()

def schedule_emails(user_id, user_email, app_password, selected_company_ids, contents, resume_path):
    from app import app
    with app.app_context():
        from supabase_client import supabase
        
        delay_seconds = random.randint(60, 120)
        current_offset = 0
        
        for cid, content in zip(selected_company_ids, contents):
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
            
            run_date = datetime.now() + timedelta(seconds=current_offset)
            subject = f"Internship Application - {company['name']}"
            
            scheduler.add_job(
                id=f'email_{log_id}',
                func=send_real_email_job,
                args=[log_id, user_email, app_password, company['email'], subject, content, resume_path],
                trigger='date',
                run_date=run_date
            )
            
            current_offset += delay_seconds
