"""
views.py

Kept intentionally thin: views only handle HTTP request/response plumbing.
Validation lives in utils.py, conversion logic lives in converters.py.
"""
import json
import os

from django.conf import settings
from django.http import FileResponse, JsonResponse, Http404
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import converters
from . import utils


def index(request):
    """Render the FilCo homepage."""
    return render(request, 'index.html', {
        'max_upload_mb': settings.FILCO_MAX_UPLOAD_SIZE // (1024 * 1024),
    })


@require_POST
@csrf_exempt
def upload(request):
    """
    Accept a single uploaded file, validate it, store it temporarily,
    and return its detected extension, size, and the list of formats
    it can be converted into. Does NOT convert anything yet.
    """
    utils.ensure_media_dirs()

    uploaded_file = request.FILES.get('file')
    extension, error = utils.validate_upload(uploaded_file, converters.SUPPORTED)
    if error:
        return JsonResponse({'success': False, 'error': error}, status=400)

    original_name = utils.safe_filename(uploaded_file.name)
    temp_name = utils.generate_temp_name(extension)
    temp_path = os.path.join(settings.UPLOAD_DIR, temp_name)

    try:
        with open(temp_path, 'wb+') as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)
    except OSError:
        return JsonResponse({
            'success': False,
            'error': "Could not save the uploaded file. Please try again.",
        }, status=500)

    return JsonResponse({
        'success': True,
        'token': temp_name,            # opaque handle used by /convert/
        'original_name': original_name,
        'extension': extension,
        'size': uploaded_file.size,
        'size_display': utils.human_file_size(uploaded_file.size),
        'formats': converters.get_supported_formats(extension),
    })


@require_POST
@csrf_exempt
def convert_file(request):
    """
    Run the actual conversion for a previously-uploaded file (identified
    by the opaque `token` returned from /upload/) and stream the result
    back as a downloadable file. Both the uploaded and converted temp
    files are deleted immediately afterward.
    """
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'success': False, 'error': "Malformed request."}, status=400)

    token = payload.get('token', '')
    original_name = payload.get('original_name', 'file')
    output_ext = (payload.get('output_format') or '').lower().strip()

    # Reject anything that isn't a bare filename we generated ourselves —
    # this is the key directory-traversal guard for the convert step.
    if not token or token != os.path.basename(token):
        return JsonResponse({'success': False, 'error': "Invalid or expired file reference."}, status=400)

    upload_path = os.path.join(settings.UPLOAD_DIR, token)
    if not os.path.isfile(upload_path):
        return JsonResponse({'success': False, 'error': "Your uploaded file has expired. Please upload again."}, status=404)

    input_ext = utils.get_extension(token)

    if not output_ext or not output_ext.isalnum():
        utils.safe_delete(upload_path)
        return JsonResponse({'success': False, 'error': "Please choose a valid output format."}, status=400)

    if output_ext not in converters.get_supported_formats(input_ext):
        utils.safe_delete(upload_path)
        return JsonResponse({
            'success': False,
            'error': f"'.{input_ext}' files cannot be converted to '.{output_ext}'.",
        }, status=400)

    converted_name = utils.generate_temp_name(output_ext)
    converted_path = os.path.join(settings.CONVERTED_DIR, converted_name)

    try:
        converters.convert(upload_path, input_ext, converted_path, output_ext)
    except converters.ConversionError as exc:
        utils.safe_delete(upload_path, converted_path)
        return JsonResponse({'success': False, 'error': str(exc)}, status=422)

    base_name = utils.safe_filename(original_name).rsplit('.', 1)[0] or 'converted'
    download_name = f"{base_name}.{output_ext}"

    # Stream the file, then clean up both temp files once it's been read.
    file_handle = open(converted_path, 'rb')
    response = FileResponse(file_handle, as_attachment=True, filename=download_name)

    def _cleanup_after_response():
        utils.safe_delete(upload_path, converted_path)

    response._resource_closers.append(_cleanup_after_response)
    return response
