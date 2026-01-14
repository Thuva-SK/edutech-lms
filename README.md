# Edu Tech - Advanced Learning Management System

<div align="center">
  <img src="public/images/createx_logo.png" alt="Edu Tech Logo" width="200"/>
  <br>
  
  [![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
  [![Flask](https://img.shields.io/badge/Framework-Flask-green.svg)](https://flask.palletsprojects.com/)
  [![License](https://img.shields.io/badge/License-Proprietary-red.svg)](LICENSE)
  [![Status](https://img.shields.io/badge/Status-Development-yellow.svg)]()

  <h3>A Next-Gen LMS Tailored for the Sri Lankan Education System (Grades 1-13)</h3>
</div>

---

## 📖 Overview

**Edu Tech** is a comprehensive, state-of-the-art Learning Management System (LMS) designed to power modern education. It bridges the gap between traditional learning and digital innovation, offering a seamless, interactive experience for students while providing powerful management tools for educators and administrators.

Tailored specifically for the **Sri Lankan curriculum**, it supports:
- **General Education**: Grades 1-5
- **Aesthetic Subjects**: Grades 6-9
- **O/L Baskets**: Grades 10-11
- **A/L Streams**: Science, Commerce, Arts, and Technology

---

## 🚀 Key Features

### 🎓 For Students
- **Personalized Dashboard**: Track enrolled subjects, lesson progress, and quiz scores in real-time.
- **Interactive Lessons**: Engage with multimedia-rich content (Video, PDF, Text).
- **Smart Quizzes**: Dynamic assessments with instant grading and performance feedback.
- **AI Tutor 🤖**: 24/7 personalized AI assistance powered by OpenAI for doubt clearing.
- **Progress Tracking**: Visual analytics of learning milestones.

### 👨‍🏫 For Teachers
- **Content Studio**: Upload and manage lessons with PDF, Video, and YouTube integrations.
- **Quiz Builder**: Create multi-question assessments with time limits.
- **Student Analytics**: Monitor individual and class-level performance.
- **AI Assistant**: Generate lesson outlines and educational materials instantly.

### 🛠️ For Administrators
- **User Control**: Manage student/teacher accounts, verification, and active sessions.
- **Curriculum Management**: version-controlled JSON-based curriculum management.
- **System Oversight**: Audit logs, comprehensive backups, and activity monitoring.
- **Security**: Advanced session management and role-based access control.

---

## 💻 Technical Stack

### Backend Architecture
- **Core**: Python 3.9+, Flask 2.3.3
- **Database**: 
  - Development: SQLite
  - Production: PostgreSQL (via SQLAlchemy ORM)
- **Authentication**: JWT (JSON Web Tokens) with session tracking (Flask-Limiter, Flask-Talisman).
- **Security**: Bcrypt hashing, secure headers, rate limiting.

### Frontend
- **Structure**: Semantic HTML5, Jinja2 Templates
- **Styling**: Vanilla CSS (Custom Design System), Tailwind CSS (Utility-first)
- **Interactivity**: Modern JavaScript (ES6+)

### Services & Integrations
- **AI Engine**: OpenAI API (`gpt-3.5-turbo`)
- **Email Service**: EmailJS (Transactional emails)

---

## 📂 Project Structure

```text
Edu Tech/
├── app.py                 # Application entry point
├── auth.py                # Authentication blueprint
├── models.py              # Database models
├── requirements.txt       # Project dependencies
├── .env                   # Environment variables (not committed)
├── admin.py               # Admin operations
├── ai_service.py          # SAI logic
├── migrations/            # Database migrations
├── static/                # Static assets (css, js, images)
│   ├── css/
│   └── public/
├── templates/             # HTML Templates (in 'pages/')
└── uploads/               # User uploaded content
```

---

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.9 or higher
- Git
- OpenAI API Key
- EmailJS Credentials

### Step-by-Step Guide

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/yourusername/edu-tech-lms.git
    cd "Edu Tech - LMS"
    ```

2.  **Create Virtual Environment**
    ```bash
    python -m venv venv
    # Windows
    .\venv\Scripts\activate
    # macOS/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment**
    Create a `.env` file in the root directory:
    ```env
    SECRET_KEY=your_super_secret_key
    JWT_SECRET_KEY=your_jwt_secret_key
    OPENAI_API_KEY=sk-your-openai-key
    EMAILJS_SERVICE_ID=service_xxx
    EMAILJS_TEMPLATE_ID=template_xxx
    EMAILJS_USER_ID=user_xxx
    EMAILJS_PRIVATE_KEY=private_xxx
    # Optional: Redis for Rate Limiting
    # REDIS_URL=redis://localhost:6379/0
    ```

5.  **Initialize Database**
    ```bash
    flask db upgrade
    ```

6.  **Run the Application**
    ```bash
    python app.py
    ```
    Access the app at `http://127.0.0.1:5000`

---

## 🧭 Admin Dashboard Usage

The Admin Control Panel is a powerful tool for managing the platform.

- **Access**: Log in with an admin account.
- **Default Credentials** (Dev Only):
  - Email: `edutechlmsofficial@gmail.com`
  - Password: `edutechlms123`
  - *Change immediately after first login.*

**Key Capabilities**:
- **User Management**: Create/Edit/Suspend users. Revoke sessions.
- **Curriculum**: Upload `JSON` curriculum structures.
- **Backups**: Download SQLite DB dumps and Admin Logs.

---

## 🤝 Contributing

Contributions are welcome!

1.  Fork the repository.
2.  Create a feature branch (`git checkout -b feature/NewFeature`).
3.  Commit your changes (`git commit -m 'Add NewFeature'`).
4.  Push to the branch (`git push origin feature/NewFeature`).
5.  Open a Pull Request.

---

## 📄 License

This project is developed for the **HNDIT 1052 - Individual Project**.  
Copyright © 2025 Thuva. All Rights Reserved.

---

<div align="center">
  <small>Built with ❤️ by Thuva</small>
</div>
