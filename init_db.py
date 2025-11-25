#!/usr/bin/env python3
"""
Database initialization script for XAMPP - FIXED VERSION
"""

import os
import sys
import json

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from models import User, IncidentCategory

def init_database():
    """Initialize database tables and create admin user"""
    
    app = create_app()
    
    with app.app_context():
        try:
            # Drop all tables first (optional - comment out if you want to keep existing data)
            # db.drop_all()
            
            # Create all tables
            db.create_all()
            print("✅ Database tables created successfully!")
            
            # Check if admin user exists
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                # Create admin user
                admin = User(
                    username='admin',
                    email='admin@example.com',
                    district='Lilongwe',
                    role='admin'
                )
                admin.set_password('admin123')
                db.session.add(admin)
                db.session.commit()
                print("✅ Admin user created:")
                print("   Username: admin")
                print("   Password: admin123")
                print("   Role: Administrator")
            else:
                print("ℹ️  Admin user already exists")
                
            # Create default incident categories
            categories_data = {
                'deforestation': {
                    'en': ['tree cutting', 'deforestation', 'forest clearing', 'logging', 'timber', 'forest fire', 'burning trees'],
                    'ny': ['kutema mitengo', 'kutema thonje', 'kulima m\'matondo', 'kutentha mitengo']
                },
                'charcoal_burning': {
                    'en': ['charcoal', 'charcoal burning', 'charcoal production', 'charcoal kiln', 'makala'],
                    'ny': ['kukha makala', 'kutentha makala', 'malangalanga', 'makala']
                },
                'pollution': {
                    'en': ['pollution', 'chemical spill', 'water pollution', 'air pollution', 'waste', 'contamination', 'smoke'],
                    'ny': ['kudyetsa madzi', 'kudyetsa mpweya', 'zinyalala', 'utsi', 'makemikale']
                },
                'poaching': {
                    'en': ['poaching', 'illegal hunting', 'wildlife', 'animal killing', 'bush meat', 'snare', 'trap'],
                    'ny': ['kukolola', 'kuwawa nyama', 'kujalira nyama', 'kuomba nyama']
                },
                'illegal_mining': {
                    'en': ['illegal mining', 'mining', 'gold mining', 'sand mining', 'quarry', 'excavation'],
                    'ny': ['kukumba mwankhanza', 'kukumba golide', 'kukumba mchenga', 'kukumba madoti']
                },
                'illegal_dumping': {
                    'en': ['illegal dumping', 'waste dumping', 'garbage dump', 'refuse', 'littering', 'dump site'],
                    'ny': ['kutaya zinyalala', 'malo otayira zinyalala', 'kutaya zinyalala mwankhanza']
                },
                'other': {
                    'en': ['other', 'miscellaneous', 'unknown'],
                    'ny': ['zina', 'zosadziwika']
                }
            }
            
            categories_created = 0
            for category_name, keywords in categories_data.items():
                existing = IncidentCategory.query.filter_by(name=category_name).first()
                if not existing:
                    category = IncidentCategory(
                        name=category_name,
                        keywords_en=json.dumps(keywords['en']),
                        keywords_ny=json.dumps(keywords['ny'])
                    )
                    db.session.add(category)
                    categories_created += 1
            
            db.session.commit()
            print(f"✅ {categories_created} incident categories created")
            
            # Create a test citizen user
            test_user = User.query.filter_by(username='testuser').first()
            if not test_user:
                citizen = User(
                    username='testuser',
                    email='citizen@example.com',
                    district='Blantyre',
                    role='citizen'
                )
                citizen.set_password('test123')
                db.session.add(citizen)
                db.session.commit()
                print("✅ Test citizen user created:")
                print("   Username: testuser")
                print("   Password: test123")
                print("   Role: Citizen")
            
            print("\n🎉 Database initialization completed successfully!")
            print("\nYou can now login with:")
            print("   Admin:     username 'admin', password 'admin123'")
            print("   Citizen:   username 'testuser', password 'test123'")
            
        except Exception as e:
            print(f"❌ Database initialization failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == "__main__":
    print("🚀 Initializing Database for Environmental Monitoring System")
    print("Using XAMPP MySQL configuration")
    init_database()