from app import app, db, bcrypt
from models import User, ActivityLog
from datetime import datetime, timedelta
import random
import os
from config import BASE_DIR

def init_db():
    if not os.path.exists(os.path.join(BASE_DIR, 'database')):
        os.makedirs(os.path.join(BASE_DIR, 'database'))
        
    with app.app_context():
        # Create all tables
        db.create_all()

        # Check if admin already exists
        if not User.query.filter_by(username='admin').first():
            print("Creating admin user...")
            hashed_password = bcrypt.generate_password_hash('Admin@123!').decode('utf-8')
            admin = User(
                fullname='System Administrator',
                username='admin',
                email='admin@secureauth.pro',
                password_hash=hashed_password,
                role='admin'
            )
            db.session.add(admin)
            
            # Create a demo regular user
            print("Creating demo user...")
            demo_hashed = bcrypt.generate_password_hash('DemoUser@123').decode('utf-8')
            demo = User(
                fullname='Demo User',
                username='demouser',
                email='demo@example.com',
                password_hash=demo_hashed,
                role='user'
            )
            db.session.add(demo)
            
            db.session.commit()
            print("Users created.")
            
            # Generate some fake activity data for the charts
            print("Generating demo activity data...")
            users = [admin.id, demo.id]
            
            for i in range(7): # Last 7 days
                date = datetime.utcnow() - timedelta(days=i)
                # 3-10 successful logins per day
                for _ in range(random.randint(3, 10)):
                    log = ActivityLog(
                        user_id=random.choice(users),
                        action='Successful login',
                        timestamp=date - timedelta(hours=random.randint(0, 23)),
                        ip_address=f"192.168.1.{random.randint(1, 100)}"
                    )
                    db.session.add(log)
                
                # 0-4 failed logins per day
                for _ in range(random.randint(0, 4)):
                    log = ActivityLog(
                        user_id=random.choice(users),
                        action='Failed login attempt',
                        timestamp=date - timedelta(hours=random.randint(0, 23)),
                        ip_address=f"10.0.0.{random.randint(1, 100)}"
                    )
                    db.session.add(log)
            
            db.session.commit()
            print("Demo data generated successfully.")
            print("\n--- Default Credentials ---")
            print("Admin: admin / Admin@123!")
            print("User : demouser / DemoUser@123")
            print("---------------------------")
        else:
            print("Database already initialized.")

if __name__ == '__main__':
    init_db()
