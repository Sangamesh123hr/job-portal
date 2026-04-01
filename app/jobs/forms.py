from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, BooleanField, SelectField, TextAreaField, IntegerField, DateField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError
from app.models.job import Job
from app.models.user import User


class JobForm(FlaskForm):
    """Job creation/editing form."""
    title = StringField('Job Title', validators=[
        DataRequired(message='Job title is required'),
        Length(min=5, max=200, message='Title must be between 5 and 200 characters')
    ])
    description = TextAreaField('Job Description', validators=[
        DataRequired(message='Description is required')
    ])
    requirements = TextAreaField('Requirements')
    responsibilities = TextAreaField('Responsibilities')
    location = StringField('Location', validators=[DataRequired()])
    job_type = SelectField('Job Type', choices=[
        ('full-time', 'Full Time'),
        ('part-time', 'Part Time'),
        ('contract', 'Contract'),
        ('internship', 'Internship'),
        ('freelance', 'Freelance')
    ], validators=[DataRequired()])
    experience_level = SelectField('Experience Level', choices=[
        ('entry', 'Entry Level'),
        ('mid', 'Mid Level'),
        ('senior', 'Senior Level'),
        ('lead', 'Lead/Principal'),
        ('executive', 'Executive')
    ], validators=[DataRequired()])
    salary_min = IntegerField('Minimum Salary (USD/year)', validators=[Optional()])
    salary_max = IntegerField('Maximum Salary (USD/year)', validators=[Optional()])
    salary_currency = SelectField('Currency', choices=[
        ('USD', 'USD'),
        ('EUR', 'EUR'),
        ('GBP', 'GBP'),
        ('INR', 'INR')
    ], default='USD')
    skills_required = TextAreaField('Required Skills (comma-separated)')
    benefits = TextAreaField('Benefits')
    application_deadline = DateField('Application Deadline', validators=[Optional()])
    is_remote = BooleanField('Remote Position')
    is_featured = BooleanField('Featured Job')
    submit = SubmitField('Post Job')
    
    def validate_salary(self, salary_min, salary_max):
        """Validate salary range."""
        if salary_min.data and salary_max.data:
            if salary_min.data > salary_max.data:
                raise ValidationError('Minimum salary cannot be greater than maximum salary.')


class ApplicationForm(FlaskForm):
    """Job application form."""
    cover_letter = TextAreaField('Cover Letter', validators=[
        DataRequired(message='Please write a cover letter')
    ])
    resume = FileField('Resume (PDF)', validators=[
        FileAllowed(['pdf'], 'PDF files only!')
    ])
    submit = SubmitField('Submit Application')


class SearchForm(FlaskForm):
    """Job search form."""
    keywords = StringField('Keywords')
    location = StringField('Location')
    job_type = SelectField('Job Type', choices=[
        ('', 'All Types'),
        ('full-time', 'Full Time'),
        ('part-time', 'Part Time'),
        ('contract', 'Contract'),
        ('internship', 'Internship'),
        ('freelance', 'Freelance')
    ], validators=[Optional()])
    experience_level = SelectField('Experience Level', choices=[
        ('', 'All Levels'),
        ('entry', 'Entry Level'),
        ('mid', 'Mid Level'),
        ('senior', 'Senior Level'),
        ('lead', 'Lead/Principal'),
        ('executive', 'Executive')
    ], validators=[Optional()])
    salary_min = IntegerField('Min Salary', validators=[Optional()])
    is_remote = BooleanField('Remote Only')
    sort_by = SelectField('Sort By', choices=[
        ('newest', 'Newest First'),
        ('oldest', 'Oldest First'),
        ('salary_high', 'Highest Salary'),
        ('salary_low', 'Lowest Salary')
    ], default='newest')
    submit = SubmitField('Search Jobs')


class ApplicationStatusForm(FlaskForm):
    """Update application status form."""
    status = SelectField('Status', choices=[
        ('pending', 'Pending'),
        ('shortlisted', 'Shortlisted'),
        ('rejected', 'Rejected'),
        ('hired', 'Hired')
    ])
    notes = TextAreaField('Notes')
    submit = SubmitField('Update Status')
