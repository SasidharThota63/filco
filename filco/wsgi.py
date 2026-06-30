"""
WSGI config for the FilCo project.
"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'filco.settings')

application = get_wsgi_application()
