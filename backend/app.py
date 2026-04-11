import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

from supabase_client import supabase
from scraper import run_scraper_task
from resume_parser import parse_resume_pdf
from ai_generator import generate_email_content
from email_sender import schedule_emails

load_dotenv()

app = Flask(__name__)
# Enable CORS for the Vercel frontend and local development
CORS(app, supports_credentials=True, origins=["https://intern-ai-agent.vercel.app", "http://localhost:5173"])

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok", "message": "Server is awake"}), 200

def verify_token(req):
    auth_header = req.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None, "Missing Authorization Header"
    
    token = auth_header.split(" ")[1]
    if not supabase:
        return None, "Supabase Client not configured in Backend."
        
    try:
        user_res = supabase.auth.get_user(token)
        if user_res and user_res.user:
            return user_res.user, None
        return None, "Invalid token"
    except Exception as e:
        return None, str(e)

@app.route('/api/companies', methods=['GET'])
def get_companies():
    user, err = verify_token(request)
    if err: return jsonify({"error": err}), 401
    
    try:
        res = supabase.table('companies').select('*').execute()
        return jsonify({"success": True, "data": res.data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    user, err = verify_token(request)
    if err: return jsonify({"error": err}), 401
    
    try:
        # Simplistic counts
        sent_res = supabase.table('email_logs').select('id', count='exact').eq('user_id', user.id).eq('status', 'sent').execute()
        pend_res = supabase.table('email_logs').select('id', count='exact').eq('user_id', user.id).eq('status', 'pending').execute()
        fail_res = supabase.table('email_logs').select('id', count='exact').eq('user_id', user.id).eq('status', 'failed').execute()
        
        return jsonify({
            "success": True, 
            "stats": {
                "sent": getattr(sent_res, 'count', 0),
                "pending": getattr(pend_res, 'count', 0),
                "failed": getattr(fail_res, 'count', 0)
            }
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/upload_resume', methods=['POST'])
def upload_resume_api():
    user, err = verify_token(request)
    if err: return jsonify({"error": err}), 401
    
    if 'resume' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['resume']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and file.filename.endswith('.pdf'):
        os.makedirs('uploads', exist_ok=True)
        filepath = os.path.join('uploads', f"{user.id}_{file.filename}")
        file.save(filepath)
        
        parsed_data = parse_resume_pdf(filepath)
        
        supabase.table('resumes').insert({
            'user_id': user.id,
            'file_path': filepath,
            'parsed_text': parsed_data.get('raw_text', ''),
            'name': parsed_data.get('name', 'Unknown'),
            'skills': parsed_data.get('skills', ''),
            'projects': parsed_data.get('projects', '')
        }).execute()
        
        return jsonify({'success': True, 'message': 'Resume parsed', 'data': parsed_data})
    
    return jsonify({'error': 'Invalid file'}), 400

@app.route('/api/scrape', methods=['POST'])
def scrape_api():
    user, err = verify_token(request)
    if err: return jsonify({"error": err}), 401
    
    success, msg = run_scraper_task()
    return jsonify({'success': success, 'message': msg})

@app.route('/api/queue_emails', methods=['POST', 'OPTIONS'])
def queue_emails_api():
    if request.method == 'OPTIONS':
        return jsonify({'status': 'ok'}), 200
    user, err = verify_token(request)
    if err: return jsonify({"error": err}), 401
    
    data = request.json
    bridge_url = data.get('bridge_url')
    
    company_ids = data.get('company_ids', [])
    duration = data.get('duration')
    dates = data.get('dates')
    gemini_key = data.get('gemini_api_key')
    
    # Academic info passed directly from frontend
    full_name = data.get('full_name')
    college = data.get('college')
    branch = data.get('branch')
    year = data.get('year_of_study')
    
    if not bridge_url or not company_ids or not gemini_key:
        return jsonify({'success': False, 'error': 'Missing Bridge URL, Gemni Key or Companies'}), 400
        
    # Get user's latest resume
    resumes = supabase.table('resumes').select('*').eq('user_id', user.id).order('id', desc=True).limit(1).execute()
    if not resumes.data:
        return jsonify({'success': False, 'error': 'Please upload a resume first.'}), 400
    resume = resumes.data[0]
    
    generated_contents = []
    valid_company_ids = []
    
    # Inject academic info into resume object for generator
    resume['college'] = college
    resume['branch'] = branch
    resume['year'] = year
    resume['name'] = full_name or resume.get('name')

    import time
    print(f"[SERVICE] Generating emails for {len(company_ids)} companies...")
    for i, cid in enumerate(company_ids):
        company_res = supabase.table('companies').select('*').eq('id', cid).execute()
        company = company_res.data[0] if company_res.data else None
        
        if company and company.get('email'):
            print(f"[SERVICE] ({i+1}/{len(company_ids)}) Generating for {company['name']}...")
            # Generate email
            content = generate_email_content(resume, company, dates, duration, gemini_key)
            if not content.startswith("Error"):
                generated_contents.append(content)
                valid_company_ids.append(cid)
            else:
                print(f"[SERVICE] AI Failed for {company['name']}: {content}")
            
            # Rate limit protection (stagger generation)
            if i < len(company_ids) - 1:
                time.sleep(1.5)
            
    if not valid_company_ids:
        print(f"No valid emails or content generated for companies: {company_ids}")
        return jsonify({'success': False, 'error': 'Failed generating content or no valid emails.'}), 400
        
    schedule_emails(
        user.id, 
        bridge_url, 
        valid_company_ids,
        generated_contents,
        resume.get('file_path')
    )
    
    return jsonify({'success': True, 'message': f'Queued {len(valid_company_ids)} emails for sending.'})

@app.route('/api/preview_email', methods=['POST', 'OPTIONS'])
def preview_email_api():
    if request.method == 'OPTIONS':
        return jsonify({'status': 'ok'}), 200
    user, err = verify_token(request)
    if err: return jsonify({"error": err}), 401
    
    data = request.json
    company_id = data.get('company_id')
    gemini_key = data.get('gemini_api_key')
    duration = data.get('duration')
    dates = data.get('dates')
    full_name = data.get('full_name')
    college = data.get('college')
    branch = data.get('branch')
    year = data.get('year_of_study')
    
    if not company_id or not gemini_key:
        return jsonify({'success': False, 'error': 'Missing Company ID or Gemini Key'}), 400
        
    resumes = supabase.table('resumes').select('*').eq('user_id', user.id).order('id', desc=True).limit(1).execute()
    if not resumes.data:
        return jsonify({'success': False, 'error': 'Please upload a resume first.'}), 400
    resume = resumes.data[0]
    
    company_res = supabase.table('companies').select('*').eq('id', company_id).execute()
    company = company_res.data[0] if company_res.data else None
    
    if not company:
        return jsonify({'success': False, 'error': 'Company not found'}), 404
        
    # Inject academic info
    resume['college'] = college
    resume['branch'] = branch
    resume['year'] = year
    resume['name'] = full_name or resume.get('name')

    try:
        content = generate_email_content(resume, company, dates, duration, gemini_key)
        if content.startswith("Error"):
            return jsonify({'success': False, 'error': content}), 500
        return jsonify({'success': True, 'content': content})
    except Exception as e:
        print(f"Internal Error in preview_email: {e}")
        return jsonify({'success': False, 'error': f"Internal Server Error: {str(e)}"}), 500


@app.route('/api/email_history', methods=['GET'])
def email_history_api():
    user, err = verify_token(request)
    if err: return jsonify({"error": err}), 401
    
    try:
        # Join email_logs with companies
        res = supabase.table('email_logs').select('*, companies(name, email)').eq('user_id', user.id).order('timestamp', desc=True).execute()
        return jsonify({'success': True, 'data': res.data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
