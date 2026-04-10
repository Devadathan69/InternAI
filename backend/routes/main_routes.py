import os
from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import Company, Resume, EmailLog, User
from extensions import db

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    companies = Company.query.all()
    resume = Resume.query.filter_by(user_id=current_user.id).order_by(Resume.id.desc()).first()
    sent_emails = EmailLog.query.filter_by(user_id=current_user.id, status='sent').count()
    pending_emails = EmailLog.query.filter_by(user_id=current_user.id, status='pending').count()
    failed_emails = EmailLog.query.filter_by(user_id=current_user.id, status='failed').count()
    
    return render_template('dashboard.html', 
                          companies=companies, 
                          resume=resume,
                          stats={'sent': sent_emails, 'pending': pending_emails, 'failed': failed_emails})

@main_bp.route('/admin')
@login_required
def admin():
    if current_user.role != 'admin':
        flash('Access denied. Admins only.', 'danger')
        return redirect(url_for('main.dashboard'))
        
    users = User.query.all()
    emails = EmailLog.query.order_by(EmailLog.timestamp.desc()).all()
    return render_template('admin.html', users=users, emails=emails)
    
@main_bp.route('/api/upload_resume', methods=['POST'])
@login_required
def upload_resume():
    if 'resume' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['resume']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and file.filename.endswith('.pdf'):
        filename = secure_filename(file.filename)
        os.makedirs('uploads', exist_ok=True)
        filepath = os.path.join('uploads', f"{current_user.id}_{filename}")
        file.save(filepath)
        
        # In a real app we parse this right away and store it
        # For now, placeholder parsing:
        from resume_parser import parse_resume_pdf
        parsed_data = parse_resume_pdf(filepath)
        
        resume = Resume(
            user_id=current_user.id,
            file_path=filepath,
            parsed_text=parsed_data.get('raw_text', ''),
            name=parsed_data.get('name', 'Unknown'),
            skills=parsed_data.get('skills', ''),
            projects=parsed_data.get('projects', '')
        )
        db.session.add(resume)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Resume uploaded and parsed successfully.', 'data': parsed_data})
        
    return jsonify({'error': 'Invalid file type. Only PDF allowed.'}), 400

@main_bp.route('/api/scrape', methods=['POST'])
@login_required
def scrape_api():
    from scraper import run_scraper_task
    # In a real app this might be enqueued in celery, but here we run it synchronously during the request
    # or via thread if we want it non-blocking. For MVP, we'll wait for it.
    success, msg = run_scraper_task()
    if success:
        return jsonify({'success': True, 'message': msg})
    return jsonify({'success': False, 'error': msg}), 500

@main_bp.route('/api/queue_emails', methods=['POST'])
@login_required
def queue_emails_api():
    from ai_generator import generate_email_content
    from email_sender import schedule_emails
    
    data = request.json
    sender_email = data.get('sender_email')
    sender_password = data.get('sender_password')
    company_ids = data.get('company_ids', [])
    duration = data.get('duration')
    dates = data.get('dates')
    
    if not sender_email or not sender_password or not company_ids:
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400
        
    # Get user's latest resume
    resume = Resume.query.filter_by(user_id=current_user.id).order_by(Resume.id.desc()).first()
    if not resume:
        return jsonify({'success': False, 'error': 'Please upload a resume first.'}), 400
        
    # Generate content for each selected company
    generated_contents = []
    valid_company_ids = []
    
    for cid in company_ids:
        company = db.session.get(Company, cid)
        if company and company.email:
            # Check limit here if we want! (skipping for brevity)
            content = generate_email_content(resume, company, dates, duration)
            generated_contents.append(content)
            valid_company_ids.append(cid)
            
    if not valid_company_ids:
        return jsonify({'success': False, 'error': 'No companies with valid emails selected.'}), 400
        
    # Schedule sending
    schedule_emails(
        current_user.id, 
        sender_email, 
        sender_password,
        valid_company_ids,
        generated_contents,
        resume.file_path
    )
    
    return jsonify({'success': True, 'message': f'Queued {len(valid_company_ids)} emails for sending.'})

