"""
Database utility functions using PyMySQL for direct SQL operations
This module provides functions to interact with MySQL database without ORM
"""
import pymysql
from django.conf import settings


def get_db_connection():
    """Create and return a database connection"""
    db_config = settings.DATABASES['default']
    connection = pymysql.connect(
        host=db_config['HOST'],
        user=db_config['USER'],
        password=db_config['PASSWORD'],
        database=db_config['NAME'],
        port=int(db_config['PORT']),
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    return connection


def execute_query(query, params=None, fetch_one=False, fetch_all=False, commit=False):
    """
    Execute a SQL query with parameters
    
    Args:
        query: SQL query string
        params: tuple or dict of parameters
        fetch_one: boolean to fetch single result
        fetch_all: boolean to fetch all results
        commit: boolean to commit transaction
    
    Returns:
        Result of query execution or None
    """
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            
            if fetch_one:
                result = cursor.fetchone()
            elif fetch_all:
                result = cursor.fetchall()
            else:
                result = cursor.lastrowid if commit else None
            
            if commit:
                connection.commit()
            
            return result
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        connection.close()


def create_tables():
    """Create necessary database tables"""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # Create electricity_bills table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS electricity_bills (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    address VARCHAR(200) NOT NULL,
                    previous_reading FLOAT NOT NULL,
                    current_reading FLOAT NOT NULL,
                    mobile_number VARCHAR(15) NOT NULL,
                    email VARCHAR(120) NOT NULL,
                    comments TEXT,
                    outstanding FLOAT DEFAULT 0.0,
                    billing_month VARCHAR(20) DEFAULT '',
                    status VARCHAR(20) DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
            
            # Create admin_users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admin_users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    email VARCHAR(120) NOT NULL UNIQUE,
                    password VARCHAR(255) NOT NULL,
                    role VARCHAR(20) DEFAULT 'admin',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            connection.commit()
            print("Tables created successfully")
    except Exception as e:
        connection.rollback()
        print(f"Error creating tables: {e}")
        raise e
    finally:
        connection.close()


# Bill CRUD Operations

def get_all_bills():
    """Fetch all bills from database"""
    query = """
        SELECT id, name, address, previous_reading, current_reading, 
               mobile_number, email, comments, outstanding, 
               billing_month, status, created_at, updated_at
        FROM electricity_bills
        ORDER BY created_at DESC
    """
    return execute_query(query, fetch_all=True) or []


def get_bill_by_id(bill_id):
    """Fetch a specific bill by ID"""
    query = """
        SELECT id, name, address, previous_reading, current_reading, 
               mobile_number, email, comments, outstanding, 
               billing_month, status, created_at, updated_at
        FROM electricity_bills
        WHERE id = %s
    """
    return execute_query(query, params=(bill_id,), fetch_one=True)


def create_bill(data):
    """Create a new bill"""
    query = """
        INSERT INTO electricity_bills 
        (name, address, previous_reading, current_reading, mobile_number, 
         email, comments, outstanding, billing_month, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        data['name'],
        data['address'],
        data['previous_reading'],
        data['current_reading'],
        data['mobile_number'],
        data['email'],
        data.get('comments', ''),
        data.get('outstanding', 0.0),
        data['billing_month'],
        data.get('status', 'pending')
    )
    return execute_query(query, params=params, commit=True)


def update_bill(bill_id, data):
    """Update an existing bill"""
    query = """
        UPDATE electricity_bills
        SET name = %s, address = %s, previous_reading = %s, 
            current_reading = %s, mobile_number = %s, email = %s,
            comments = %s, outstanding = %s, billing_month = %s, status = %s
        WHERE id = %s
    """
    params = (
        data['name'],
        data['address'],
        data['previous_reading'],
        data['current_reading'],
        data['mobile_number'],
        data['email'],
        data.get('comments', ''),
        data.get('outstanding', 0.0),
        data.get('billing_month', ''),
        data.get('status', 'pending'),
        bill_id
    )
    execute_query(query, params=params, commit=True)
    return True


def delete_bill(bill_id):
    """Delete a bill"""
    query = "DELETE FROM electricity_bills WHERE id = %s"
    execute_query(query, params=(bill_id,), commit=True)
    return True


def search_bills(search_term):
    """Search bills by name, address, or mobile number"""
    query = """
        SELECT id, name, address, previous_reading, current_reading, 
               mobile_number, email, comments, outstanding, 
               billing_month, status, created_at, updated_at
        FROM electricity_bills
        WHERE name LIKE %s OR address LIKE %s OR mobile_number LIKE %s
        ORDER BY created_at DESC
    """
    search_pattern = f"%{search_term}%"
    return execute_query(query, params=(search_pattern, search_pattern, search_pattern), fetch_all=True) or []


# Admin Operations

def verify_admin(email, password):
    """Verify admin credentials"""
    query = "SELECT id, email, role FROM admin_users WHERE email = %s AND password = %s"
    return execute_query(query, params=(email, password), fetch_one=True)


def get_admin_by_email(email):
    """Get admin user by email"""
    query = "SELECT id, email, role FROM admin_users WHERE email = %s"
    return execute_query(query, params=(email,), fetch_one=True)
