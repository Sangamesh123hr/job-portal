from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models.user import User, EmployerProfile, SeekerProfile
from app.models.job import Job, Application, SavedJob

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def home():
    """Home/Landing page."""
    # Get statistics
    total_jobs = Job.query.filter_by(is_active=True).count()
    total_companies = EmployerProfile.query.count()
    total_applications = Application.query.count()
    
    # Get recent and featured jobs
    recent_jobs = Job.query.filter_by(is_active=True).order_by(Job.created_at.desc()).limit(6).all()
    featured_jobs = Job.query.filter_by(is_active=True, is_featured=True).limit(4).all()
    
    # Get popular locations
    popular_locations = db.session.query(
        Job.location, 
        func.count(Job.id).label('count')
    ).filter(
        Job.is_active == True,
        Job.location != None
    ).group_by(
        Job.location
    ).order_by(
        func.count(Job.id).desc()
    ).limit(6).all()
    
    # Get job categories
    job_types = db.session.query(
        Job.job_type,
        func.count(Job.id).label('count')
    ).filter(
        Job.is_active == True
    ).group_by(
        Job.job_type
    ).all()
    
    return render_template('main/home.html',
                         title='Find Your Dream Job',
                         total_jobs=total_jobs,
                         total_companies=total_companies,
                         total_applications=total_applications,
                         recent_jobs=recent_jobs,
                         featured_jobs=featured_jobs,
                         popular_locations=popular_locations,
                         job_types=job_types)


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard - redirects based on role."""
    if current_user.role == 'seeker':
        return redirect(url_for('main.seeker_dashboard'))
    elif current_user.role == 'employer':
        return redirect(url_for('main.employer_dashboard'))
    elif current_user.role == 'admin':
        return redirect(url_for('main.admin_dashboard'))
    
    flash('Invalid user role.', 'warning')
    return redirect(url_for('main.home'))


@main_bp.route('/dashboard/seeker')
@login_required
def seeker_dashboard():
    """Job seeker dashboard."""
    if current_user.role != 'seeker':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.home'))
    
    # Get seeker profile
    profile = SeekerProfile.query.filter_by(user_id=current_user.id).first()
    
    # Get application statistics
    total_applications = Application.query.filter_by(seeker_id=current_user.id).count()
    pending_applications = Application.query.filter_by(seeker_id=current_user.id, status='pending').count()
    shortlisted_applications = Application.query.filter_by(seeker_id=current_user.id, status='shortlisted').count()
    rejected_applications = Application.query.filter_by(seeker_id=current_user.id, status='rejected').count()
    
    # Get recent applications
    recent_applications = Application.query.filter_by(seeker_id=current_user.id)\
        .order_by(Application.applied_at.desc()).limit(5).all()
    
    # Get saved jobs count
    saved_jobs_count = SavedJob.query.filter_by(user_id=current_user.id).count()
    
    # Get recommended jobs (based on skills)
    recommended_jobs = []
    if profile and profile.skills:
        skills = [s.strip() for s in profile.skills.split(',')]
        for skill in skills[:3]:
            jobs = Job.query.filter(
                Job.is_active == True,
                Job.skills_required.ilike(f'%{skill}%')
            ).limit(3).all()
            recommended_jobs.extend(jobs)
        recommended_jobs = list(set(recommended_jobs))[:5]
    
    return render_template('main/seeker_dashboard.html',
                         title='My Dashboard',
                         profile=profile,
                         total_applications=total_applications,
                         pending_applications=pending_applications,
                         shortlisted_applications=shortlisted_applications,
                         rejected_applications=rejected_applications,
                         recent_applications=recent_applications,
                         saved_jobs_count=saved_jobs_count,
                         recommended_jobs=recommended_jobs)


@main_bp.route('/dashboard/employer')
@login_required
def employer_dashboard():
    """Employer dashboard."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.home'))
    
    # Get employer profile
    profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    
    if not profile:
        flash('Please complete your company profile.', 'warning')
        return redirect(url_for('auth.employer_profile'))
    
    # Get job statistics
    total_jobs = Job.query.filter_by(employer_id=profile.id).count()
    active_jobs = Job.query.filter_by(employer_id=profile.id, is_active=True).count()
    total_applications = Application.query.join(Job).filter(Job.employer_id == profile.id).count()
    
    # Get recent applicants
    recent_applications = Application.query.join(Job).filter(
        Job.employer_id == profile.id
    ).order_by(Application.applied_at.desc()).limit(5).all()
    
    # Get status breakdown
    pending_count = Application.query.join(Job).filter(
        Job.employer_id == profile.id,
        Application.status == 'pending'
    ).count()
    
    shortlisted_count = Application.query.join(Job).filter(
        Job.employer_id == profile.id,
        Application.status == 'shortlisted'
    ).count()
    
    # Get views stats
    total_views = db.session.query(func.sum(Job.views_count)).filter(
        Job.employer_id == profile.id
    ).scalar() or 0
    
    return render_template('main/employer_dashboard.html',
                         title='Employer Dashboard',
                         profile=profile,
                         total_jobs=total_jobs,
                         active_jobs=active_jobs,
                         total_applications=total_applications,
                         recent_applications=recent_applications,
                         pending_count=pending_count,
                         shortlisted_count=shortlisted_count,
                         total_views=total_views)


@main_bp.route('/dashboard/admin')
@login_required
def admin_dashboard():
    """Admin dashboard."""
    if current_user.role != 'admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.home'))
    
    # Get statistics
    total_users = User.query.count()
    total_seekers = User.query.filter_by(role='seeker').count()
    total_employers = User.query.filter_by(role='employer').count()
    total_jobs = Job.query.count()
    active_jobs = Job.query.filter_by(is_active=True).count()
    total_applications = Application.query.count()
    
    # Recent activity
    recent_jobs = Job.query.order_by(Job.created_at.desc()).limit(5).all()
    recent_applications = Application.query.order_by(Application.applied_at.desc()).limit(5).all()
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    
    return render_template('main/admin_dashboard.html',
                         title='Admin Dashboard',
                         total_users=total_users,
                         total_seekers=total_seekers,
                         total_employers=total_employers,
                         total_jobs=total_jobs,
                         active_jobs=active_jobs,
                         total_applications=total_applications,
                         recent_jobs=recent_jobs,
                         recent_applications=recent_applications,
                         recent_users=recent_users)


@main_bp.route('/about')
def about():
    """About page."""
    return render_template('main/about.html', title='About Us')


@main_bp.route('/contact')
def contact():
    """Contact page."""
    return render_template('main/contact.html', title='Contact Us')


@main_bp.route('/privacy')
def privacy():
    """Privacy policy page."""
    return render_template('main/privacy.html', title='Privacy Policy')


@main_bp.route('/terms')
def terms():
    """Terms of service page."""
    return render_template('main/terms.html', title='Terms of Service')
