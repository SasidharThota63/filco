# FilCo — Docker image for deployment (e.g. Render, Railway, any Docker host)
#
# Includes the system-level tools FilCo's optional conversions need:
#   - ffmpeg          -> audio (pydub) and video (moviepy) conversions
#   - poppler-utils    -> PDF -> image (pdf2image)
#   - libreoffice      -> DOCX -> PDF (docx2pdf)
#
# NOTE: libreoffice is large and slows down the build considerably.
# If you don't need DOCX -> PDF conversion, remove it from the apt-get
# line below for a much smaller, faster-building image.

FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    poppler-utils \
    libreoffice \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-collect static files into STATIC_ROOT so whitenoise can serve them.
RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD gunicorn filco.wsgi:application --bind 0.0.0.0:$PORT
