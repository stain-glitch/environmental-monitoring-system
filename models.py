from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='citizen')  # 'citizen' or 'admin'
    district = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships - FIXED: Specify foreign_keys to resolve ambiguity
    reports = db.relationship('IncidentReport', 
                            foreign_keys='IncidentReport.user_id', 
                            backref='reporter', 
                            lazy='dynamic')
    
    verified_reports = db.relationship('IncidentReport', 
                                     foreign_keys='IncidentReport.verified_by', 
                                     backref='verifier', 
                                     lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class IncidentReport(db.Model):
    __tablename__ = 'incident_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    confidence_score = db.Column(db.Float, default=0.0)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    district = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, verified, resolved, unresolved
    photo_path = db.Column(db.String(500))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    verified_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    verified_at = db.Column(db.DateTime)
    admin_notes = db.Column(db.Text)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'category': self.category,
            'confidence_score': self.confidence_score,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'district': self.district,
            'status': self.status,
            'photo_path': self.photo_path,
            'user_id': self.user_id,
            'created_at': self.created_at.isoformat(),
            'reporter_name': self.reporter.username if self.reporter else 'Unknown'
        }
    
    def __repr__(self):
        return f'<IncidentReport {self.title}>'

class IncidentCategory(db.Model):
    __tablename__ = 'incident_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    keywords_en = db.Column(db.Text, nullable=False)  # JSON list of English keywords
    keywords_ny = db.Column(db.Text, nullable=False)  # JSON list of Chichewa keywords
    
    def get_english_keywords(self):
        return json.loads(self.keywords_en)
    
    def get_chichewa_keywords(self):
        return json.loads(self.keywords_ny)

class SystemLog(db.Model):
    __tablename__ = 'system_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(200), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    ip_address = db.Column(db.String(45))
    
    user = db.relationship('User', backref='logs')