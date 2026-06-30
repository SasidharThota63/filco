# FilCo — Convert Any File Instantly

FilCo is a lightweight Django web app for converting files between formats —
images, documents, spreadsheets, audio, and video — entirely on demand.
There's no login, no database, and no stored history: upload a file, pick a
format, click **Convert**, and the converted file downloads automatically.
Both the original and converted files are deleted from the server right
after the download starts.

---

## Features

- Drag-and-drop upload with automatic extension detection
- Output format dropdown that only shows conversions that are actually possible for the uploaded file
- One-click convert with automatic browser download — no extra confirmation page
- No authentication, no accounts, no database models, no stored history
- Temporary files are deleted immediately after each conversion
- Friendly error messages for unsupported, empty, corrupted, or oversized files
- Modern dark-themed, responsive UI

---

## Requirements

- Python 3.10+
- pip
- A few system-level tools, depending on which conversions you use:
  - **`poppler-utils`** — required by `pdf2image` (PDF → image)
  - **`ffmpeg`** — required by `moviepy` and `pydub` (audio/video conversions)
  - **LibreOffice** (Linux) or **Microsoft Word** (Windows/macOS) — required by `docx2pdf` (DOCX → PDF)

### Installing system dependencies

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install poppler-utils ffmpeg libreoffice
```

**macOS (Homebrew):**
```bash
brew install poppler ffmpeg
# docx2pdf uses Microsoft Word on macOS if installed
```

**Windows:**
- Install [poppler for Windows](https://github.com/oschwartz10612/poppler-windows) and add it to your `PATH`.
- Install [ffmpeg](https://ffmpeg.org/download.html) and add it to your `PATH`.
- `docx2pdf` will use Microsoft Word if it's installed.

If a system dependency is missing, FilCo will show a friendly error for
that specific conversion rather than crashing — other conversions will
keep working normally.

---

## Installation

1. **Clone or download the project**, then move into the project folder:
   ```bash
   cd FilCo
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv

   # macOS / Linux
   source venv/bin/activate

   # Windows
   venv\Scripts\activate
   ```

3. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the development server:**
   ```bash
   python manage.py runserver
   ```

5. **Open your browser** at [http://127.0.0.1:8000](http://127.0.0.1:8000)

That's it — no database migrations are needed, since FilCo has no models.

---

## Project Structure

```
FilCo/
│
├── filco/                     # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── converter/                 # The single app powering FilCo
│   ├── templates/
│   │   └── index.html         # The entire single-page UI
│   ├── static/
│   │   ├── css/style.css
│   │   ├── js/app.js
│   │   └── images/
│   ├── converters.py          # All conversion logic + the SUPPORTED format map
│   ├── utils.py                # Validation, naming, cleanup helpers
│   ├── views.py                # Thin request/response handlers
│   ├── urls.py
│   └── apps.py
│
├── media/
│   ├── uploads/                # Temporary uploaded files (auto-deleted)
│   └── converted/              # Temporary converted files (auto-deleted)
│
├── requirements.txt
├── manage.py
└── README.md
```

---

## How It Works

```
Home Page
   ↓
Upload File           → POST /upload/   (validates + stores temporarily)
   ↓
Detect extension       → returned by /upload/
   ↓
Show supported formats → dropdown populated from converter.SUPPORTED
   ↓
User selects output format
   ↓
Click Convert          → POST /convert/  (runs the matching conversion function)
   ↓
Generate converted file
   ↓
Return FileResponse    → browser downloads automatically
   ↓
Delete temporary files → both upload and converted file removed
```

---

## Supported Conversions

| From  | To |
|-------|----|
| JPG / JPEG | PNG, WEBP, BMP, GIF, TIFF, ICO, PDF |
| PNG | JPG, WEBP, BMP, GIF, TIFF, ICO, PDF |
| WEBP | JPG, PNG, BMP, GIF, PDF |
| BMP | JPG, PNG, PDF |
| GIF | JPG, PNG, PDF |
| TIFF | JPG, PNG, PDF |
| ICO | PNG, JPG |
| PDF | PNG, JPG |
| DOCX | PDF |
| XLSX | CSV |
| CSV | XLSX |
| TXT | PDF, DOCX |
| MP3 / WAV | WAV / MP3, OGG |
| MP4 | AVI, MOV, GIF |

The full mapping lives in `converter/converters.py` as the `SUPPORTED`
dictionary — add a new key/value pair and a matching function to extend it.

---

## Security Notes

- Uploaded file extensions are validated against an allow-list (`SUPPORTED`) and a hard blocklist of executable/script extensions.
- Filenames are sanitized to prevent directory traversal.
- All file handles used for conversion are generated server-side (random UUID names) — user-supplied filenames are never used as paths.
- Files are written to a temporary `media/` folder and deleted immediately after the response completes, whether the conversion succeeds or fails.
- Maximum upload size is capped (see `FILCO_MAX_UPLOAD_SIZE` in `settings.py`).

---

## Project Screenshots

_Add screenshots here once you've run the app locally:_

- `docs/screenshot-home.png` — Homepage with drag & drop
- `docs/screenshot-formats.png` — Format selection after upload
- `docs/screenshot-converting.png` — Conversion in progress
- `docs/screenshot-done.png` — Download complete state

---

## Future Improvements

These are not implemented, but would be natural next steps:

- Batch conversion (multiple files at once)
- ZIP download for batch results
- Image compression and resizing options
- Merge / split PDF tools
- OCR (scanned PDF → searchable text)
- Watermarking for PDFs and images
- HEIC support
- One-click cloud deployment (Docker, Render, Railway, etc.)

---

## License

This project is provided as-is for personal and educational use.
