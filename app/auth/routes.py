import os
import secrets
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from app import db, bcrypt
from app.models.user import User, SeekerProfile, EmployerProfile
from app.auth.forms import (
    RegistrationForm, LoginForm, SeekerProfileForm, 
    EmployerProfileForm, UpdateAccountForm, RequestResetForm, ResetPasswordForm
)

auth_bp = Blueprint('auth', __name__)


def save_picture(form_picture, folder='profile_pics'):
    """Save uploaded picture with random filename."""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(secure_filename(form_picture.filename))
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.config['UPLOAD_FOLDER'], folder, picture_fn)
    os.makedirs(os.path.dirname(picture_path), exist_ok=True)
    form_picture.save(picture_path)
    return picture_fn


def save_resume(form_resume):
    """Save uploaded resume with random filename."""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(secure_filename(form_resume.filename))
    resume_fn = random_hex + f_ext
    resume_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'resumes', resume_fn)
    os.makedirs(os.path.dirname(resume_path), exist_ok=True)
    form_resume.save(resume_path)
    return resume_fn


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration route."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        # Create user
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed_password,
            role=form.role.data
        )
        db.session.add(user)
        db.session.commit()
        
        # Create appropriate profile based on role
        if form.role.data == 'seeker':
            profile = SeekerProfile(user_id=user.id)
        else:
            profile = EmployerProfile(user_id=user.id)
        db.session.add(profile)
        db.session.commit()
        
        flash(f'Account created for {form.username.data}! You can now login.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', title='Register', form=form)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login route."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password_hash, form.password.data):
            login_user(user, remember=form.remember.data)
            next_page = request.args.get('next')
            flash('Login successful!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('main.dashboard'))
        else:
            flash('Login failed. Please check your email and password.', 'danger')
    
    return render_template('auth/login.html', title='Login', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """User logout route."""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.home'))


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile route - redirects to role-specific profile."""
    if current_user.role == 'seeker':
        return redirect(url_for('auth.seeker_profile'))
    elif current_user.role == 'employer':
        return redirect(url_for('auth.employer_profile'))
    return redirect(url_for('main.dashboard'))


@auth_bp.route('/profile/seeker', methods=['GET', 'POST'])
@login_required
def seeker_profile():
    """Job seeker profile edit route."""
    if current_user.role != 'seeker':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    profile = SeekerProfile.query.filter_by(user_id=current_user.id).first()
    form = SeekerProfileForm()
    
    if form.validate_on_submit():
        profile.first_name = form.first_name.data
        profile.last_name = form.last_name.data
        profile.phone = form.phone.data
        profile.location = form.location.data
        profile.skills = form.skills.data
        profile.experience = form.experience.data
        profile.education = form.education.data
        profile.bio = form.bio.data
        profile.linkedin_url = form.linkedin_url.data
        profile.portfolio_url = form.portfolio_url.data
        profile.expected_salary = form.expected_salary.data
        profile.is_open_to_work = form.is_open_to_work.data
        
        # Handle resume upload
        if form.resume.data:
            resume_filename = save_resume(form.resume.data)
            profile.resume = resume_filename
            profile.resume_filename = form.resume.data.filename
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('auth.seeker_profile'))
    
    # Populate form with existing data
    if request.method == 'GET' and profile:
        form.first_name.data = profile.first_name
        form.last_name.data = profile.last_name
        form.phone.data = profile.phone
        form.location.data = profile.location
        form.skills.data = profile.skills
        form.experience.data = profile.experience
        form.education.data = profile.education
        form.bio.data = profile.bio
        form.linkedin_url.data = profile.linkedin_url
        form.portfolio_url.data = profile.portfolio_url
        form.expected_salary.data = profile.expected_salary
        form.is_open_to_work.data = profile.is_open_to_work
    
    return render_template('auth/seeker_profile.html', title='My Profile', form=form, profile=profile)


@auth_bp.route('/profile/employer', methods=['GET', 'POST'])
@login_required
def employer_profile():
    """Employer profile edit route."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    form = EmployerProfileForm()
    
    if form.validate_on_submit():
        profile.company_name = form.company_name.data
        profile.industry = form.industry.data
        profile.company_size = form.company_size.data
        profile.location = form.location.data
        profile.description = form.description.data
        profile.website = form.website.data
        profile.founded_year = form.founded_year.data
        
        # Handle logo upload
        if form.company_logo.data:
            logo_filename = save_picture(form.company_logo.data, 'company_logos')
            profile.company_logo = logo_filename
        
        db.session.commit()
        flash('Company profile updated successfully!', 'success')
        return redirect(url_for('auth.employer_profile'))
    
    # Populate form with existing data
    if request.method == 'GET' and profile:
        form.company_name.data = profile.company_name
        form.industry.data = profile.industry
        form.company_size.data = profile.company_size
        form.location.data = profile.location
        form.description.data = profile.description
        form.website.data = profile.website
        form.founded_year.data = profile.founded_year
    
    return render_template('auth/employer_profile.html', title='Company Profile', form=form, profile=profile)


@auth_bp.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    """Update account information."""
    form = UpdateAccountForm(current_user.username, current_user.email)
    
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.email = form.email.data
        db.session.commit()
        flash('Account information updated!', 'success')
        return redirect(url_for('auth.account'))
    
    if request.method == 'GET':
        form.username.data = current_user.username
        form.email.data = current_user.email
    
    return render_template('auth/account.html', title='Account Settings', form=form)


@auth_bp.route('/reset_password', methods=['GET', 'POST'])
def reset_request():
    """Request password reset."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = RequestResetForm()
    if form.validate_on_submit():
        # In production, send email with reset token
        flash('Password reset instructions sent to your email.', 'info')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_request.html', title='Reset Password', form=form)


@auth_bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_token(token):
    """Reset password with token."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    # In production, verify token
    form = ResetPasswordForm()
    if form.validate_on_submit():
        flash('Your password has been updated! You can now login.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_token.html', title='Reset Password', form=form)
