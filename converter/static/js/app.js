/* =========================================================
   FilCo — frontend logic
   Handles: drag & drop, upload, dynamic format dropdown,
   conversion request, automatic download, and UI state.
   ========================================================= */

(function () {
  'use strict';

  const dropzone = document.getElementById('dropzone');
  const dropzoneIcon = document.getElementById('dropzoneIcon');
  const fileInput = document.getElementById('fileInput');

  const uploadPanel = document.getElementById('uploadPanel');
  const infoPanel = document.getElementById('infoPanel');
  const convertingPanel = document.getElementById('convertingPanel');
  const donePanel = document.getElementById('donePanel');

  const fileIcon = document.getElementById('fileIcon');
  const fileNameEl = document.getElementById('fileName');
  const fileExtEl = document.getElementById('fileExt');
  const fileSizeEl = document.getElementById('fileSize');
  const removeFileBtn = document.getElementById('removeFile');

  const formatSelect = document.getElementById('formatSelect');
  const convertBtn = document.getElementById('convertBtn');
  const errorMessage = document.getElementById('errorMessage');

  const progressBar = document.getElementById('progressBar');
  const convertingSub = document.getElementById('convertingSub');
  const doneSub = document.getElementById('doneSub');
  const convertAnotherBtn = document.getElementById('convertAnotherBtn');

  // Icon shown in the file info card, based on category.
  const ICONS = {
    jpg: 'fa-file-image', jpeg: 'fa-file-image', png: 'fa-file-image',
    webp: 'fa-file-image', bmp: 'fa-file-image', gif: 'fa-file-image',
    tiff: 'fa-file-image', ico: 'fa-file-image',
    pdf: 'fa-file-pdf', docx: 'fa-file-word', txt: 'fa-file-lines',
    xlsx: 'fa-file-excel', csv: 'fa-file-csv',
    mp3: 'fa-file-audio', wav: 'fa-file-audio',
    mp4: 'fa-file-video',
  };

  let currentUpload = null; // { token, original_name, extension, size }

  // ---------- Panel switching ----------

  function showPanel(panel) {
    [uploadPanel, infoPanel, convertingPanel, donePanel].forEach((p) => p.classList.add('hidden'));
    panel.classList.remove('hidden');
  }

  function resetToUpload() {
    currentUpload = null;
    fileInput.value = '';
    hideError();
    showPanel(uploadPanel);
  }

  function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.remove('hidden');
  }

  function hideError() {
    errorMessage.classList.add('hidden');
    errorMessage.textContent = '';
  }

  // ---------- Drag & drop ----------

  ['dragenter', 'dragover'].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.add('drag-over');
    });
  });

  ['dragleave', 'drop'].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove('drag-over');
    });
  });

  dropzone.addEventListener('drop', (e) => {
    const files = e.dataTransfer.files;
    if (files && files.length) {
      handleFile(files[0]);
    }
  });

  dropzone.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      fileInput.click();
    }
  });

  fileInput.addEventListener('change', () => {
    if (fileInput.files && fileInput.files.length) {
      handleFile(fileInput.files[0]);
    }
  });

  // ---------- Upload ----------

  function handleFile(file) {
    hideError();
    const formData = new FormData();
    formData.append('file', file);

    // Briefly show the dropzone's "checking" state via the icon animation
    // restarting, then call the backend to validate + store the file.
    fetch('/upload/', { method: 'POST', body: formData })
      .then((res) => res.json().then((data) => ({ ok: res.ok, data })))
      .then(({ ok, data }) => {
        if (!ok || !data.success) {
          showError(data.error || 'Could not upload this file. Please try a different one.');
          return;
        }
        currentUpload = data;
        populateInfoPanel(data);
        showPanel(infoPanel);
      })
      .catch(() => {
        showError('Network error while uploading. Please check your connection and try again.');
      });
  }

  function populateInfoPanel(data) {
    fileNameEl.textContent = data.original_name;
    fileExtEl.textContent = data.extension;
    fileSizeEl.textContent = data.size_display;

    const iconClass = ICONS[data.extension] || 'fa-file';
    fileIcon.innerHTML = `<i class="fa-solid ${iconClass}"></i>`;

    formatSelect.innerHTML = '';
    if (!data.formats || !data.formats.length) {
      showError(`No supported output formats are available for '.${data.extension}' files.`);
      convertBtn.disabled = true;
      return;
    }
    convertBtn.disabled = false;
    data.formats.forEach((fmt) => {
      const opt = document.createElement('option');
      opt.value = fmt;
      opt.textContent = `.${fmt.toUpperCase()}`;
      formatSelect.appendChild(opt);
    });
  }

  removeFileBtn.addEventListener('click', resetToUpload);
  convertAnotherBtn.addEventListener('click', resetToUpload);

  // ---------- Convert ----------

  convertBtn.addEventListener('click', () => {
    if (!currentUpload) return;
    hideError();

    const outputFormat = formatSelect.value;
    showPanel(convertingPanel);
    animateProgress();

    fetch('/convert/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        token: currentUpload.token,
        original_name: currentUpload.original_name,
        output_format: outputFormat,
      }),
    })
      .then(async (res) => {
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error(data.error || 'Conversion failed. Please try again.');
        }
        const disposition = res.headers.get('Content-Disposition') || '';
        const match = disposition.match(/filename="?([^";]+)"?/);
        const filename = match ? match[1] : `converted.${outputFormat}`;
        const blob = await res.blob();
        return { blob, filename };
      })
      .then(({ blob, filename }) => {
        completeProgress();
        triggerDownload(blob, filename);
        doneSub.textContent = `"${filename}" has started downloading.`;
        setTimeout(() => showPanel(donePanel), 350);
      })
      .catch((err) => {
        showPanel(infoPanel);
        showError(err.message || 'Conversion failed. Please try again.');
      });
  });

  function triggerDownload(blob, filename) {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  }

  // Purely cosmetic progress bar — the real work happens server-side in
  // a single request, so this just communicates "something is happening".
  let progressTimer = null;

  function animateProgress() {
    const steps = [
      [18, 'Reading file'],
      [42, 'Running conversion'],
      [70, 'Encoding output'],
      [90, 'Almost done'],
    ];
    let i = 0;
    progressBar.style.width = '4%';
    clearInterval(progressTimer);
    progressTimer = setInterval(() => {
      if (i >= steps.length) {
        clearInterval(progressTimer);
        return;
      }
      const [pct, label] = steps[i];
      progressBar.style.width = pct + '%';
      convertingSub.textContent = label;
      i += 1;
    }, 450);
  }

  function completeProgress() {
    clearInterval(progressTimer);
    progressBar.style.width = '100%';
    convertingSub.textContent = 'Done';
  }
})();
