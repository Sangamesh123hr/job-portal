from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, BooleanField, SelectField, TextAreaField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError
from app.models.user import User


class RegistrationForm(FlaskForm):
    """User registration form."""
    username = StringField('Username', validators=[
        DataRequired(message='Username is required'),
        Length(min=3, max=25, message='Username must be between 3 and 25 characters')
    ])
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required'),
        Length(min=8, message='Password must be at least 8 characters long')
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message='Please confirm your password'),
        EqualTo('password', message='Passwords must match')
    ])
    role = SelectField('I am a', choices=[
        ('seeker', 'Job Seeker'),
        ('employer', 'Employer/Recruiter')
    ], validators=[DataRequired()])
    agree_terms = BooleanField('I agree to the Terms and Conditions', validators=[
        DataRequired(message='You must agree to the terms')
    ])
    submit = SubmitField('Create Account')
    
    def validate_username(self, username):
        """Check if username already exists."""
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already taken. Please choose another.')
    
    def validate_email(self, email):
        """Check if email already exists."""
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please login or use another email.')


class LoginForm(FlaskForm):
    """User login form."""
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required')
    ])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')


class SeekerProfileForm(FlaskForm):
    """Job seeker profile form."""
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    phone = StringField('Phone Number')
    location = StringField('Location', validators=[DataRequired()])
    skills = TextAreaField('Skills (comma-separated)', validators=[Optional()])
    experience = IntegerField('Years of Experience', validators=[Optional()])
    education = TextAreaField('Education')
    bio = TextAreaField('Bio/Summary')
    linkedin_url = StringField('LinkedIn URL')
    portfolio_url = StringField('Portfolio URL')
    expected_salary = IntegerField('Expected Salary (USD/year)')
    resume = FileField('Resume (PDF)', validators=[FileAllowed(['pdf'], 'PDF files only!')])
    is_open_to_work = BooleanField('Open to Work')
    submit = SubmitField('Save Profile')


class EmployerProfileForm(FlaskForm):
    """Employer/Company profile form."""
    company_name = StringField('Company Name', validators=[DataRequired()])
    industry = StringField('Industry', validators=[DataRequired()])
    company_size = SelectField('Company Size', choices=[
        ('', 'Select size'),
        ('1-10', '1-10 employees'),
        ('11-50', '11-50 employees'),
        ('51-200', '51-200 employees'),
        ('201-500', '201-500 employees'),
        ('501-1000', '501-1000 employees'),
        ('1000+', '1000+ employees')
    ])
    location = StringField('Company Location', validators=[DataRequired()])
    description = TextAreaField('Company Description', validators=[DataRequired()])
    website = StringField('Website URL')
    founded_year = IntegerField('Founded Year')
    company_logo = FileField('Company Logo', validators=[FileAllowed(['png', 'jpg', 'jpeg'], 'Images only!')])
    submit = SubmitField('Save Company Profile')


class UpdateAccountForm(FlaskForm):
    """Update account information form."""
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=25)
    ])
    email = StringField('Email', validators=[
        DataRequired(),
        Email()
    ])
    submit = SubmitField('Update Account')
    
    def __init__(self, original_username, original_email, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_username = original_username
        self.original_email = original_email
    
    def validate_username(self, username):
        if username.data != self.original_username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('Username already taken.')
    
    def validate_email(self, email):
        if email.data != self.original_email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Email already registered.')


class RequestResetForm(FlaskForm):
    """Request password reset form."""
    email = StringField('Email', validators=[
        DataRequired(),
        Email()
    ])
    submit = SubmitField('Request Password Reset')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if not user:
            raise ValidationError('No account found with this email.')


class ResetPasswordForm(FlaskForm):
    """Reset password form."""
    password = PasswordField('New Password', validators=[
        DataRequired(),
        Length(min=8)
    ])
    confirm_password = PasswordField('Confirm New Password', validators=[
        DataRequired(),
        EqualTo('password')
    ])
    submit = SubmitField('Reset Password')
