"""HireLens local screening app: Flask API plus frontend static hosting."""
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import RequestEntityTooLarge

from analyzer import analyze_candidates, extract_text

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 30 * 10 * 1024 * 1024
MAX_FILES = 30
MAX_FILE_BYTES = 10 * 1024 * 1024
ALLOWED = {"pdf", "docx", "txt", "md"}


@app.get("/")
def home():
    return send_from_directory(FRONTEND, "index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "app": "HireLens"})


@app.post("/api/screen")
def screen():
    job_description = request.form.get("job_description", "").strip()
    uploads = request.files.getlist("resumes")
    if not job_description:
        return jsonify({"error": "Add a job description first."}), 400
    if not uploads or not any(f.filename for f in uploads):
        return jsonify({"error": "Upload at least one resume."}), 400
    if len(uploads) > MAX_FILES:
        return jsonify({"error": f"Upload no more than {MAX_FILES} resumes at once."}), 400

    candidates = []
    for upload in uploads:
        if not upload.filename:
            continue
        suffix = Path(upload.filename).suffix.lower().lstrip(".")
        if suffix not in ALLOWED:
            return jsonify({"error": f"{upload.filename}: use PDF, DOCX, TXT, or MD."}), 400
        data = upload.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            return jsonify({"error": f"{upload.filename}: file exceeds the 10 MB limit."}), 400
        try:
            text = extract_text(upload.filename, data)
        except ValueError as exc:
            return jsonify({"error": f"{upload.filename}: {exc}"}), 400
        if not text.strip():
            return jsonify({"error": f"{upload.filename}: no readable text was found. Scanned PDFs need OCR."}), 400
        candidates.append({"filename": upload.filename, "text": text})

    return jsonify(analyze_candidates(job_description, candidates))


@app.errorhandler(RequestEntityTooLarge)
def too_large(_error):
    return jsonify({"error": "The upload is too large. Each file must be under 10 MB."}), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
