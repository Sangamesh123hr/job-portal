import os
import secrets
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, abort
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from sqlalchemy import or_, and_
from datetime import datetime
from app import db
from app.models.job import Job, Application, SavedJob
from app.models.user import User, EmployerProfile, SeekerProfile
from app.jobs.forms import JobForm, ApplicationForm, SearchForm, ApplicationStatusForm

jobs_bp = Blueprint('jobs', __name__)


def save_resume(form_resume):
    """Save uploaded resume."""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(secure_filename(form_resume.filename))
    resume_fn = random_hex + f_ext
    resume_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'resumes', resume_fn)
    os.makedirs(os.path.dirname(resume_path), exist_ok=True)
    form_resume.save(resume_path)
    return resume_fn, form_resume.filename


@jobs_bp.route('/')
def index():
    """List all active jobs with search and filters."""
    form = SearchForm()
    
    # Build query
    query = Job.query.filter_by(is_active=True)
    
    # Apply filters
    keywords = request.args.get('keywords', '')
    location = request.args.get('location', '')
    job_type = request.args.get('job_type', '')
    experience_level = request.args.get('experience_level', '')
    salary_min = request.args.get('salary_min', type=int)
    is_remote = request.args.get('is_remote', type=bool)
    sort_by = request.args.get('sort_by', 'newest')
    
    if keywords:
        search = f"%{keywords}%"
        query = query.filter(
            or_(
                Job.title.ilike(search),
                Job.description.ilike(search),
                Job.skills_required.ilike(search)
            )
        )
    
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    
    if job_type:
        query = query.filter(Job.job_type == job_type)
    
    if experience_level:
        query = query.filter(Job.experience_level == experience_level)
    
    if salary_min:
        query = query.filter(Job.salary_min >= salary_min)
    
    if is_remote:
        query = query.filter(Job.is_remote == True)
    
    # Sorting
    if sort_by == 'newest':
        query = query.order_by(Job.created_at.desc())
    elif sort_by == 'oldest':
        query = query.order_by(Job.created_at.asc())
    elif sort_by == 'salary_high':
        query = query.order_by(Job.salary_max.desc().nullslast())
    elif sort_by == 'salary_low':
        query = query.order_by(Job.salary_min.asc().nullsfirst())
    
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('JOBS_PER_PAGE', 10)
    jobs = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Featured jobs
    featured_jobs = Job.query.filter_by(is_active=True, is_featured=True).limit(5).all()
    
    return render_template('jobs/index.html', 
                         title='Browse Jobs', 
                         jobs=jobs, 
                         form=form,
                         featured_jobs=featured_jobs,
                         filters={'keywords': keywords, 'location': location, 
                                 'job_type': job_type, 'experience_level': experience_level,
                                 'salary_min': salary_min, 'is_remote': is_remote})


@jobs_bp.route('/<int:job_id>')
def details(job_id):
    """Job details page."""
    job = Job.query.get_or_404(job_id)
    
    # Increment views
    job.views_count += 1
    db.session.commit()
    
    # Check if user has saved/applied
    has_saved = False
    has_applied = False
    if current_user.is_authenticated:
        saved = SavedJob.query.filter_by(user_id=current_user.id, job_id=job.id).first()
        has_saved = True if saved else False
        
        if current_user.role == 'seeker':
            application = Application.query.filter_by(job_id=job.id, seeker_id=current_user.id).first()
            has_applied = True if application else False
    
    return render_template('jobs/details.html', 
                         title=job.title, 
                         job=job,
                         has_saved=has_saved,
                         has_applied=has_applied)


@jobs_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Create new job posting."""
    if current_user.role != 'employer':
        flash('Only employers can post jobs.', 'danger')
        return redirect(url_for('jobs.index'))
    
    employer_profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    if not employer_profile:
        flash('Please complete your company profile first.', 'warning')
        return redirect(url_for('auth.employer_profile'))
    
    form = JobForm()
    
    if form.validate_on_submit():
        job = Job(
            employer_id=employer_profile.id,
            title=form.title.data,
            description=form.description.data,
            requirements=form.requirements.data,
            responsibilities=form.responsibilities.data,
            location=form.location.data,
            job_type=form.job_type.data,
            experience_level=form.experience_level.data,
            salary_min=form.salary_min.data,
            salary_max=form.salary_max.data,
            salary_currency=form.salary_currency.data,
            skills_required=form.skills_required.data,
            benefits=form.benefits.data,
            application_deadline=form.application_deadline.data,
            is_remote=form.is_remote.data,
            is_featured=form.is_featured.data
        )
        db.session.add(job)
        db.session.commit()
        flash('Job posted successfully!', 'success')
        return redirect(url_for('jobs.my_jobs'))
    
    return render_template('jobs/create.html', title='Post a Job', form=form)


@jobs_bp.route('/my-jobs')
@login_required
def my_jobs():
    """View employer's posted jobs."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    employer_profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    if not employer_profile:
        return redirect(url_for('auth.employer_profile'))
    
    page = request.args.get('page', 1, type=int)
    jobs = Job.query.filter_by(employer_id=employer_profile.id)\
        .order_by(Job.created_at.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    
    return render_template('jobs/my_jobs.html', title='My Job Postings', jobs=jobs)


@jobs_bp.route('/<int:job_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(job_id):
    """Edit job posting."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    job = Job.query.get_or_404(job_id)
    employer_profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    
    if job.employer_id != employer_profile.id:
        flash('You can only edit your own job postings.', 'danger')
        return redirect(url_for('jobs.my_jobs'))
    
    form = JobForm()
    
    if form.validate_on_submit():
        job.title = form.title.data
        job.description = form.description.data
        job.requirements = form.requirements.data
        job.responsibilities = form.responsibilities.data
        job.location = form.location.data
        job.job_type = form.job_type.data
        job.experience_level = form.experience_level.data
        job.salary_min = form.salary_min.data
        job.salary_max = form.salary_max.data
        job.salary_currency = form.salary_currency.data
        job.skills_required = form.skills_required.data
        job.benefits = form.benefits.data
        job.application_deadline = form.application_deadline.data
        job.is_remote = form.is_remote.data
        job.is_featured = form.is_featured.data
        
        db.session.commit()
        flash('Job updated successfully!', 'success')
        return redirect(url_for('jobs.details', job_id=job.id))
    
    if request.method == 'GET':
        form.title.data = job.title
        form.description.data = job.description
        form.requirements.data = job.requirements
        form.responsibilities.data = job.responsibilities
        form.location.data = job.location
        form.job_type.data = job.job_type
        form.experience_level.data = job.experience_level
        form.salary_min.data = job.salary_min
        form.salary_max.data = job.salary_max
        form.salary_currency.data = job.salary_currency
        form.skills_required.data = job.skills_required
        form.benefits.data = job.benefits
        form.application_deadline.data = job.application_deadline
        form.is_remote.data = job.is_remote
        form.is_featured.data = job.is_featured
    
    return render_template('jobs/edit.html', title='Edit Job', form=form, job=job)


@jobs_bp.route('/<int:job_id>/delete', methods=['POST'])
@login_required
def delete(job_id):
    """Delete job posting."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    job = Job.query.get_or_404(job_id)
    employer_profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    
    if job.employer_id != employer_profile.id:
        flash('You can only delete your own job postings.', 'danger')
        return redirect(url_for('jobs.my_jobs'))
    
    db.session.delete(job)
    db.session.commit()
    flash('Job deleted successfully!', 'success')
    return redirect(url_for('jobs.my_jobs'))


@jobs_bp.route('/<int:job_id>/toggle', methods=['POST'])
@login_required
def toggle_status(job_id):
    """Toggle job active status."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    job = Job.query.get_or_404(job_id)
    employer_profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    
    if job.employer_id != employer_profile.id:
        flash('You can only edit your own job postings.', 'danger')
        return redirect(url_for('jobs.my_jobs'))
    
    job.is_active = not job.is_active
    db.session.commit()
    status = "activated" if job.is_active else "deactivated"
    flash(f'Job {status} successfully!', 'success')
    return redirect(url_for('jobs.my_jobs'))


@jobs_bp.route('/<int:job_id>/apply', methods=['GET', 'POST'])
@login_required
def apply(job_id):
    """Apply for a job."""
    if current_user.role != 'seeker':
        flash('Only job seekers can apply for jobs.', 'danger')
        return redirect(url_for('jobs.index'))
    
    job = Job.query.get_or_404(job_id)
    
    # Check if already applied
    existing = Application.query.filter_by(job_id=job.id, seeker_id=current_user.id).first()
    if existing:
        flash('You have already applied for this job.', 'warning')
        return redirect(url_for('jobs.details', job_id=job.id))
    
    # Get seeker profile
    seeker_profile = SeekerProfile.query.filter_by(user_id=current_user.id).first()
    
    form = ApplicationForm()
    
    if form.validate_on_submit():
        resume_filename = None
        original_filename = None
        if form.resume.data:
            resume_filename, original_filename = save_resume(form.resume.data)
        elif seeker_profile and seeker_profile.resume:
            resume_filename = seeker_profile.resume
            original_filename = seeker_profile.resume_filename
        
        application = Application(
            job_id=job.id,
            seeker_id=current_user.id,
            cover_letter=form.cover_letter.data,
            resume=resume_filename,
            resume_filename=original_filename
        )
        
        # Update job applications count
        job.applications_count += 1
        
        db.session.add(application)
        db.session.commit()
        
        flash('Application submitted successfully!', 'success')
        return redirect(url_for('jobs.my_applications'))
    
    return render_template('jobs/apply.html', title=f'Apply for {job.title}', form=form, job=job)


@jobs_bp.route('/<int:job_id>/save', methods=['POST'])
@login_required
def save_job(job_id):
    """Save/bookmark a job."""
    if current_user.role != 'seeker':
        flash('Only job seekers can save jobs.', 'danger')
        return redirect(url_for('jobs.index'))
    
    job = Job.query.get_or_404(job_id)
    
    # Check if already saved
    existing = SavedJob.query.filter_by(user_id=current_user.id, job_id=job.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash('Job removed from saved list.', 'info')
    else:
        saved = SavedJob(user_id=current_user.id, job_id=job.id)
        db.session.add(saved)
        db.session.commit()
        flash('Job saved successfully!', 'success')
    
    return redirect(url_for('jobs.details', job_id=job.id))


@jobs_bp.route('/applications')
@login_required
def my_applications():
    """View user's job applications."""
    if current_user.role != 'seeker':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    page = request.args.get('page', 1, type=int)
    applications = Application.query.filter_by(seeker_id=current_user.id)\
        .order_by(Application.applied_at.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    
    return render_template('jobs/my_applications.html', title='My Applications', applications=applications)


@jobs_bp.route('/<int:job_id>/applicants')
@login_required
def view_applicants(job_id):
    """View applicants for a job (employer only)."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    job = Job.query.get_or_404(job_id)
    employer_profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    
    if job.employer_id != employer_profile.id:
        flash('You can only view applicants for your own job postings.', 'danger')
        return redirect(url_for('jobs.my_jobs'))
    
    page = request.args.get('page', 1, type=int)
    applications = Application.query.filter_by(job_id=job.id)\
        .order_by(Application.applied_at.desc())\
        .paginate(page=page, per_page=15, error_out=False)
    
    return render_template('jobs/applicants.html', title=f'Applicants for {job.title}', 
                         applications=applications, job=job)


@jobs_bp.route('/application/<int:app_id>/status', methods=['GET', 'POST'])
@login_required
def update_application_status(app_id):
    """Update application status (employer only)."""
    if current_user.role != 'employer':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    application = Application.query.get_or_404(app_id)
    job = Job.query.get_or_404(application.job_id)
    employer_profile = EmployerProfile.query.filter_by(user_id=current_user.id).first()
    
    if job.employer_id != employer_profile.id:
        flash('You can only update applications for your own job postings.', 'danger')
        return redirect(url_for('jobs.my_jobs'))
    
    form = ApplicationStatusForm()
    
    if form.validate_on_submit():
        application.status = form.status.data
        application.notes = form.notes.data
        db.session.commit()
        flash('Application status updated!', 'success')
        return redirect(url_for('jobs.view_applicants', job_id=job.id))
    
    if request.method == 'GET':
        form.status.data = application.status
        form.notes.data = application.notes
    
    return render_template('jobs/update_status.html', title='Update Application', 
                          form=form, application=application, job=job)


@jobs_bp.route('/saved')
@login_required
def saved_jobs():
    """View saved/bookmarked jobs."""
    if current_user.role != 'seeker':
        flash('Access denied.', 'danger')
        return redirect(url_for('jobs.index'))
    
    page = request.args.get('page', 1, type=int)
    saved = SavedJob.query.filter_by(user_id=current_user.id)\
        .order_by(SavedJob.created_at.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    
    return render_template('jobs/saved_jobs.html', title='Saved Jobs', saved_jobs=saved)
