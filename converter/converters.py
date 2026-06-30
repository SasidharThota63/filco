"""
converters.py

All actual file-conversion logic lives here, kept separate from views.py
so the request/response layer stays thin. Each conversion function takes
an input file path and an output file path, performs the conversion with
the appropriate library, and raises ConversionError on failure.

SUPPORTED maps a source extension to the list of formats FilCo can
convert it into. This single dictionary drives both the backend's
validation and the frontend's dynamic format dropdown (via the
/api/formats/ endpoint in views.py).
"""
import os

# --- Supported conversion map ----------------------------------------
# Keys and values are lowercase, no leading dot.

SUPPORTED = {
    'jpg':  ['png', 'webp', 'bmp', 'gif', 'tiff', 'ico', 'pdf'],
    'jpeg': ['png', 'webp', 'bmp', 'gif', 'tiff', 'ico', 'pdf'],
    'png':  ['jpg', 'webp', 'bmp', 'gif', 'tiff', 'ico', 'pdf'],
    'webp': ['jpg', 'png', 'bmp', 'gif', 'pdf'],
    'bmp':  ['jpg', 'png', 'pdf'],
    'gif':  ['jpg', 'png', 'pdf'],
    'tiff': ['jpg', 'png', 'pdf'],
    'ico':  ['png', 'jpg'],
    'pdf':  ['png', 'jpg','docx'],
    'docx': ['pdf'],
    'xlsx': ['csv'],
    'csv':  ['xlsx'],
    'txt':  ['pdf', 'docx'],
    'mp3':  ['wav', 'ogg'],
    'wav':  ['mp3', 'ogg'],
    'mp4':  ['avi', 'mov', 'gif'],
}

# Friendly category labels, used only for display in the UI.
CATEGORY_LABELS = {
    'jpg': 'Image', 'jpeg': 'Image', 'png': 'Image', 'webp': 'Image',
    'bmp': 'Image', 'gif': 'Image', 'tiff': 'Image', 'ico': 'Image',
    'pdf': 'Document', 'docx': 'Document', 'txt': 'Document',
    'xlsx': 'Spreadsheet', 'csv': 'Spreadsheet',
    'mp3': 'Audio', 'wav': 'Audio',
    'mp4': 'Video',
}

IMAGE_EXTS = {'jpg', 'jpeg', 'png', 'webp', 'bmp', 'gif', 'tiff', 'ico'}


class ConversionError(Exception):
    """Raised whenever a conversion cannot be completed."""
    pass


def get_supported_formats(extension):
    """Return the list of output formats available for a given input extension."""
    return SUPPORTED.get(extension.lower(), [])


def convert(input_path, input_ext, output_path, output_ext):
    """
    Dispatch to the correct conversion function based on the source and
    target extensions. Raises ConversionError on any failure, including
    missing optional dependencies, so views.py can show a friendly message.
    """
    input_ext = input_ext.lower()
    output_ext = output_ext.lower()

    if output_ext not in get_supported_formats(input_ext):
        raise ConversionError(f"Cannot convert .{input_ext} to .{output_ext}.")

    try:
        if input_ext in IMAGE_EXTS and output_ext == 'pdf':
            _image_to_pdf(input_path, output_path)
        elif input_ext in IMAGE_EXTS and output_ext in IMAGE_EXTS:
            _image_to_image(input_path, output_path, output_ext)
        elif input_ext == 'pdf' and output_ext in ('png', 'jpg'):
            _pdf_to_image(input_path, output_path, output_ext)
        elif input_ext == 'pdf' and output_ext == 'docx':
            _pdf_to_docx(input_path, output_path)
        elif input_ext == 'docx' and output_ext == 'pdf':
            _docx_to_pdf(input_path, output_path)
        elif input_ext == 'xlsx' and output_ext == 'csv':
            _xlsx_to_csv(input_path, output_path)
        elif input_ext == 'csv' and output_ext == 'xlsx':
            _csv_to_xlsx(input_path, output_path)
        elif input_ext == 'txt' and output_ext == 'pdf':
            _txt_to_pdf(input_path, output_path)
        elif input_ext == 'txt' and output_ext == 'docx':
            _txt_to_docx(input_path, output_path)
        elif input_ext in ('mp3', 'wav') and output_ext in ('mp3', 'wav', 'ogg'):
            _audio_convert(input_path, output_path, output_ext)
        elif input_ext == 'mp4' and output_ext in ('avi', 'mov', 'gif'):
            _video_convert(input_path, output_path, output_ext)
        else:
            raise ConversionError(f"No conversion path implemented for .{input_ext} -> .{output_ext}.")
    except ConversionError:
        raise
    except ImportError as exc:
        raise ConversionError(
            f"A required library for this conversion is not installed: {exc}"
        ) from exc
    except Exception as exc:
        raise ConversionError(f"Conversion failed: {exc}") from exc

    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise ConversionError("Conversion did not produce a valid output file.")


# --- Images (Pillow) ----------------------------------------------------

def _image_to_image(input_path, output_path, output_ext):
    from PIL import Image

    save_format = {'jpg': 'JPEG'}.get(output_ext, output_ext.upper())
    with Image.open(input_path) as img:
        if save_format == 'JPEG' and img.mode in ('RGBA', 'P', 'LA'):
            # JPEG has no alpha channel — flatten onto a white background.
            img = img.convert('RGB')
        elif save_format == 'ICO':
            img = img.convert('RGBA')
        if save_format == 'ICO':
            img.save(output_path, format='ICO', sizes=[(256, 256)])
        else:
            img.save(output_path, format=save_format)


def _image_to_pdf(input_path, output_path):
    import img2pdf
    from PIL import Image

    # img2pdf requires RGB/L data for some formats (e.g. images with alpha
    # or palette mode), so normalize first via Pillow when needed.
    try:
        with open(output_path, 'wb') as f:
            f.write(img2pdf.convert(input_path))
    except Exception:
        with Image.open(input_path) as img:
            if img.mode in ('RGBA', 'P', 'LA'):
                img = img.convert('RGB')
            tmp_path = output_path + '.tmp.jpg'
            img.save(tmp_path, format='JPEG')
        try:
            with open(output_path, 'wb') as f:
                f.write(img2pdf.convert(tmp_path))
        finally:
            if os.path.isfile(tmp_path):
                os.remove(tmp_path)


# --- PDF -> Image (pdf2image) -------------------------------------------

def _pdf_to_image(input_path, output_path, output_ext):
    from pdf2image import convert_from_path

    pages = convert_from_path(input_path, dpi=200)
    if not pages:
        raise ConversionError("The PDF has no pages to convert.")
    save_format = 'JPEG' if output_ext == 'jpg' else 'PNG'
    first_page = pages[0]
    if save_format == 'JPEG' and first_page.mode in ('RGBA', 'P', 'LA'):
        first_page = first_page.convert('RGB')
    first_page.save(output_path, format=save_format)

def _pdf_to_docx(input_path, output_path):
    from pdf2docx import Converter

    cv = Converter(input_path)
    try:
        cv.convert(output_path)
    finally:
        cv.close()
# --- Word (docx2pdf) -----------------------------------------------------

def _docx_to_pdf(input_path, output_path):
    """
    Convert DOCX -> PDF.

    On Linux (e.g. Docker/Render deployments), the `docx2pdf` package
    cannot be used: it only knows how to drive Microsoft Word (Windows)
    or macOS's Word automation, and raises NotImplementedError on any
    other platform — even if LibreOffice is installed. So on Linux we
    shell out to LibreOffice's headless conversion mode directly, which
    is what the Dockerfile's `libreoffice` package actually provides.

    On Windows/macOS, `docx2pdf` (which drives the locally installed
    Word) is used instead, matching local development behavior.
    """
    import platform
    import shutil
    import subprocess

    system = platform.system()

    if system in ('Windows', 'Darwin'):
        from docx2pdf import convert as docx2pdf_convert
        docx2pdf_convert(input_path, output_path)
        return

    # Linux: use LibreOffice headless.
    soffice = shutil.which('soffice') or shutil.which('libreoffice')
    if not soffice:
        raise ConversionError(
            "DOCX to PDF conversion requires LibreOffice to be installed on the server."
        )

    output_dir = os.path.dirname(output_path)
    try:
        result = subprocess.run(
            [soffice, '--headless', '--norestore', '--convert-to', 'pdf',
             '--outdir', output_dir, input_path],
            capture_output=True, text=True, timeout=120,
        )
    except subprocess.TimeoutExpired as exc:
        raise ConversionError("DOCX to PDF conversion timed out.") from exc

    if result.returncode != 0:
        raise ConversionError(
            f"LibreOffice failed to convert the document: {result.stderr.strip() or result.stdout.strip()}"
        )

    # LibreOffice names its output after the input file's basename, not
    # our randomly-generated output_path, so locate and rename it.
    expected_name = os.path.splitext(os.path.basename(input_path))[0] + '.pdf'
    expected_path = os.path.join(output_dir, expected_name)

    if os.path.isfile(expected_path) and expected_path != output_path:
        os.replace(expected_path, output_path)

# --- Excel / CSV (pandas) -------------------------------------------------

def _xlsx_to_csv(input_path, output_path):
    import pandas as pd

    df = pd.read_excel(input_path)
    df.to_csv(output_path, index=False)


def _csv_to_xlsx(input_path, output_path):
    import pandas as pd

    df = pd.read_csv(input_path)
    df.to_excel(output_path, index=False)


# --- Text (reportlab / python-docx) ---------------------------------------

def _txt_to_pdf(input_path, output_path):
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import inch

    with open(input_path, 'r', encoding='utf-8', errors='replace') as f:
        text = f.read()

    c = canvas.Canvas(output_path, pagesize=LETTER)
    width, height = LETTER
    margin = 0.75 * inch
    line_height = 14
    x, y = margin, height - margin

    c.setFont('Helvetica', 11)
    for raw_line in text.splitlines() or ['']:
        # Wrap long lines manually since reportlab doesn't auto-wrap.
        line = raw_line
        max_chars = 95
        chunks = [line[i:i + max_chars] for i in range(0, len(line), max_chars)] or ['']
        for chunk in chunks:
            if y < margin:
                c.showPage()
                c.setFont('Helvetica', 11)
                y = height - margin
            c.drawString(x, y, chunk)
            y -= line_height
    c.save()


def _txt_to_docx(input_path, output_path):
    from docx import Document

    with open(input_path, 'r', encoding='utf-8', errors='replace') as f:
        text = f.read()

    doc = Document()
    for line in text.splitlines() or ['']:
        doc.add_paragraph(line)
    doc.save(output_path)


# --- Audio (pydub) ---------------------------------------------------------

def _audio_convert(input_path, output_path, output_ext):
    from pydub import AudioSegment

    input_ext = input_path.rsplit('.', 1)[-1].lower()
    audio = AudioSegment.from_file(input_path, format=input_ext)
    audio.export(output_path, format=output_ext)


# --- Video (moviepy) --------------------------------------------------------

def _video_convert(input_path, output_path, output_ext):
    from moviepy.editor import VideoFileClip

    clip = VideoFileClip(input_path)
    try:
        if output_ext == 'gif':
            clip.write_gif(output_path)
        elif output_ext == 'avi':
            clip.write_videofile(output_path, codec='png')
        elif output_ext == 'mov':
            clip.write_videofile(output_path, codec='libx264')
    finally:
        clip.close()
