from flask import Flask, render_template
import routes
from flask_login import LoginManager
from models import User
from app import app, db

# Add this line to ensure all routes are imported correctly
from routes import index, crop_recommendation, fertilizer_recommendation, government_schemes

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)