import sys
import cv2
import json
import mimetypes
import tempfile
from datetime import datetime
from pathlib import Path

import requests

SERVER_URL = "http://192.168.0.70:8000/upload"
FALLBACK_IMAGE = Path(__file__).resolve().parent / "test.jpg"


def capture_image() -> Path:
    print("Capturing image from camera...")
    image = None

    cap = cv2.VideoCapture(0)
    if cap.isOpened():
        ret, image = cap.read()
        cap.release()
        if not ret or image is None:
            print("Warning: camera capture failed. Falling back to local image.")
            image = None
    else:
        print("Warning: camera unavailable. Falling back to local image.")

    if image is None:
        if not FALLBACK_IMAGE.exists():
            raise RuntimeError(f"Fallback image not found: {FALLBACK_IMAGE}")
        print(f"Loading fallback image from {FALLBACK_IMAGE}")
        image = cv2.imread(str(FALLBACK_IMAGE))
        if image is None:
            raise RuntimeError(f"Failed to read fallback image: {FALLBACK_IMAGE}")

    temp_dir = Path(tempfile.gettempdir())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    temp_path = temp_dir / f"pi_capture_{timestamp}.jpg"
    if not cv2.imwrite(str(temp_path), image):
        raise RuntimeError(f"Failed to save captured image to {temp_path}")

    print(f"Saved temporary image to {temp_path}")
    return temp_path


def send_image(server_url: str, image_path: Path) -> None:
    print(f"Sending image to {server_url}...")
    content_type = mimetypes.guess_type(str(image_path))[0] or "application/octet-stream"

    try:
        with image_path.open("rb") as image_file:
            files = {"file": (image_path.name, image_file, content_type)}
            response = requests.post(server_url, files=files, timeout=30)

        response.raise_for_status()

        try:
            data = response.json()
        except json.JSONDecodeError:
            print("Invalid JSON response from server.")
            print(response.text)
            return

        print("Server response received:")
        if data.get("status") != "ok":
            print(json.dumps(data, indent=2))
            return

        if "detected_objects" in data:
            print("Detected objects:")
            for obj in data["detected_objects"]:
                print(f"  - {obj}")
        elif "slot_status" in data:
            print("Slot status:")
            for idx, occupied in enumerate(data.get("slot_status", []), start=1):
                print(f"  Slot {idx}: {'OCCUPIED' if occupied else 'FREE'}")
            print(f"Occupied count: {data.get('occupied_count', 0)} / {data.get('total_slots', 0)}")
        else:
            print(json.dumps(data, indent=2))

        if data.get("output_file"):
            print(f"Output image saved by server: {data['output_file']}")

    except requests.exceptions.ConnectionError as exc:
        print("Failed to connect to the server.")
        print(f"Server URL: {server_url}")
        print(f"Error: {exc}")
    except requests.exceptions.Timeout as exc:
        print("Request timed out while contacting the server.")
        print(f"Error: {exc}")
    except requests.exceptions.HTTPError as exc:
        print(f"Server returned an HTTP error: {exc}")
        try:
            print(response.text)
        except Exception:
            pass
    except Exception as exc:
        print(f"Unexpected error: {exc}")


def run_client(server_url: str = SERVER_URL) -> None:
    image_path = capture_image()
    try:
        send_image(server_url, image_path)
    finally:
        if image_path.exists():
            try:
                image_path.unlink()
                print(f"Removed temporary image {image_path}")
            except Exception:
                pass


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Raspberry Pi client: capture image and send it to a remote server.")
    parser.add_argument("--server-url", default=SERVER_URL, help="Server upload endpoint URL")
    args = parser.parse_args()

    print("Starting Raspberry Pi client...")
    run_client(args.server_url)
