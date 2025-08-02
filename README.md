# 🏢 Tenant Management System (Flask + PostgreSQL)

A web-based apartment management system for tenants, workers, and admins. Built using Flask and PostgreSQL with role-based access and REST APIs.

> ✅ **Project Completed: December 2024**

---

## 🔧 Key Features

### 👤 Tenant
- Login securely
- View other tenants on the same floor
- Raise maintenance requests

### 🛠️ Worker
- Login to view personal info
- View maintenance requests
- Request leave with reason and days

### 👨‍💼 Admin
- Login to view tenant and lease details
- Manage and view worker leave requests

---

## ⚙️ Tech Stack

| Layer     | Technology      |
|-----------|-----------------|
| Backend   | Flask (Python)  |
| Database  | PostgreSQL      |
| Frontend  | HTML + Jinja2 |
| ORM       | psycopg2        |

---

## 🏁 How to Run Locally

### 1. Clone the Repository


git clone https://github.com/Akshaya3SK/flat_managemen.git
cd flats_management

#To install dependencies

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

#To run app

python app.py  


#Folder Structure

flats/
├── app.py
├── requirements.txt
├── templates/
│   ├── admin_login.html
│   ├── administration.html
│   ├── index.html
│   ├── tenant_log.html
│   ├── tenants_dashboard.html
│   ├── view_tenants.html
│   ├── visitors.html
│   ├── worker_dashboard.html
│   ├── worker_login.html
│   └── tenents_log.html
