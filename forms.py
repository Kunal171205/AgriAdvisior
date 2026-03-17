
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from models import User

class LoginForm(FlaskForm):
    """Form for user login"""
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Log In')

class SignupForm(FlaskForm):
    """Form for user registration"""
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    location = StringField('Location')
    submit = SubmitField('Sign Up')
    
    def validate_username(self, username):
        """Check if username already exists"""
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already taken. Please choose a different one.')
    
    def validate_email(self, email):
        """Check if email already exists"""
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use a different email or login.')

class CropRecommendationForm(FlaskForm):
    """Form for crop recommendation"""
    nitrogen = StringField('Nitrogen (N)', validators=[DataRequired()])
    phosphorus = StringField('Phosphorus (P)', validators=[DataRequired()])
    potassium = StringField('Potassium (K)', validators=[DataRequired()])
    temperature = StringField('Temperature', validators=[DataRequired()])
    humidity = StringField('Humidity', validators=[DataRequired()])
    ph = StringField('pH Level', validators=[DataRequired()])
    soil_test_pdf = FileField('Soil Test Report (PDF)', validators=[FileAllowed(['pdf'])])
    submit = SubmitField('Get Recommendation')

class FertilizerRecommendationForm(FlaskForm):
    """Form for fertilizer recommendation"""
    crop_type = SelectField('Crop Type', choices=[
        ('', 'Select Crop Type'),
        ('Pomegranate', 'Pomegranate'),
        ('Watermelon', 'Watermelon'),
        ('Chickpea', 'Chickpea'),
        ('Maize', 'Maize'),
        ('Moth beans', 'Moth beans'),
        ('Coconut', 'Coconut'),
        ('Mung bean', 'Mung bean'),
        ('Cotton', 'Cotton'),
        ('Coffee', 'Coffee'),
        ('Orange', 'Orange'),
        ('Grapes', 'Grapes'),
        ('Pigeon peas', 'Pigeon peas'),
        ('Rice', 'Rice'),
        ('Muskmelon', 'Muskmelon'),
        ('Lentil', 'Lentil'),
        ('Jute', 'Jute'),
        ('Kidney beans', 'Kidney beans'),
        ('Banana', 'Banana'),
        ('Mango', 'Mango'),
        ('Apple', 'Apple'),
        ('Papaya', 'Papaya'),
        ('Black gram', 'Black gram')
    ], validators=[DataRequired()])
    nitrogen = StringField('Nitrogen (N) Content (kg/ha)', validators=[DataRequired()])
    phosphorus = StringField('Phosphorus (P) Content (kg/ha)', validators=[DataRequired()])
    potassium = StringField('Potassium (K) Content (kg/ha)', validators=[DataRequired()])
    ph = StringField('pH Level', validators=[DataRequired()])
    rainfall = StringField('Rainfall (mm)', validators=[DataRequired()])
    humidity = StringField('Humidity (%)', validators=[DataRequired()])
    submit = SubmitField('Get Fertilizer Recommendation')
