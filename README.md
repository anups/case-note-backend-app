# Case Note Management API

## Overview
A secure Django REST API for caseworkers to manage client case notes with full data privacy.

## Features
- JWT Authentication
- Client search by name or ID
- Create and view case notes
- Data isolation: users see only their clients
- Full logging and error handling
- Docker-ready
- Unit tests

## Setup

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py runserver