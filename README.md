# Electricity Billing System - Django MVT

A complete electricity billing system built with Django using the MVT (Model-View-Template) pattern, PyMySQL for direct SQL database access, and Tailwind CSS for styling.

---

## 📋 Table of Contents
- [Quick Start](#quick-start)
- [Login Credentials](#login-credentials)
- [Project Structure](#project-structure)
- [File Descriptions](#file-descriptions)
- [Features](#features)
- [Database](#database)
- [How It Works](#how-it-works)
- [Development](#development)

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 2. Configure Database
Edit `electricity_system/settings.py` (lines 99-108) with your MySQL credentials:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'electricity_db',      # Your database name
        'USER': 'root',                 # Your MySQL username
        'PASSWORD': 'your_password',    # Your MySQL password
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

### 3. Create MySQL Database
```sql
CREATE DATABASE electricity_db;
```

### 4. Run Migrations
```bash
python manage.py migrate
```

### 5. Initialize Database Tables & Admin
```bash
python fix_admin_table.py
```

### 6. Start Server
```bash
python manage.py runserver
```

### 7. Access Application
Open: http://127.0.0.1:8000/login/

---

## 🔐 Login Credentials

**Email:** admin@flat.com  
**Password:** Admin@123

---

## 📁 Project Structure

```
elec_sol/
├── electricity_system/          # Django project settings
│   ├── settings.py             # Main configuration
│   ├── urls.py                 # Root URL routing
│   └── wsgi.py/asgi.py         # Server deployment
│
├── bills/                       # Main Django app
│   ├── views.py                # All business logic & controllers
│   ├── urls.py                 # App URL routing
│   ├── db_utils.py             # Direct SQL database functions
│   └── models.py               # Django models (minimal, not used for queries)
│
├── templates/bills/             # HTML templates
│   ├── login.html              # Admin login page
│   ├── dashboard.html          # Main dashboard with bill list
│   ├── add_bill.html           # Create new bill form
│   ├── edit_bill.html          # Edit existing bill form
│   └── import_excel.html       # Excel file upload interface
│
├── static/                      # Static files (CSS, JS, images)
│   ├── css/                    # Custom stylesheets
│   ├── js/                     # JavaScript files
│   └── images/                 # Image assets
│
├── backend/                     # Legacy Flask files (not used)
│   └── requirements.txt        # Use this for pip install
│
├── init_db.py                   # Database initialization script
├── fix_admin_table.py          # Fix admin table & create user
├── excel_to_json.py            # Standalone Excel converter
├── create_sample_excel.py      # Generate sample Excel file
└── README.md                    # This file
```

---

## 📄 File Descriptions

### **Core Django Files**

#### `electricity_system/settings.py`
- **Purpose:** Main Django configuration file
- **Contains:** Database config, installed apps, middleware, templates, static files settings
- **Important Settings:**
  - `DATABASES`: MySQL connection configuration
  - `INSTALLED_APPS`: Django apps (optimized to reduce database overhead)
  - `TEMPLATES`: Template engine configuration
  - `STATIC_URL/ROOT`: Static file serving

#### `electricity_system/urls.py`
- **Purpose:** Root URL routing
- **Routes:**
  - `/` → Redirects to login
  - `/login/`, `/dashboard/`, `/bills/` → Handled by bills app
  - `/static/` → Serves CSS, JS, images

#### `bills/views.py`
- **Purpose:** All business logic and request handling
- **Functions:**
  - `login_view()`: Handles admin authentication
  - `logout_view()`: Destroys session
  - `dashboard_view()`: Shows all bills
  - `add_bill_view()`: Create new electricity bill
  - `edit_bill_view()`: Update existing bill
  - `delete_bill_view()`: Remove bill
  - `search_bills_view()`: Search by name/email/quarter
  - `import_excel_view()`: Bulk import from Excel
  - `admin_required()`: Decorator to protect routes

#### `bills/db_utils.py`
- **Purpose:** Direct SQL database operations (no ORM)
- **Key Functions:**
  - `get_db_connection()`: Creates PyMySQL connection
  - `execute_query()`: Run any SQL query safely
  - `create_tables()`: Initialize database tables
  - `verify_admin()`: Check admin login credentials
  - `get_all_bills()`: Fetch all electricity bills
  - `create_bill()`, `update_bill()`, `delete_bill()`: CRUD operations
  - `search_bills()`: Search functionality
  - `bulk_insert_bills()`: Batch insert from Excel
- **Why Direct SQL?**
  - Faster performance
  - Full control over queries
  - No ORM overhead
  - Easier to optimize for specific use cases

#### `bills/urls.py`
- **Purpose:** App-specific URL routing
- **Routes:**
  - `GET /login/` → Login page
  - `POST /login/` → Process login
  - `GET /logout/` → Logout and clear session
  - `GET /dashboard/` → Show all bills
  - `GET /bills/add/` → Add bill form
  - `POST /bills/add/` → Create bill
  - `GET /bills/edit/<id>/` → Edit bill form
  - `POST /bills/edit/<id>/` → Update bill
  - `POST /bills/delete/<id>/` → Delete bill
  - `GET /bills/search/` → Search bills
  - `GET /bills/import-excel/` → Excel import page
  - `POST /bills/import-excel/` → Process Excel upload

### **Template Files**

#### `templates/bills/login.html`
- **Purpose:** Admin login interface
- **Features:** Email/password form, error messages, styled with Tailwind CSS

#### `templates/bills/dashboard.html`
- **Purpose:** Main dashboard showing all electricity bills
- **Features:** 
  - Table view of all bills
  - Search functionality
  - Edit/Delete actions
  - Add new bill button
  - Import Excel button
  - Logout option

#### `templates/bills/add_bill.html`
- **Purpose:** Form to create new electricity bill
- **Fields:** Name, address, quarter type, current reading, mobile, email, comments, outstanding, billing month, status

#### `templates/bills/edit_bill.html`
- **Purpose:** Form to update existing bill
- **Features:** Pre-filled with current data, same fields as add form

#### `templates/bills/import_excel.html`
- **Purpose:** Drag-and-drop Excel file upload interface
- **Features:**
  - Modern drag-and-drop UI
  - File validation (.xlsx, .xls)
  - Bulk import of bills
  - Sample Excel download link

### **Utility Scripts**

#### `init_db.py`
- **Purpose:** Initialize database with tables and default admin user
- **When to run:** First time setup or when tables are missing
- **What it does:**
  1. Creates `electricity_bills` table
  2. Creates `admin_users` table
  3. Inserts default admin (admin@flat.com / Admin@123)

#### `fix_admin_table.py`
- **Purpose:** Fix admin_users table schema issues
- **When to run:** If admin login fails or admin user not found
- **What it does:**
  1. Drops existing admin_users table
  2. Creates table with correct schema
  3. Inserts default admin user

#### `excel_to_json.py`
- **Purpose:** Standalone script to convert Excel files to JSON
- **Usage:** `python excel_to_json.py`
- **Use case:** Testing or manual data conversion

#### `create_sample_excel.py`
- **Purpose:** Generate sample Excel file for testing import feature
- **Usage:** `python create_sample_excel.py`
- **Output:** `sample_electricity_bills.xlsx`

### **Configuration Files**

#### `backend/requirements.txt`
- **Purpose:** Python package dependencies
- **Key packages:**
  - `Django>=6.0,<6.1` - Web framework
  - `PyMySQL>=1.0.2` - MySQL connector
  - `openpyxl>=3.0.10` - Excel file handling
  - `pandas>=1.5.0` - Data processing for Excel import

#### `.gitignore`
- **Purpose:** Exclude unnecessary files from git
- **Excludes:** `__pycache__/`, `.pyc`, `*.sqlite3`, `.venv/`, `instance/`

---

## ✨ Features

### 1. **Admin Authentication**
- Secure login system
- Session-based authentication
- Custom admin decorator for route protection

### 2. **Bill Management (CRUD)**
- ✅ **Create**: Add new electricity bills
- 📖 **Read**: View all bills in dashboard
- ✏️ **Update**: Edit existing bills
- ❌ **Delete**: Remove bills with confirmation

### 3. **Search Functionality**
- Search by name
- Search by email
- Search by quarter type
- Real-time results

### 4. **Excel Import**
- Drag-and-drop interface
- Bulk import from Excel files (.xlsx, .xls)
- Data validation
- Automatic insertion into database

### 5. **Responsive UI**
- Tailwind CSS styling
- Mobile-friendly design
- Modern, clean interface

---

## 🗄️ Database

### **MySQL Configuration**

The application uses MySQL with PyMySQL connector (not Django ORM).

### **Tables**

#### `electricity_bills`
```sql
CREATE TABLE electricity_bills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    address VARCHAR(200) NOT NULL,
    previous_reading VARCHAR(10) NOT NULL,
    current_reading FLOAT NOT NULL,
    mobile_number VARCHAR(15) NOT NULL,
    email VARCHAR(120) NOT NULL,
    comments TEXT,
    outstanding FLOAT DEFAULT 0.0,
    billing_month VARCHAR(20) DEFAULT '',
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

#### `admin_users`
```sql
CREATE TABLE admin_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(120) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'admin',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### `django_session` (Django built-in)
```sql
-- Created automatically by Django migrations
-- Stores user session data
```

### **Why These Tables Only?**

The Django configuration uses minimal apps to keep the database lean:

**Django Built-in Tables (auto-created by migrations):**
- `django_session` - Stores user login sessions (essential)
- `django_migrations` - Tracks database migrations (essential)
- `django_admin_log`, `auth_user`, `auth_group`, `auth_permission`, `django_content_type` - Created by Django but **not actively used** since we use custom authentication with direct SQL

**Custom Tables (actively used):**
- ✅ `electricity_bills` - Your main data
- ✅ `admin_users` - Custom admin authentication

**Total:** ~9 tables in MySQL, but only **3 are actively used** (electricity_bills, admin_users, django_session).

**To minimize database costs:**
- We use direct SQL (PyMySQL) instead of Django ORM for all business logic
- We don't use Django's User model or permissions system
- Django's built-in tables remain but are mostly empty/unused
- Consider removing unused Django tables in production after verifying they're not needed

---

## ⚙️ How It Works

### **Request Flow**

1. **User visits** `/login/`
2. **Django** routes to `bills.views.login_view()`
3. **View** renders `templates/bills/login.html`
4. **User submits** form (email + password)
5. **View** calls `verify_admin()` in `db_utils.py`
6. **db_utils** runs direct SQL: `SELECT * FROM admin_users WHERE email = ?`
7. **If valid** → Set session variables, redirect to `/dashboard/`
8. **If invalid** → Show error message

### **Database Access**

```python
# Direct SQL (no ORM)
from bills.db_utils import execute_query

# Example: Get all bills
bills = execute_query(
    "SELECT * FROM electricity_bills ORDER BY created_at DESC",
    fetch_all=True
)

# Example: Create bill
execute_query(
    "INSERT INTO electricity_bills (name, address, ...) VALUES (%s, %s, ...)",
    params=('John Doe', '123 Main St', ...),
    commit=True
)
```

### **Authentication**

```python
# Check if user is logged in
if 'admin_id' in request.session:
    admin_email = request.session['admin_email']
    # User is authenticated
```

---

## 🛠️ Development

### **Common Commands**

```bash
# Start development server
python manage.py runserver

# Create new migrations (after model changes)
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser (Django admin - not needed for this project)
python manage.py createsuperuser

# Access Python shell with Django context
python manage.py shell

# Check for errors
python manage.py check
```

### **Testing Excel Import**

1. Generate sample Excel file:
   ```bash
   python create_sample_excel.py
   ```

2. Go to http://127.0.0.1:8000/bills/import-excel/

3. Upload `sample_electricity_bills.xlsx`

4. Check dashboard for imported bills

### **Troubleshooting**

#### Issue: "Table 'admin_users' doesn't exist"
**Solution:** Run `python fix_admin_table.py`

#### Issue: "Invalid email or password"
**Solution:** Default credentials are:
- Email: admin@flat.com
- Password: Admin@123

#### Issue: Session errors
**Solution:** Make sure `django.contrib.sessions` is in `INSTALLED_APPS` and run `python manage.py migrate`

#### Issue: Static files not loading
**Solution:** 
```bash
python manage.py collectstatic
```

#### Issue: MySQL connection error
**Solution:** Check database credentials in `settings.py` and ensure MySQL server is running

---

## 📦 Deployment

### **Production Checklist**

1. ✅ Set `DEBUG = False` in `settings.py`
2. ✅ Configure `ALLOWED_HOSTS` with your domain
3. ✅ Use environment variables for sensitive data (SECRET_KEY, DB_PASSWORD)
4. ✅ Run `python manage.py collectstatic`
5. ✅ Use a production server (Gunicorn, uWSGI) instead of `runserver`
6. ✅ Set up HTTPS/SSL certificate
7. ✅ Configure MySQL for production (proper user permissions, backups)
8. ✅ Use strong admin passwords
9. ✅ Enable MySQL query logging for auditing

### **Environment Variables (Recommended)**

Create `.env` file:
```env
DEBUG=False
SECRET_KEY=your-secret-key-here
DB_NAME=electricity_db
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=your_db_host
DB_PORT=3306
```

Then in `settings.py`:
```python
import os
from dotenv import load_dotenv

load_dotenv()

DEBUG = os.getenv('DEBUG', 'False') == 'True'
SECRET_KEY = os.getenv('SECRET_KEY')
# ... etc
```

---

## 📝 Notes

- **No Django ORM:** This project uses direct SQL queries via PyMySQL for better performance and control
- **Custom Authentication:** No Django's built-in User model, we use `admin_users` table
- **Minimal Django Apps:** Only essential apps are installed to reduce database overhead
- **Session-based Auth:** Login sessions are stored in `django_session` table
- **Tailwind CSS:** Loaded via CDN in templates for quick styling

---

## 🤝 Support

If you encounter any issues:

1. Check this README for troubleshooting steps
2. Verify database connection in `settings.py`
3. Ensure all migrations are applied: `python manage.py migrate`
4. Run `python fix_admin_table.py` if admin login fails
5. Check Django server logs for detailed error messages

---

## 📜 License

This project is for internal use.

---

**Built with ❤️ using Django MVT, PyMySQL, and Tailwind CSS**
