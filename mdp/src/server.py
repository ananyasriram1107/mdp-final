import os
import json
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, request, jsonify

from detect import detect_image
import config

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / config.OUTPUT_DIR

app = Flask(__name__)


@app.route("/upload", methods=["POST"])
def upload_image():
    if "file" not in request.files:
        return jsonify({"status": "error", "message": "Missing file field"}), 400

    file = request.files["file"]
    if file.filename == "" or file.content_length == 0:
        return jsonify({"status": "error", "message": "Uploaded file is empty"}), 400

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"upload_{timestamp}.jpg"
    upload_path = UPLOAD_DIR / filename
    file.save(upload_path)

    print(f"Received upload: {upload_path}")

    raw_bytes = upload_path.read_bytes()
    nparr = np.frombuffer(raw_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        return jsonify({"status": "error", "message": "Uploaded file is not a valid image."}), 400

    print("Running YOLO detection on uploaded image...")
    result = detect_image(image, str(DATA_DIR), save_output=config.SAVE_OUTPUT, output_prefix="server_output")

    response = {
        "status": "ok",
        "input_file": str(upload_path),
        "output_file": result.get("output_path"),
        "slot_status": result.get("slot_status", []),
        "occupied_count": result.get("occupied_count", 0),
        "total_slots": result.get("total", 0),
    }
    return jsonify(response)


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "message": "Server is running"})


def run_server(host: str = "0.0.0.0", port: int = 8000) -> None:
    print(f"Starting Flask server on http://{host}:{port}/upload")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    app.run(host=host, port=port)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run Flask server for image upload and YOLO detection.")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on")
    args = parser.parse_args()
    run_server(args.host, args.port)
