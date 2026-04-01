from datetime import datetime
from flask_login import UserMixin
from app import db, login_manager

class User(db.Model, UserMixin):
    """User model for authentication and basic user information."""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='seeker')
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    seeker_profile = db.relationship('SeekerProfile', backref='user', uselist=False, lazy=True)
    employer_profile = db.relationship('EmployerProfile', backref='user', uselist=False, lazy=True)
    applications = db.relationship('Application', backref='applicant', lazy=True)
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class SeekerProfile(db.Model):
    """Job seeker profile with resume and skills."""
    __tablename__ = 'seeker_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    location = db.Column(db.String(100))
    resume = db.Column(db.String(255))
    resume_filename = db.Column(db.String(255))
    skills = db.Column(db.Text)
    experience = db.Column(db.Integer, default=0)
    education = db.Column(db.Text)
    bio = db.Column(db.Text)
    linkedin_url = db.Column(db.String(255))
    portfolio_url = db.Column(db.String(255))
    expected_salary = db.Column(db.Integer)
    is_open_to_work = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def full_name(self):
        return f"{self.first_name or ''} {self.last_name or ''}".strip() or None


class EmployerProfile(db.Model):
    """Employer/Company profile."""
    __tablename__ = 'employer_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    company_name = db.Column(db.String(150), nullable=False)
    company_logo = db.Column(db.String(255))
    industry = db.Column(db.String(100))
    company_size = db.Column(db.String(50))
    location = db.Column(db.String(100))
    description = db.Column(db.Text)
    website = db.Column(db.String(255))
    founded_year = db.Column(db.Integer)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    jobs = db.relationship('Job', backref='employer', lazy=True, cascade='all, delete-orphan')
