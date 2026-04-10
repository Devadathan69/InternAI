import datetime
from extensions import db
from flask_login import UserMixin

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user') # admin, user
    email_limit_per_day = db.Column(db.Integer, default=30)

class Company(db.Model):
    __tablename__ = 'companies'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, unique=True)
    website = db.Column(db.String(255))
    email = db.Column(db.String(150))
    domain = db.Column(db.String(100)) 

class Resume(db.Model):
    __tablename__ = 'resumes'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    parsed_text = db.Column(db.Text)
    name = db.Column(db.String(100))
    skills = db.Column(db.Text)
    projects = db.Column(db.Text)
    
class EmailLog(db.Model):
    __tablename__ = 'emails'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    company = db.relationship('Company', backref='emails')
    status = db.Column(db.String(50), default='pending') # pending, sent, failed
    # When using python >= 3.10 and newer sqlalchemy, datetime.datetime.now(datetime.timezone.utc) is preferred
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    generated_content = db.Column(db.Text) 
