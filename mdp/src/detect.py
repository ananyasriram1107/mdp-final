import os
import json
import cv2
import numpy as np
import time 
# subprocess removed; using OpenCV VideoCapture for webcam


# Raspberry Pi hardware-specific imports removed
# Keeping only OpenCV and standard library dependencies


# Hardware-specific LCD and PWM initialization removed
# System will output status to console instead of driving physical devices


# predefined parking slots as (x1, y1, x2, y2) tuples
# can be modified to match the layout of the camera view
PARKING_SLOTS = [
    (100, 200, 200, 300),
    (220, 200, 320, 300),
    (340, 200, 440, 300),
    # add more slots as needed
]

def detect(data_directory: str):
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Cannot open webcam")

    # make sure model is loaded before entering loop
    _init_yolo()

    while True:
        # config file could still hold other information, read if necessary
        with open(os.path.join(data_directory, "config.json"), "r") as file:
            data = json.load(file)

        ret, image = cap.read()
        if not ret:
            print("Failed to capture frame from webcam")
            break

        # run YOLO on the full frame and collect car bounding boxes
        full_dets = yolo_model.predict(image, imgsz=416, device='cpu', verbose=False)

        # debugging: draw all detections and report labels
        image = full_dets[0].plot()  # returns annotated frame
        cars = []
        for det in full_dets[0].boxes:
            cls = int(det.cls)
            conf = float(det.conf)
            label = full_dets[0].names[cls]
            print("Detected:", label)
            if label == "car":
                x1, y1, x2, y2 = map(int, det.xyxy[0])
                cars.append((x1, y1, x2, y2))
        print("Cars detected:", len(cars))

        car_boxes = cars  # use debugging list for later processing

        # determine occupancy by checking car box centers
        status = []
        count = 0
        total = 0
        for slot in PARKING_SLOTS:
            x1, y1, x2, y2 = slot
            occupied = False
            for (cx1, cy1, cx2, cy2) in car_boxes:
                cx = (cx1 + cx2) // 2
                cy = (cy1 + cy2) // 2
                if x1 <= cx <= x2 and y1 <= cy <= y2:
                    occupied = True
                    break
            status.append(occupied)
            total += 1
            if occupied:
                count += 1

        # draw rectangles on frame: green=free, red=occupied
        for idx, slot in enumerate(PARKING_SLOTS):
            x1, y1, x2, y2 = slot
            color = (0, 255, 0) if not status[idx] else (0, 0, 255)
            cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)

        # show annotated frame and allow quit
        cv2.imshow('Parking', image)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        # Instead of updating hardware LCD or changing PWM duty cycle,
        # print each slot's state individually.
        for idx, occupied in enumerate(status, start=1):
            state = "OCCUPIED" if occupied else "FREE"
            print(f"Slot {idx}: {state}")
        print(f"Used: {count}/{total}")
        time.sleep(1)
    cap.release()
    cv2.destroyAllWindows()


# YOLOv8 model instance (loaded once)
from ultralytics import YOLO

yolo_model = None

def _init_yolo():
    global yolo_model
    if yolo_model is None:
        # load the tiny YOLOv8 model (downloaded automatically if needed)
        yolo_model = YOLO("yolov8n.pt")


def check_spot_is_occupied(image):
    # ensure model is loaded
    _init_yolo()

    # ultralytics accepts numpy arrays directly
    results = yolo_model.predict(image, imgsz=416, device='cpu', verbose=False)
    # results[0] contains detections
    for det in results[0].boxes:
        cls = int(det.cls)
        conf = float(det.conf)
        name = results[0].names[cls]
        if conf > 0.5 and name in ("car", "truck", "bus", "motorbike"):
            return True
    return False
