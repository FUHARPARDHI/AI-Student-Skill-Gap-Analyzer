import csv
import io
import logging
import os
import uuid
from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename
import database
import analyzer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "smart-resume-analyzer-key-for-dev")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
SAMPLE_FOLDER = os.path.join(BASE_DIR, "sample_data")
ALLOWED_EXTENSIONS = {"pdf"}
ALLOWED_SAMPLES = {
    "sample_resume_python_dev.pdf",
    "sample_resume_data_analyst.pdf",
    "sample_resume.pdf",
}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize SQLite database on startup
database.init_db()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _cleanup_uploaded_file(stored_filename):
    """Deletes a previously saved PDF from UPLOAD_FOLDER if it exists."""
    if not stored_filename:
        return
    safe_stored = os.path.basename(stored_filename)
    target_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_stored)
    if os.path.isfile(target_path):
        try:
            os.remove(target_path)
        except OSError as exc:
            logger.warning("Could not delete uploaded file %s: %s", safe_stored, exc)


def _process_analysis_request():
    """
    Validates form/file input, extracts PDF text, analyzes skills,
    persists to SQLite, and returns (record, error_message, flash_category, status_code).
    """
    job_description = request.form.get("job_description", "").strip()
    job_title = request.form.get("job_title", "").strip()
    use_sample = request.form.get("use_sample", "").strip()

    if not job_description:
        return None, "Please enter or paste a Job Description.", "warning", 400

    filename = ""
    stored_filename = ""
    resume_text = ""

    if use_sample:
        if use_sample not in ALLOWED_SAMPLES:
            return None, "Selected sample resume is invalid.", "danger", 400
        sample_path = os.path.join(SAMPLE_FOLDER, use_sample)
        if not os.path.exists(sample_path):
            return None, "Selected sample resume was not found.", "danger", 404
        filename = use_sample
        with open(sample_path, "rb") as f:
            resume_text = analyzer.extract_text_from_pdf(f)
    else:
        if "resume_file" not in request.files:
            return None, "No resume file uploaded. Please upload a PDF resume.", "warning", 400

        file = request.files["resume_file"]
        if file.filename == "":
            return None, "Please choose a PDF file to upload.", "warning", 400

        if not (file and allowed_file(file.filename)):
            return None, "Invalid file format. Please upload a PDF (.pdf) file.", "danger", 400

        safe_name = secure_filename(file.filename)
        if not safe_name:
            return None, "Invalid filename. Please rename your PDF and try again.", "danger", 400

        filename = safe_name
        resume_text = analyzer.extract_text_from_pdf(file.stream)

        # Save unique copy to uploads folder
        stored_filename = f"{uuid.uuid4().hex[:8]}_{safe_name}"
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        try:
            file.stream.seek(0)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], stored_filename))
        except OSError as exc:
            logger.warning("Failed to save uploaded copy %s: %s", stored_filename, exc)
            stored_filename = ""

    if not resume_text:
        _cleanup_uploaded_file(stored_filename)
        return (
            None,
            "Could not extract readable text from the uploaded PDF. Please make sure the PDF is not scanned or password-protected.",
            "danger",
            400,
        )

    analysis_result = analyzer.analyze_resume(resume_text, job_description)

    if not job_title:
        first_line = job_description.split("\n")[0].strip()
        job_title = first_line[:50] if first_line else "Target Job Role"

    new_id = database.save_analysis(
        filename=filename,
        job_title=job_title,
        score=analysis_result["score"],
        matched_skills=analysis_result["matched_skills"],
        missing_skills=analysis_result["missing_skills"],
        suggestions=analysis_result["suggestions"],
        resume_text_preview=resume_text,
        jd_preview=job_description,
        all_resume_skills=analysis_result["all_resume_skills"],
        stored_filename=stored_filename,
    )

    record = database.get_analysis_by_id(new_id)
    return record, None, "success", 201


@app.route("/")
def index():
    all_analyses = database.get_all_analyses()
    recent_analyses = all_analyses[:3]
    total_count = len(all_analyses)
    return render_template("index.html", recent=recent_analyses, total_count=total_count)


@app.route("/upload")
def upload():
    reuse_id = request.args.get("reuse_id", type=int)
    prefill_title = ""
    prefill_jd = ""
    if reuse_id:
        existing = database.get_analysis_by_id(reuse_id)
        if existing:
            prefill_title = existing.get("job_title") or ""
            prefill_jd = existing.get("jd_preview") or ""
    return render_template("upload.html", prefill_title=prefill_title, prefill_jd=prefill_jd)


@app.route("/analyze", methods=["POST"])
def analyze():
    record, error_msg, category, _ = _process_analysis_request()
    if error_msg:
        flash(error_msg, category)
        return redirect(url_for("upload"))

    flash("Resume analysis completed successfully!", "success")
    return redirect(url_for("result", analysis_id=record["id"]))


@app.route("/result/<int:analysis_id>")
def result(analysis_id):
    analysis = database.get_analysis_by_id(analysis_id)
    if not analysis:
        flash("Analysis report not found.", "warning")
        return redirect(url_for("history"))

    return render_template("result.html", item=analysis)


@app.route("/history")
def history():
    search_query = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "newest").strip()
    analyses = database.get_all_analyses(search_query=search_query, sort_by=sort_by)
    stats = database.get_stats()
    return render_template(
        "history.html",
        analyses=analyses,
        stats=stats,
        search_query=search_query,
        sort_by=sort_by,
    )


@app.route("/export-csv")
def export_csv():
    search_query = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "newest").strip()
    analyses = database.get_all_analyses(search_query=search_query, sort_by=sort_by)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Filename", "Job Title", "Score (%)", "Matched Skills", "Missing Skills", "Date"])
    for item in analyses:
        writer.writerow([
            item["id"],
            item["filename"],
            item["job_title"],
            item["score"],
            ", ".join(item["matched_skills"]),
            ", ".join(item["missing_skills"]),
            item["created_at"],
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=analysis_history.csv"},
    )


@app.route("/delete/<int:analysis_id>", methods=["POST"])
def delete_entry(analysis_id):
    existing = database.get_analysis_by_id(analysis_id)
    if existing:
        _cleanup_uploaded_file(existing.get("stored_filename"))
    database.delete_analysis(analysis_id)
    flash("Analysis record deleted successfully.", "info")
    return redirect(url_for("history"))


@app.route("/clear-history", methods=["POST"])
def clear_history():
    for item in database.get_all_analyses():
        _cleanup_uploaded_file(item.get("stored_filename"))
    database.clear_all_analyses()
    flash("All analysis history has been cleared.", "info")
    return redirect(url_for("history"))


@app.route("/sample/<path:filename>")
def download_sample(filename):
    if filename not in ALLOWED_SAMPLES:
        return render_template("index.html"), 404
    return send_from_directory(SAMPLE_FOLDER, filename, as_attachment=True)


# --- JSON REST API Endpoints ---

@app.route("/api/history", methods=["GET"])
def api_history():
    search_query = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "newest").strip()
    analyses = database.get_all_analyses(search_query=search_query, sort_by=sort_by)
    return jsonify({"count": len(analyses), "stats": database.get_stats(), "results": analyses})


@app.route("/api/result/<int:analysis_id>", methods=["GET"])
def api_result(analysis_id):
    analysis = database.get_analysis_by_id(analysis_id)
    if not analysis:
        return jsonify({"error": "Analysis record not found."}), 404
    return jsonify(analysis)


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    record, error_msg, _, status_code = _process_analysis_request()
    if error_msg:
        return jsonify({"error": error_msg}), status_code
    return jsonify(record), 201


@app.errorhandler(413)
def request_entity_too_large(error):
    flash("File size exceeds maximum limit of 16 MB. Please upload a smaller PDF.", "danger")
    return render_template("upload.html", prefill_title="", prefill_jd=""), 413


@app.errorhandler(404)
def page_not_found(error):
    return render_template("index.html"), 404


if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    app.run(debug=debug_mode, host="127.0.0.1", port=5000)
