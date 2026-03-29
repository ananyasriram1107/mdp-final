import os
import json
import cv2
from datetime import datetime
from typing import List

import config


def _make_default_spots(image_shape, layout: List[int]) -> List[List[List[int]]]:
    height, width = image_shape[:2]
    margin_y = int(height * 0.15)
    row_height = int(height * 0.18)
    spacing_x = int(width * 0.02)
    spots = []

    for row_index, count in enumerate(layout):
        top = margin_y + row_index * (row_height + int(height * 0.05))
        bottom = min(top + row_height, height - margin_y)
        if count <= 0:
            continue

        total_spacing = spacing_x * (count - 1)
        slot_width = (width - 2 * spacing_x - total_spacing) // count
        row = []
        for i in range(count):
            left = spacing_x + i * (slot_width + spacing_x)
            right = left + slot_width
            right = min(right, width - spacing_x)
            row.append([left, top, right, bottom])
        spots.append(row)
    return spots


def spots(data_directory: str, parking_spots: List[int]) -> None:
    print("Generating parking spot configuration from terminal parameters...")
    if not parking_spots:
        parking_spots = [3, 2]
        print("No parking layout provided; using default layout [3, 2].")

    image = None
    if config.USE_CAMERA:
        print("Capturing a frame from the camera for layout generation...")
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, image = cap.read()
            cap.release()
            if not ret or image is None:
                raise RuntimeError("Failed to capture an image from the webcam for configuration.")
        else:
            print("Camera unavailable; falling back to sample image temp/test.jpg.")

    if image is None:
        image = cv2.imread("temp/test.jpg")
        if image is None:
            raise RuntimeError("Cannot open webcam or load temp/test.jpg. Provide a camera or a sample image.")

    spots = _make_default_spots(image.shape, parking_spots)

    for row in spots:
        for spot in row:
            cv2.rectangle(
                image,
                (spot[0], spot[1]),
                (spot[2], spot[3]),
                (100, 255, 100),
                3,
            )

    os.makedirs(data_directory, exist_ok=True)

    try:
        with open(os.path.join(data_directory, "config.json"), "r") as file:
            data = json.load(file)
    except FileNotFoundError:
        data = {}

    data["spots"] = spots

    with open(os.path.join(data_directory, "config.json"), "w") as file:
        json.dump(data, file, indent=2)

    if config.SAVE_OUTPUT:
        output_dir = os.path.join(data_directory, config.OUTPUT_DIR)
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        output_path = os.path.join(output_dir, f"configured_spots_{timestamp}.jpg")
        cv2.imwrite(output_path, image)
        print(f"Saved configured spot preview to {output_path}")
    else:
        print("SAVE_OUTPUT is disabled; configured spot preview not saved.")
    if not config.HEADLESS:
        try:
            cv2.imshow("Configured Spots", image)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        except cv2.error:
            print("Unable to show configuration preview window.")


# Threshold configuration is no longer used; object detection via YOLO handles occupancy.
