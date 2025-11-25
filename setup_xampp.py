#!/usr/bin/env python3
"""
XAMPP Setup Script for Environmental Monitoring System
"""

import os
import sys
import mysql.connector
from mysql.connector import Error

def test_mysql_connection():
    """Test MySQL connection with XAMPP defaults"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password=''  # XAMPP default is empty
        )
        
        if connection.is_connected():
            print("✅ MySQL connection successful!")
            return connection
    except Error as e:
        print(f"❌ MySQL connection failed: {e}")
        return None

def create_database(connection):
    """Create database if it doesn't exist"""
    try:
        cursor = connection.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS environment_monitoring")
        print("✅ Database 'environment_monitoring' created or already exists")
        cursor.close()
    except Error as e:
        print(f"❌ Database creation failed: {e}")

def setup_environment():
    """Create environment file"""
    env_content = """SECRET_KEY=your-secret-key-change-this-in-production
DATABASE_URL=mysql+mysqlconnector://root:@localhost/environment_monitoring
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    print("✅ Environment file (.env) created")

def main():
    print("🚀 XAMPP Setup for Environmental Monitoring System")
    print("=" * 50)
    
    # Test MySQL connection
    print("\n1. Testing MySQL connection...")
    connection = test_mysql_connection()
    
    if not connection:
        print("\n❌ Cannot connect to MySQL. Please ensure:")
        print("   - XAMPP is running")
        print("   - MySQL service is started")
        print("   - No password is set for root user (default XAMPP setting)")
        sys.exit(1)
    
    # Create database
    print("\n2. Creating database...")
    create_database(connection)
    
    # Create environment file
    print("\n3. Creating environment configuration...")
    setup_environment()
    
    # Close connection
    if connection.is_connected():
        connection.close()
    
    print("\n" + "=" * 50)
    print("✅ Setup completed successfully!")
    print("\nNext steps:")
    print("1. Install Python dependencies: pip install -r requirements.txt")
    print("2. Run the application: python app.py")
    print("3. Access the system at: http://localhost:5000")

if __name__ == "__main__":
    main()