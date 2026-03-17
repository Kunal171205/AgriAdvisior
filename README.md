# AgriAdvisor: AI-Powered Smart Farming Solution

AgriAdvisor is a modern web application designed to empower farmers with data-driven insights. It leverages Machine Learning for crop and fertilizer recommendations and Generative AI to provide up-to-date information on government agricultural schemes.

## 🌟 Key Features

### 1. AI-Driven Government Scheme Search
- **Smart Search**: Powered by Google Gemini AI (`gemini-2.5-flash`) to find schemes based on natural language queries or abbreviations (e.g., "PM-KISAN", "KCC").
- **Reliable Links**: Prioritizes official portals like `myscheme.gov.in` and provides direct "Visit Official Website" links.
- **Search Fallback**: Integrates a Google Search backup for every scheme to ensure users always find the information they need.

### 2. Verified Machine Learning Recommendations
- **Crop Recommendation**: Analyzes Soil NPK (Nitrogen, Phosphorus, Potassium), Temperature, Humidity, and pH to recommend the most suitable crop with confidence scores.
- **Fertilizer Recommendation**: Suggests specific fertilizer groups based on crop type and soil conditions, using a verified ML model pipeline.
- **Pure ML Logic**: All recommendations are derived directly from trained models, ensuring data-driven accuracy without hardcoded fallbacks.

### 3. Integrated Tools
- **Soil Test PDF Parser**: (Beta) Extract data directly from soil test reports using OCR technology.
- **Real-time Weather**: Potential integration for fetching localized climate data for better recommendations.
- **User Management**: Secure authentication system for personalized history and saved schemes.

## 🛠️ Tech Stack
- **Backend**: Flask (Python)
- **AI/ML**: Google Generative AI (Gemini), Scikit-learn, Pandas, Pickle
- **Database**: SQLAlchemy (SQLite for development)
- **Frontend**: Bootstrap 5, Vanilla CSS
- **Utilities**: PyTesseract (OCR), Requests

## 🚀 Quick Start

### 1. Setup Environment
1. Clone the repository.
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   source venv/bin/activate  # Linux/Mac
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### 2. Configuration
Create a `.env` file in the root directory and add your API keys:
```env
SESSION_SECRET=your_random_secret
GOOGLE_API_KEY=your_gemini_api_key
WEATHER_API_KEY=your_openweathermap_key
```

### 3. Run the App
The database initializes automatically on startup.
```bash
python main.py
```
Access the application at `http://127.0.0.1:5000`.

## 📁 Project Structure
- `app.py`: Flask application factory and core configuration.
- `routes.py`: Application logic, AI prompt engineering, and ML prediction endpoints.
- `models.py`: Database schema for Users and Government Schemes.
- `attached_assets/`: Contains the verified `.pkl` model files for ML recommendations.
- `static/` & `templates/`: Frontend assets and HTML layouts.
- `utils.py`: OCR and weather API utility functions.

---
*Developed to bridge the gap between technology and traditional farming.*
