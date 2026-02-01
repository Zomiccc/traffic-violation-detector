"""
AI Traffic Violation Detection System - Web interface.
Upload a video, set options, run detection, view violations and download results.
"""

import csv
import shutil
import uuid
from pathlib import Path

from flask import Flask, request, jsonify, render_template, send_file

from detector import run_detection

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500 MB max upload
app.config["UPLOAD_FOLDER"] = Path(__file__).resolve().parent / "uploads"
app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {"mp4", "avi", "mkv", "mov", "webm"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "video" not in request.files:
        return jsonify({"error": "No video file"}), 400
    f = request.files["video"]
    if f.filename == "":
        return jsonify({"error": "No file selected"}), 400
    if not allowed_file(f.filename):
        return jsonify({"error": "Invalid format. Use: mp4, avi, mkv, mov, webm"}), 400
    ext = f.filename.rsplit(".", 1)[1].lower()
    safe_name = f"{uuid.uuid4().hex[:12]}.{ext}"
    path = app.config["UPLOAD_FOLDER"] / safe_name
    f.save(str(path))
    return jsonify({"filename": safe_name, "original": f.filename})


@app.route("/process", methods=["POST"])
def process():
    data = request.get_json() or {}
    filename = data.get("filename")
    if not filename or not (app.config["UPLOAD_FOLDER"] / filename).is_file():
        return jsonify({"error": "Video not found"}), 400
    video_path = app.config["UPLOAD_FOLDER"] / filename
    speed_limit = data.get("speed_limit")
    line1 = data.get("line1")
    line2 = data.get("line2")
    distance = data.get("distance")
    try:
        result = run_detection(
            video_path=str(video_path),
            output_dir=str(video_path.parent),
            speed_limit_kmh=float(speed_limit) if speed_limit is not None else None,
            line1_ratio=float(line1) if line1 is not None else None,
            line2_ratio=float(line2) if line2 is not None else None,
            distance_meters=float(distance) if distance is not None else None,
            save_snapshots=True,
            verbose=False,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    base = video_path.stem
    ext = video_path.suffix
    out_video_name = f"{base}_annotated{ext}"
    out_video_path = video_path.parent / out_video_name
    csv_path = video_path.parent / "violations.csv"
    violations = []
    csv_download_name = None
    if csv_path.is_file():
        with open(csv_path, newline="", encoding="utf-8") as fp:
            reader = csv.DictReader(fp)
            violations = list(reader)
        csv_download_name = f"{base}_violations.csv"
        shutil.copy(csv_path, video_path.parent / csv_download_name)
    return jsonify({
        "output_video": out_video_name,
        "violations_csv": csv_download_name,
        "violations": violations,
        "violations_count": len(violations),
        "frames_processed": result.get("frames_processed", 0),
    })


@app.route("/download/<path:filename>")
def download(filename):
    path = app.config["UPLOAD_FOLDER"] / filename
    if not path.is_file():
        return "Not found", 404
    return send_file(path, as_attachment=True, download_name=filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
