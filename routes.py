from flask import render_template, url_for, flash, redirect, request, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from app import app, db
from forms import LoginForm, SignupForm, CropRecommendationForm, FertilizerRecommendationForm
from models import User, GovernmentScheme
from utils import extract_text_from_pdf, parse_soil_test_data, get_weather_data
import logging
import os
import pandas as pd 


@app.route('/')
def index():
    """Route for home page"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Route for user login"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get('next')
            flash('Login successful!', 'success')
            return redirect(next_page or url_for('index'))
        else:
            flash('Invalid email or password. Please try again.', 'danger')

    return render_template('login.html', form=form)

@app.route('/logout')
def logout():
    """Route for user logout"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Route for user registration"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = SignupForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            location=form.location.data
        )
        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.commit()
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            logging.error(f"Error creating user: {str(e)}")
            flash('An error occurred during registration. Please try again.', 'danger')

    return render_template('signup.html', form=form)

@app.route('/crop-recommendation', methods=['GET', 'POST'])
def crop_recommendation():
    """Route for crop recommendation feature"""
    form = CropRecommendationForm()
    recommendation = None

    if form.validate_on_submit():
        try:
            # Get values from form
            n = float(form.nitrogen.data)
            p = float(form.phosphorus.data)
            k = float(form.potassium.data)
            temp = float(form.temperature.data)
            humidity = float(form.humidity.data)
            ph = float(form.ph.data)

            # Load and use the ML model
            import pickle
            import numpy as np
            import pandas as pd

            with open('attached_assets/crop_recommendation.pkl', 'rb') as model_file:
                model = pickle.load(model_file)

            # Prepare input features with proper column names
            features = np.array([[n, p, k, temp, humidity, ph]])
            feature_names = ['N', 'P', 'K', 'temperature', 'humidity', 'ph']
            features_df = pd.DataFrame(features, columns=feature_names)

            # Get prediction
            crop = model.predict(features_df)[0]
            probabilities = model.predict_proba(features_df)[0]
            confidence = max(probabilities) * 100

            # Get top 3 recommendations
            top_3_indices = probabilities.argsort()[-3:][::-1]
            top_3_crops = [model.classes_[i] for i in top_3_indices]
            top_3_probabilities = [probabilities[i] * 100 for i in top_3_indices]

            recommendation = {
                'crop': crop.title(),
                'confidence': f'{confidence:.1f}%',
                'description': f'Based on your soil and climate conditions, {crop.title()} is recommended.',
                'alternatives': [
                    {'crop': top_3_crops[i].title(), 'confidence': f'{top_3_probabilities[i]:.1f}%'}
                    for i in range(len(top_3_crops))
                ]
            }

            return render_template('crop_recommendation.html', form=form, recommendation=recommendation)

        except Exception as e:
            logging.error(f"Error in crop recommendation: {str(e)}")
            flash('Error making prediction. Please check your input values.', 'danger')
            return render_template('crop_recommendation.html', form=form)

    return render_template('crop_recommendation.html', form=form, recommendation=recommendation)

@app.route('/fertilizer-recommendation', methods=['GET', 'POST'])
def fertilizer_recommendation():
    """Route for fertilizer recommendation feature using ML model"""
    form = FertilizerRecommendationForm()
    recommendation = None

    if form.validate_on_submit():
        try:
            # Get input values from form
            crop_type = form.crop_type.data
            n = float(form.nitrogen.data)
            p = float(form.phosphorus.data)
            k = float(form.potassium.data)
            ph = float(form.ph.data)
            rainfall = float(form.rainfall.data)
            humidity = float(form.humidity.data)

            # Load and use the ML model
            import pickle
            import numpy as np
            import pandas as pd
            import os

            # Load the model file
            model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attached_assets', 'fertilizer_recommendation_model.pkl')
            
            if not os.path.exists(model_path):
                raise FileNotFoundError(f"Model file not found at {model_path}")

            with open(model_path, 'rb') as model_file:
                model_data = pickle.load(model_file)
            
            model = model_data['model']
            scaler = model_data['scaler']
            crop_encoder = model_data['crop_encoder']
            fertilizer_encoder = model_data['fertilizer_encoder']

            # Feature Engineering
            # Ensure crop_type is capitalized to match the encoder's training (e.g., 'Rice' instead of 'rice')
            crop_encoded = crop_encoder.transform([crop_type.title()])[0]
            
            # Derived features matching the model's training
            n_p_ratio = n / p if p != 0 else 0
            n_k_ratio = n / k if k != 0 else 0
            p_k_ratio = p / k if k != 0 else 0
            total_npk = n + p + k
            env_index = rainfall / humidity if humidity != 0 else 0
            rainfall_ph = rainfall * ph

            # Create feature vector (13 features)
            # Order based on scaler.feature_names_in_:
            # ['Nitrogen (kg/hectare)', 'Phosphorus (kg/hectare)', 'Potassium (kg/hectare)', 'pH', 'Rainfall (mm)', 'Humidity (%)', 'Crop', 
            #  'N_P_ratio', 'N_K_ratio', 'Total_NPK', 'Env_Index', 'P_K_ratio', 'Rainfall_pH']
            
            raw_features = np.array([[
                n, p, k, ph, rainfall, humidity, crop_encoded,
                n_p_ratio, n_k_ratio, total_npk, env_index, p_k_ratio, rainfall_ph
            ]])
            
            feature_names = [
                'Nitrogen (kg/hectare)', 'Phosphorus (kg/hectare)', 'Potassium (kg/hectare)', 
                'pH', 'Rainfall (mm)', 'Humidity (%)', 'Crop', 
                'N_P_ratio', 'N_K_ratio', 'Total_NPK', 'Env_Index', 'P_K_ratio', 'Rainfall_pH'
            ]
            
            features_df = pd.DataFrame(raw_features, columns=feature_names)
            
            # Scale features
            scaled_features = scaler.transform(features_df)
            
            # Make prediction
            prediction_idx = model.predict(scaled_features)[0]
            fertilizer_name = fertilizer_encoder.inverse_transform([prediction_idx])[0]

            # Define recommendation details mapping (since many models return a class)
            # The fertilizer_encoder classes are: ['Ammonium Group' 'DAP Group' 'NPK Group' 'PSB' 'Potash Group' 'Urea Group']
            
            fertilizer_details = {
                'Ammonium Group': {
                    'rate': 'Apply 200-250 kg/ha',
                    'desc': 'Provides nitrogen in ammonium form, which is less prone to leaching and promotes early growth.'
                },
                'DAP Group': {
                    'rate': 'Apply 250-300 kg/ha',
                    'desc': 'Diammonium phosphate provides both nitrogen and high phosphorus content, ideal for root development.'
                },
                'NPK Group': {
                    'rate': 'Apply 400-600 kg/ha',
                    'desc': 'A balanced fertilizer providing Nitrogen, Phosphorus, and Potassium for overall plant health.'
                },
                'PSB': {
                    'rate': 'Apply 5-10 kg/ha as soil application',
                    'desc': 'Phosphate Solubilizing Bacteria help in converting insoluble phosphorus into soluble form for plants.'
                },
                'Potash Group': {
                    'rate': 'Apply 150-200 kg/ha',
                    'desc': 'Rich in potassium, improving disease resistance, water use efficiency, and fruit quality.'
                },
                'Urea Group': {
                    'rate': 'Apply 150-200 kg/ha',
                    'desc': 'High nitrogen content for vigorous green growth. Apply in split doses for best results.'
                }
            }

            description = fertilizer_details.get(fertilizer_name, {}).get('desc', 'Standard recommendation based on soil analysis.')
            application_rate = fertilizer_details.get(fertilizer_name, {}).get('rate', 'Consult local agricultural extension.')
            
            recommendation = {
                'fertilizer': fertilizer_name,
                'application_rate': application_rate,
                'description': description,
                'crop_type': crop_type.title(),
                'npk_values': f"N: {n} kg/ha, P: {p} kg/ha, K: {k} kg/ha",
                'growing_conditions': {
                    'ph': ph,
                    'rainfall': rainfall,
                    'humidity': humidity
                }
            }

        except Exception as e:
            logging.error(f"Error in fertilizer recommendation: {str(e)}")
            flash(f'Error making prediction: {str(e)}', 'danger')
            return render_template('fertilizer_recommendation.html', form=form)

    return render_template('fertilizer_recommendation.html', form=form, recommendation=recommendation)

from sqlalchemy import or_
import re
import logging
import random

@app.route('/government-schemes', methods=['GET', 'POST'])
def government_schemes():
    """Route for government schemes information with search and AI suggestions"""
    search_query = request.args.get('query', '')
    schemes = []

    if search_query:
        # Search in database
        db_schemes = GovernmentScheme.query.filter(
            or_(
                GovernmentScheme.name.ilike(f'%{search_query}%'),
                GovernmentScheme.description.ilike(f'%{search_query}%'),
                GovernmentScheme.eligibility.ilike(f'%{search_query}%')
            )
        ).all()

        # Convert DB objects to dictionaries for the template
        if db_schemes:
            for scheme in db_schemes:
                schemes.append({
                    'name': scheme.name,
                    'description': scheme.description,
                    'eligibility': scheme.eligibility,
                    'benefits': 'Support and assistance for agricultural development.',
                    'link': scheme.apply_link
                })

        # If no schemes found, use pattern matching to generate response
        if not schemes:
            try:
                logging.info(f"AI generating info for: {search_query}")
                scheme_info = generate_scheme_info(search_query)

                # Save to database
                new_scheme = GovernmentScheme(
                    name=scheme_info['name'],
                    description=scheme_info.get('description', ''),
                    eligibility=scheme_info.get('eligibility', ''),
                    benefits=scheme_info.get('benefits', ''),
                    apply_link=scheme_info.get('link', '')
                )
                db.session.add(new_scheme)
                db.session.commit()

                # Create a search fallback URL
                google_search_url = f"https://www.google.com/search?q={new_scheme.name.replace(' ', '+')}+official+website+apply"

                # Create a dictionary for the template
                schemes = [{
                    'name': new_scheme.name,
                    'description': new_scheme.description,
                    'eligibility': new_scheme.eligibility,
                    'benefits': new_scheme.benefits,
                    'link': new_scheme.apply_link,
                    'search_fallback': google_search_url
                }]

                # Add a flash message to indicate this is newly generated information
                flash("Information generated based on your search query. This may not represent an official scheme.", "info")
            except Exception as e:
                logging.error(f"Error generating scheme information: {str(e)}")
                import traceback
                logging.error(traceback.format_exc())
                flash("Could not find specific scheme information.", "warning")
                schemes = []
    else:
        # Show all schemes if no search
        db_schemes = GovernmentScheme.query.all()

        # Convert DB objects to dictionaries for the template
        for scheme in db_schemes:
            schemes.append({
                'name': scheme.name,
                'description': scheme.description,
                'eligibility': scheme.eligibility,
                'benefits': 'Support and assistance for agricultural development.',
                'link': scheme.apply_link
            })

    # If no schemes found in database or generated, load default schemes
    if not schemes:
        schemes = [
            {
                'name': 'Pradhan Mantri Fasal Bima Yojana (PMFBY)',
                'description': 'A crop insurance scheme that aims to reduce the premium burden on farmers and ensure early settlement of crop assurance claims for the full insured sum.',
                'eligibility': 'All farmers including sharecroppers and tenant farmers growing notified crops in notified areas.',
                'benefits': 'Comprehensive risk coverage from pre-sowing to post-harvest losses due to natural calamities.',
                'link': 'https://pmfby.gov.in/'
            },
            {
                'name': 'PM Kisan Samman Nidhi Yojana',
                'description': 'Direct income support scheme for farmers to supplement financial needs and support their agricultural activities.',
                'eligibility': 'Small and marginal farmer families having cultivable land up to 2 hectares.',
                'benefits': 'Direct benefit transfer of ₹6,000 per year in three equal installments.',
                'link': 'https://pmkisan.gov.in/'
            },
            {
                'name': 'Kisan Credit Card (KCC)',
                'description': 'Provides farmers with affordable credit for their agricultural operations.',
                'eligibility': 'All farmers, sharecroppers, tenants, SHGs, and JLGs.',
                'benefits': 'Short-term loans for cultivation needs, post-harvest expenses, and maintenance of farm assets.',
                'link': 'https://www.nabard.org/content1.aspx?id=572&catid=23&mid=530'
            }
        ]

    return render_template('government_schemes.html', schemes=schemes)

# Function to generate scheme information using Google Gemini AI
def generate_scheme_info(query):
    """Generate scheme information based on the query using Google Gemini AI"""
    import google.generativeai as genai
    import os
    import json
    import logging

    try:
        # Check if API key is present
        api_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            logging.warning("GOOGLE_API_KEY not found. Using fallback scheme generation.")
            return {
                'name': f'Government Support for {query.title()}',
                'description': f'A dedicated support program focused on addressed the specific needs of farmers interested in {query}.',
                'eligibility': 'All registered farmers and agricultural stakeholders.',
                'link': 'https://agricoop.nic.in/'
            }

        # Configure the API with your key
        genai.configure(api_key=api_key)

        # Set up the model - use one of the available models
        model = genai.GenerativeModel('models/gemini-2.5-flash')

        # Create a prompt that instructs the model to generate information about agricultural schemes
        prompt = f"""
        Generate information about an agricultural government scheme related to this user query: "{query}"

        First, determine if the query contains an abbreviation or short form of a known Indian agricultural scheme:
        - PM-KISAN = Pradhan Mantri Kisan Samman Nidhi
        - PMFBY = Pradhan Mantri Fasal Bima Yojana
        - KCC = Kisan Credit Card
        - PMKSY = Pradhan Mantri Krishi Sinchayee Yojana
        - PKVY = Paramparagat Krishi Vikas Yojana
        - RKVY = Rashtriya Krishi Vikas Yojana
        - NFSM = National Food Security Mission
        - NHM = National Horticulture Mission
        - SMAM = Sub-Mission on Agricultural Mechanization
        - MIDH = Mission for Integrated Development of Horticulture

        The response should be in this exact format:
        {{
            "name": "The official name of the scheme, including any acronym",
            "description": "A 2-3 sentence description of what the scheme does and its purpose",
            "eligibility": "The eligibility criteria for farmers to apply for this scheme",
            "benefits": "Key financial and technical benefits offered to the farmers",
            "link": "The MOST ACCURATE official government website URL (ending in .gov.in or .nic.in). PRIORITIZE deep links to the specific scheme page on https://myscheme.gov.in/ or https://india.gov.in/ if possible. If a specific deep link is unavailable, use the most relevant department landing page."
        }}

        If the query contains an abbreviation or short form, provide accurate information about the actual scheme it refers to.
        If the query doesn't match any known agricultural scheme, create a plausible scheme that would address the agricultural needs mentioned.

        For queries related to Indian agricultural schemes, be precise and factual about existing schemes.

        Ensure the response is only in JSON format with no additional text.
        """

        # Generate content
        response = model.generate_content(prompt)

        # Parse the response to extract the JSON
        response_text = response.text

        
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        scheme_info = json.loads(response_text)

        # Validate and clean the link
        if 'link' in scheme_info:
            link = scheme_info['link'].strip()
            if not link.startswith('http'):
                scheme_info['link'] = f"https://{link}" if '.' in link else "https://agricoop.nic.in"
            
            # If the link is too generic, try to make it slightly more specific or keep as is
            if scheme_info['link'] in ["https://agricoop.nic.in", "https://agricoop.nic.in/"]:
                # Known fallback
                pass

        return scheme_info

    except Exception as e:
        logging.error(f"Error generating scheme information: {str(e)}")
        # Return a default scheme info if generation fails
        return {
            'name': f'Agricultural Scheme for {query.title()}',
            'description': 'A government scheme to support farmers with financial assistance and technical guidance.',
            'eligibility': 'All registered farmers',
            'benefits': 'Information not available',
            'link': 'https://agricoop.nic.in/'
        }