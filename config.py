import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # XAMPP MySQL Configuration
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+mysqlconnector://root:@localhost/environment_monitoring'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # File upload settings
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB max file size
    UPLOAD_FOLDER = 'static/uploads'
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    
    # Session settings
    PERMANENT_SESSION_LIFETIME = timedelta(days=1)
    
    # Malawi districts
    MALAWI_DISTRICTS = [
        'Blantyre', 'Lilongwe', 'Mzuzu', 'Zomba', 'Kasungu', 'Mangochi', 
        'Salima', 'Machinga', 'Dedza', 'Ntcheu', 'Nkhotakota', 'Rumphi', 
        'Mzimba', 'Karonga', 'Chitipa', 'Nsanje', 'Chikwawa', 'Thyolo', 
        'Mulanje', 'Phalombe', 'Balaka'
    ]
    
    # Incident categories
    INCIDENT_CATEGORIES = [
        'deforestation', 'charcoal_burning', 'pollution', 'poaching',
        'illegal_mining', 'illegal_dumping', 'other'
    ]