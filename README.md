# AI Medical Assistant & Healthcare Management System

An AI-powered clinic portal built using Django, Django REST Framework (DRF), MySQL, Scikit-Learn, Bootstrap 5, and JavaScript.

**Live Demo:** [https://ai-medical-assistant-pi.vercel.app](https://ai-medical-assistant-pi.vercel.app)


## Features

1. **AI Disease Prediction Pipeline**: Fits Logistic Regression, Random Forest, and Decision Tree on symptom indicators (Fever, Cough, Headache, etc.). Serializes joblib models and computes confidence scores for top 3 matching diagnoses.
2. **AI Medical Chatbot**: Converses with patients regarding symptoms and drugs. Integrates Google Gemini/OpenAI APIs, falling back to local rule-based advisory offline.
3. **Telemedicine Consultations**: Generates Jitsi Meet WebRTC video conferencing rooms dynamically for approved bookings.
4. **Interactive Clinic Finder**: Pinpoints emergency units and hospitals using Leaflet.js maps.
5. **PDF Prescription Compiler**: Compiles patient medication details into downloadable ReportLab PDFs.
6. **PDF Health Report Parser**: Scans and parses text inside uploaded medical reports using `pypdf` and lists AI summaries.
7. **Interactive Dashboards**: Renders custom telemetry gauges, registration summaries, and clinic trends using Chart.js.

---

## Directory Architecture

```
AI Medical Assistant/
├── manage.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── nginx/
│   └── nginx.conf
├── healthcare_system/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── forms.py
│   └── tests.py
├── medical/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── forms.py
│   └── tests.py
├── ml_model/
│   ├── train_model.py
│   ├── load_model.py
│   └── symptoms_dataset.csv
│   └── trained_models/
│       └── random_forest.joblib
├── templates/
│   ├── base.html
│   ├── index.html
│   └── accounts/
│   └── patient/
│   └── doctor/
│   └── admin/
└── static/
    ├── css/
    └── js/
```

---

## Step-by-Step Local Setup

### 1. Prerequisites
- Python 3.10+
- MySQL Server (optional, falls back to SQLite out-of-the-box if MySQL is unconfigured)
- Virtual Environment tool

### 2. Environment Setup
Clone or enter the directory, then spin up a virtual environment:
```bash
# Create Virtual Environment
python -m venv venv

# Activate on Windows:
venv\Scripts\activate
# Activate on macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Generate ML Prediction Model
The ML inference engine loads a serialized joblib model. You can train the classifiers on the synthetic symptoms dataset by running:
```bash
python ml_model/train_model.py
```
This evaluates the Logistic Regression, Decision Tree, and Random Forest models and saves the best model (`random_forest.joblib`) into `ml_model/trained_models/`.

### 4. Create local variables `.env`
Create a `.env` file in the root directory:
```env
DJANGO_SECRET_KEY=dev-secret-key-medical-portal-2026
DJANGO_DEBUG=True

# Optional MySQL configurations (falls back to SQLite if empty)
DB_ENGINE=mysql
DB_NAME=healthcare_db
DB_USER=root
DB_PASSWORD=your_password
DB_HOST=127.0.0.1
DB_PORT=3306

# Optional Generative AI bindings (falls back to offline chatbot if empty)
GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_api_key
```

### 5. Compile migrations & Seed database
Ensure you have created the schema inside MySQL if running MySQL, then execute:
```bash
# Compile migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Launch server
python manage.py runserver
```
Navigate to `http://127.0.0.1:8000/` to open the portal.

---

## Docker Execution (Production-Ready Stack)

You can launch the entire stack containing Django (Gunicorn), Nginx, and MySQL using Docker Compose:
```bash
# Build and run containers
docker-compose up --build

# Once initialized, run migrations inside web container
docker-compose exec web python manage.py migrate
```
Nginx listens on port **80** and routes upstream calls to Django.

---

## AWS Deployment Guide

To deploy this containerized application on AWS using **Elastic Container Service (ECS)** and **RDS MySQL**:

1. **Setup MySQL DB on RDS**:
   - Provision an Amazon RDS Instance running MySQL 8.0.
   - Designate DB Security group to authorize connections from EC2/ECS instances.
2. **Build and Push Container to ECR**:
   - Create an Amazon ECR repository for the django app.
   - Authenticate your Docker client and push the image:
     ```bash
     aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <aws_account_id>.dkr.ecr.us-east-1.amazonaws.com
     docker build -t healthcare-portal .
     docker tag healthcare-portal:latest <aws_account_id>.dkr.ecr.us-east-1.amazonaws.com/healthcare-portal:latest
     docker push <aws_account_id>.dkr.ecr.us-east-1.amazonaws.com/healthcare-portal:latest
     ```
3. **Configure AWS ECS with Fargate**:
   - Define a Task Definition binding environment configurations (`DB_HOST` referencing RDS endpoint, keys).
   - Configure AWS Secrets Manager to store production credentials securely.
   - Launch an ECS Service with an **Application Load Balancer (ALB)** distributing HTTP traffic to Task instances.
4. **Collect Static Assets**:
   - Standard static assets can be offloaded to an AWS S3 Bucket, setting up `django-storages` in `settings.py` for CDN performance.

---

## Render Deployment Guide

To deploy this application on **Render** (Free / Hobby tier):

1. **Provision MySQL Database**:
   - Spin up a Render PostgreSQL or MySQL service database.
   - Copy the External connection URL string.
2. **Deploy Web Service**:
   - Link your GitHub repository to Render.
   - Create a **Web Service** using Python Environment.
   - Build Command:
     ```bash
     pip install -r requirements.txt && python ml_model/train_model.py && python manage.py migrate && python manage.py collectstatic --noinput
     ```
   - Start Command:
     ```bash
     gunicorn healthcare_system.wsgi:application --bind 0.0.0.0:10000
     ```
3. **Set Environment Variables**:
   - In Render Dashboard under settings, set env vars:
     - `DJANGO_SECRET_KEY` = your secret
     - `DJANGO_DEBUG` = `False`
     - Bind connection variables matching your Database credentials.
     - Add `GEMINI_API_KEY` for AI chatbot actions.

---

## Automated Verification Tests

Verify core functionalities (registrations, logins, JWT keys, ML predictor, chatbot APIs) by executing:
```bash
python manage.py test
```
