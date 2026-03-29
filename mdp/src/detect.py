import os
import json
import cv2
import time
from datetime import datetime
from typing import List, Tuple
from ultralytics import YOLO

import config

DATA_CONFIG_FILENAME = "config.json"
OCCUPANCY_CLASSES = {"car", "truck", "bus", "motorbike"}
DEFAULT_PARKING_SLOTS = [
    (100, 200, 200, 300),
    (220, 200, 320, 300),
    (340, 200, 440, 300),
]

yolo_model = None


def _init_yolo() -> None:
    global yolo_model
    if yolo_model is None:
        print("Loading YOLO model from yolov8n.pt...")
        yolo_model = YOLO("yolov8n.pt")
        print("YOLO model loaded successfully.")


def load_parking_slots(data_directory: str) -> List[Tuple[int, int, int, int]]:
    config_path = os.path.join(data_directory, DATA_CONFIG_FILENAME)
    if os.path.exists(config_path):
        with open(config_path, "r") as file:
            data = json.load(file)
            raw_spots = data.get("spots", [])
            slots: List[Tuple[int, int, int, int]] = []
            for row in raw_spots:
                for spot in row:
                    if len(spot) == 4:
                        slots.append(tuple(int(v) for v in spot))
            if slots:
                return slots
    return DEFAULT_PARKING_SLOTS


def box_intersects(slot: Tuple[int, int, int, int], box: Tuple[int, int, int, int]) -> bool:
    sx1, sy1, sx2, sy2 = slot
    bx1, by1, bx2, by2 = box
    if bx2 <= sx1 or bx1 >= sx2 or by2 <= sy1 or by1 >= sy2:
        return False
    return True


def _save_output_image(image, directory: str, prefix: str) -> str:
    os.makedirs(directory, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"{prefix}_{timestamp}.jpg"
    path = os.path.join(directory, filename)
    cv2.imwrite(path, image)
    print(f"Saved output image to {path}")
    return path


def _get_output_dir(data_directory: str) -> str:
    if os.path.isabs(config.OUTPUT_DIR):
        return config.OUTPUT_DIR
    return os.path.join(data_directory, config.OUTPUT_DIR)


def detect_image(image, data_directory: str, save_output: bool = True, output_prefix: str = "parking_output") -> dict:
    slots = load_parking_slots(data_directory)
    if not slots:
        raise RuntimeError("No parking slots configured. Update data/config.json or use configure.py.")

    _init_yolo()
    print("Running detection on a single image...")
    results = yolo_model.predict(image, imgsz=416, device="cpu", verbose=False)
    detections = results[0].boxes

    print(f"Found {len(detections)} total detections.")
    car_boxes = []
    for det in detections:
        cls = int(det.cls)
        conf = float(det.conf)
        label = results[0].names[cls]
        print(f"Detected object: {label} (confidence={conf:.2f})")
        if conf < 0.35:
            continue
        if label in OCCUPANCY_CLASSES:
            x1, y1, x2, y2 = map(int, det.xyxy[0])
            car_boxes.append((x1, y1, x2, y2))

    status = []
    for slot in slots:
        occupied = any(box_intersects(slot, car_box) for car_box in car_boxes)
        status.append(occupied)

    annotated = image.copy()
    for idx, slot in enumerate(slots, start=1):
        x1, y1, x2, y2 = slot
        color = (0, 0, 255) if status[idx - 1] else (0, 255, 0)
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        label = "OCCUPIED" if status[idx - 1] else "FREE"
        cv2.putText(annotated, f"Slot {idx}: {label}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    output_path = None
    if save_output:
        output_path = _save_output_image(annotated, _get_output_dir(data_directory), output_prefix)

    return {
        "slot_status": status,
        "occupied_count": sum(status),
        "total": len(status),
        "output_path": output_path,
        "annotated": annotated,
    }


def detect(data_directory: str) -> None:
    print("Loading parking slot configuration...")
    slots = load_parking_slots(data_directory)
    if not slots:
        print("No parking slots configured. Update data/config.json or use configure.py.")
        return

    if config.USE_CAMERA:
        print("Opening webcam...")
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            raise RuntimeError("Cannot open webcam. Make sure the USB camera is attached and /dev/video0 is available.")
    else:
        print("USE_CAMERA=false: using sample image temp/test.jpg")
        cap = None

    print("Initializing YOLO model...")
    _init_yolo()

    show_window = not config.HEADLESS
    if show_window:
        try:
            cv2.namedWindow("Parking", cv2.WINDOW_NORMAL)
        except cv2.error:
            show_window = False
            print("Display unavailable; switching to headless output mode.")

    print("Starting parking detection.")
    print(f"HEADLESS={config.HEADLESS}, SAVE_OUTPUT={config.SAVE_OUTPUT}, OUTPUT_DIR={config.OUTPUT_DIR}, USE_CAMERA={config.USE_CAMERA}")
    while True:
        if cap is not None:
            ret, image = cap.read()
            if not ret or image is None:
                print("Failed to capture frame from webcam")
                break
        else:
            image = cv2.imread("temp/test.jpg")
            if image is None:
                raise RuntimeError("temp/test.jpg not found. Cannot run without camera.")

        print("Running object detection on current frame...")
        result = detect_image(image, data_directory, save_output=config.SAVE_OUTPUT, output_prefix="parking_output")
        annotated = result["annotated"]
        status = result["slot_status"]

        if not config.HEADLESS and show_window:
            cv2.imshow("Parking", annotated)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("Quit signal received. Exiting.")
                break
        else:
            print("Saved frame to output; continuing in terminal-only mode.")

        occupied_count = sum(status)
        for idx, occupied in enumerate(status, start=1):
            state = "OCCUPIED" if occupied else "FREE"
            print(f"Slot {idx}: {state}")
        print(f"Used: {occupied_count}/{len(slots)}")
        print("---")

        if not config.USE_CAMERA:
            break
        time.sleep(1)

    if cap is not None:
        cap.release()
    if show_window:
        cv2.destroyAllWindows()

    print("Parking detection ended.")


if __name__ == "__main__":
    print("Running detect.py directly from terminal...")
    detect("data")


def check_spot_is_occupied(image) -> bool:
    _init_yolo()
    results = yolo_model.predict(image, imgsz=416, device="cpu", verbose=False)
    for det in results[0].boxes:
        cls = int(det.cls)
        conf = float(det.conf)
        name = results[0].names[cls]
        if conf > 0.5 and name in OCCUPANCY_CLASSES:
            return True
    return False
