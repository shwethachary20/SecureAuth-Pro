# SecureAuth Pro

SecureAuth Pro is a full-stack secure authentication web application built using **Python, Flask, and SQLite**. It demonstrates core cybersecurity principles through a modern authentication system with security features like hashing, session management, brute-force protection, and a simulated 2FA flow.
The UI is designed with a modern **glassmorphism theme using Tailwind CSS**, making it clean and responsive.

## Features

- **User Registration & Login**  
  Secure credential handling using bcrypt password hashing.

- **SQL Injection Protection**  
  Built using SQLAlchemy ORM with parameterized queries.

- **Two-Factor Authentication (2FA)**  
  Demo OTP-based 2FA (OTP displayed in terminal for testing purposes).

- **Session Management**  
  Secure authentication sessions using Flask-Login.

- **Brute Force Protection**  
  Account lockout after multiple failed login attempts.

- **Admin Dashboard**  
  Security analytics and activity logs visualized using Chart.js.

- **Modern UI**  
  Responsive glassmorphism-based interface using Tailwind CSS.

## Tech Stack

- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-Bcrypt, Flask-WTF  
- **Database:** SQLite  
- **Frontend:** HTML5, Jinja2, Tailwind CSS (CDN), Vanilla CSS, Chart.js
