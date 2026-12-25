"""Production WSGI entry point for Gunicorn (Linux) and Waitress (Windows 11 Pro)."""
from app import create_app

application = create_app()
