
from main import app, db
from models import User
from werkzeug.security import generate_password_hash

def init_database():
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Check if primary admin exists
        admin = User.query.filter_by(email='ikpedesire5@gmail.com').first()
        
        if not admin:
            # Create new admin user
            admin = User(
                email='ikpedesire5@gmail.com',
                name='Admin User',
                password_hash=generate_password_hash('didi5566'),
                is_admin=True,
                email_verified=True
            )
            db.session.add(admin)
            print("✓ Primary admin user created successfully!")
        else:
            # Update existing admin credentials
            admin.name = 'Admin User'
            admin.password_hash = generate_password_hash('didi5566')
            admin.is_admin = True
            admin.email_verified = True
            print("✓ Primary admin user credentials updated successfully!")
        
        # Check if backup admin exists
        backup_admin = User.query.filter_by(email='backup@helpinghands.com').first()
        
        if not backup_admin:
            # Create backup admin user
            backup_admin = User(
                email='backup@helpinghands.com',
                name='Backup Admin',
                password_hash=generate_password_hash('backup@5566'),
                is_admin=True,
                email_verified=True
            )
            db.session.add(backup_admin)
            print("✓ Backup admin user created successfully!")
        else:
            # Update existing backup admin credentials
            backup_admin.name = 'Backup Admin'
            backup_admin.password_hash = generate_password_hash('backup@5566')
            backup_admin.is_admin = True
            backup_admin.email_verified = True
            print("✓ Backup admin user credentials updated successfully!")
        
        db.session.commit()
        
        print("\n=== Admin Login Credentials ===")
        print(f"Primary Admin:")
        print(f"  Email: ikpedesire5@gmail.com")
        print(f"  Password: didi5566")
        print(f"\nBackup Admin:")
        print(f"  Email: backup@helpinghands.com")
        print(f"  Password: backup@5566")
        print("================================\n")


if __name__ == '__main__':
    init_database()
