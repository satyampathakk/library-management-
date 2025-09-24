# Library Management System

This is a **Library Management System** built with **Django**. The system allows administrators to manage books, users, memberships, fines, and book issuance efficiently. It provides a web interface for library management tasks.

---

## Features

- Admin login and management
- Create, update, and delete users (both admin and normal users)
- Manage books (add, update, remove)
- Issue and return books
- Track fines and payments
- Handle membership records
- Search and filter books and users

---

## Default Admin Login

You can log in to the application using the default admin credentials:

- **Username:** `admin`
- **Password:** `admin123`

> ⚠️ To create this admin user in your database, you need to run an SQL query as explained below.

---

## Creating the Default Admin User

Run the following SQL query in your SQLite database to create the default admin:

```sql
INSERT INTO app_user (username,email, password, role) 
VALUES ('admin', 'admin123','satyamxyz@gmail.com', 'admin');
