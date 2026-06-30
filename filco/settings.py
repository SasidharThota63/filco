"""
Django settings for the FilCo project.

FilCo is a database-free, authentication-free file conversion utility.
Uploaded files are processed in a temporary media folder and deleted
immediately after the converted file is served to the browser.
"""

from pathlib import Path
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
# Locally this falls back to a dev key; in production set the SECRET_KEY
# environment variable on your host (Render, Railway, etc.).
SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-filco-local-dev-key-change-me-before-deploying',
)

# SECURITY WARNING: don't run with debug turned on in production!
# Set DEBUG=False as an environment variable when deploying.
DEBUG = os.environ.get('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '*').split(',')

# Application definition

INSTALLED_APPS = [
    'django.contrib.staticfiles',
    'converter',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'filco.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
            ],
        },
    },
]

WSGI_APPLICATION = 'filco.wsgi.application'

# No database is used by FilCo — there are no models, no accounts,
# and nothing is persisted beyond the lifetime of a single conversion.
DATABASES = {}

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # populated by `collectstatic` in production

STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Media files — temporary storage for uploads and converted output.
# Everything written here is deleted right after each request completes.
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'
UPLOAD_DIR = MEDIA_ROOT / 'uploads'
CONVERTED_DIR = MEDIA_ROOT / 'converted'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- FilCo-specific settings -------------------------------------------

# Maximum upload size accepted, in bytes (100 MB).
FILCO_MAX_UPLOAD_SIZE = 100 * 1024 * 1024

# File extensions FilCo will never accept, regardless of conversion map,
# to prevent executable / script uploads.
FILCO_BLOCKED_EXTENSIONS = {
    'exe', 'sh', 'bat', 'cmd', 'msi', 'com', 'scr', 'js', 'jar',
    'py', 'php', 'pl', 'rb', 'app', 'apk', 'bin', 'dll', 'so',
}

DATA_UPLOAD_MAX_MEMORY_SIZE = FILCO_MAX_UPLOAD_SIZE
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
