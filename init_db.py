"""
Initialize database tables and create default admin user
Run this script once to set up your database
"""
import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'electricity_system.settings')
django.setup()

from bills.db_utils import create_tables, execute_query

def initialize_database():
    """Initialize database with tables and default data"""
    print("Creating database tables...")
    try:
        create_tables()
        print("✓ Tables created successfully!")
    except Exception as e:
        print(f"✗ Error creating tables: {e}")
        return

    # Create default admin user
    print("\nCreating default admin user...")
    try:
        # Check if admin already exists
        existing_admin = execute_query(
            "SELECT id FROM admin_users WHERE email = %s",
            params=('admin@flat.com',),
            fetch_one=True
        )
        
        if existing_admin:
            print("✓ Admin user already exists!")
        else:
            # Create new admin
            execute_query(
                "INSERT INTO admin_users (email, password, role) VALUES (%s, %s, %s)",
                params=('admin@flat.com', 'Admin@123', 'super_admin'),
                commit=True
            )
            print("✓ Default admin user created successfully!")
            print("\n=== Login Credentials ===")
            print("Email: admin@flat.com")
            print("Password: Admin@123")
            print("========================\n")
    except Exception as e:
        print(f"✗ Error creating admin user: {e}")

if __name__ == '__main__':
    print("=" * 50)
    print("Database Initialization Script")
    print("=" * 50)
    initialize_database()
    print("\n" + "=" * 50)
    print("Initialization Complete!")
    print("=" * 50)
