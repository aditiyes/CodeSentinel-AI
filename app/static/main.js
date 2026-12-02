const fileInput = document.getElementById("file-input");
const dropZone = document.getElementById("drop-zone");
const fileLabel = document.getElementById("file-label");
const uploadForm = document.getElementById("upload-form");
const submitButton = document.getElementById("submit-button");

if (fileInput && fileLabel) {
  fileInput.addEventListener("change", () => {
    fileLabel.textContent = fileInput.files.length ? fileInput.files[0].name : "Drop a file here or browse";
  });
}

if (dropZone && fileInput) {
  ["dragenter", "dragover"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropZone.classList.add("dragging");
    });
  });
  ["dragleave", "drop"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropZone.classList.remove("dragging");
    });
  });
  dropZone.addEventListener("drop", (event) => {
    if (event.dataTransfer.files.length) {
      fileInput.files = event.dataTransfer.files;
      fileInput.dispatchEvent(new Event("change"));
    }
  });
}

if (uploadForm && submitButton) {
  uploadForm.addEventListener("submit", () => {
    submitButton.disabled = true;
    submitButton.innerHTML = '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Analyzing…';
  });
}
