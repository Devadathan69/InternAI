import os
from app import create_app
from extensions import db, bcrypt
from models import User

app = create_app()

with app.app_context():
    db.create_all()
    
    # Check if admin exists
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        hashed = bcrypt.generate_password_hash('password123').decode('utf-8')
        admin = User(username='admin', password_hash=hashed, role='admin', email_limit_per_day=100)
        db.session.add(admin)
        print("Created admin user: admin / password123")
        
    # Check if a normal user exists
    user = User.query.filter_by(username='user').first()
    if not user:
        hashed = bcrypt.generate_password_hash('user123').decode('utf-8')
        user = User(username='user', password_hash=hashed, role='user', email_limit_per_day=30)
        db.session.add(user)
        print("Created normal user: user / user123")
        
    db.session.commit()
    print("Database initialization complete.")
