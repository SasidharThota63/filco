"""
utils.py

General-purpose helper functions used by the converter app:
file naming, extension detection, validation, and temp-file cleanup.

Keeping these separate from converters.py (the actual format-conversion
logic) and views.py (the thin request/response layer) keeps each file
focused on a single responsibility.
"""
import os
import re
import uuid

from django.conf import settings

# Human-friendly file size formatting -----------------------------------


def human_file_size(num_bytes):
    """Convert a byte count into a human-readable string, e.g. '4.2 MB'."""
    step = 1024.0
    for unit in ('B', 'KB', 'MB', 'GB'):
        if num_bytes < step:
            return f"{num_bytes:.1f} {unit}" if unit != 'B' else f"{int(num_bytes)} {unit}"
        num_bytes /= step
    return f"{num_bytes:.1f} TB"


# Extension helpers --------------------------------------------------------


def get_extension(filename):
    """Return the lowercase extension of a filename, without the dot."""
    if not filename or '.' not in filename:
        return ''
    return filename.rsplit('.', 1)[-1].lower().strip()


def safe_filename(filename):
    """
    Strip any path component and dangerous characters from a filename.
    Prevents directory traversal (e.g. '../../etc/passwd').
    """
    # Drop any directory parts a malicious client might have sent.
    filename = os.path.basename(filename)
    # Keep only safe characters.
    filename = re.sub(r'[^A-Za-z0-9._-]', '_', filename)
    return filename or 'file'


def generate_temp_name(extension):
    """Generate a random, collision-free filename for temp storage."""
    extension = extension.lstrip('.').lower()
    return f"{uuid.uuid4().hex}.{extension}"


# Validation -----------------------------------------------------------


def is_blocked_extension(extension):
    """True if the extension is in the hard security blocklist."""
    return extension.lower() in settings.FILCO_BLOCKED_EXTENSIONS


def is_supported_extension(extension, supported_map):
    """True if FilCo knows how to convert *from* this extension at all."""
    return extension.lower() in supported_map


def validate_upload(uploaded_file, supported_map):
    """
    Validate an incoming UploadedFile.

    Returns (extension, error_message). error_message is None if the
    file is valid; otherwise extension may be '' and error_message
    explains what went wrong, suitable for showing directly to the user.
    """
    if uploaded_file is None or uploaded_file.size == 0:
        return '', "The uploaded file is empty. Please choose a valid file."

    if uploaded_file.size > settings.FILCO_MAX_UPLOAD_SIZE:
        max_mb = settings.FILCO_MAX_UPLOAD_SIZE // (1024 * 1024)
        return '', f"File is too large. Maximum allowed size is {max_mb} MB."

    extension = get_extension(uploaded_file.name)
    if not extension:
        return '', "Could not detect a file extension. Please rename your file and try again."

    if is_blocked_extension(extension):
        return '', "This file type is not allowed for security reasons."

    if not is_supported_extension(extension, supported_map):
        return '', f"'.{extension}' files are not supported by FilCo yet."

    return extension, None


# Cleanup -----------------------------------------------------------


def safe_delete(*paths):
    """Delete one or more files if they exist, ignoring missing files."""
    for path in paths:
        if not path:
            continue
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            # Best-effort cleanup — never let a delete failure break the response.
            pass


def ensure_media_dirs():
    """Make sure the upload/converted temp directories exist."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.CONVERTED_DIR, exist_ok=True)
