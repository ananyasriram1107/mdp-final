import os
import json
import cv2
from datetime import datetime

import config


def spots(data_directory: str) -> None:
    image = cv2.imread("temp/test.jpg")
    if image is None:
        raise RuntimeError("temp/test.jpg not found. Use a sample image or configure spots with the webcam.")

    with open(os.path.join(data_directory, "config.json"), "r") as file:
        data = json.load(file)

    for row in data.get("spots", []):
        for spot in row:
            cv2.rectangle(
                image,
                (spot[0], spot[1]),
                (spot[2], spot[3]),
                (100, 255, 100),
                3,
            )

    if config.SAVE_OUTPUT:
        output_dir = os.path.join(data_directory, config.OUTPUT_DIR)
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        output_path = os.path.join(output_dir, f"spots_preview_{timestamp}.jpg")
        cv2.imwrite(output_path, image)
        print(f"Saved spots preview to {output_path}")
    else:
        print("SAVE_OUTPUT is disabled; spots preview not saved.")
    if not config.HEADLESS:
        try:
            cv2.imshow("Spots", image)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        except cv2.error:
            print("Unable to show spots preview window.")


# Threshold visualization isn't needed with YOLO-based detection.
# keep stub in case future debugging is required.
def threshold(data_directory: str) -> None:
    print("Thresholds no longer used; use YOLO model outputs instead.")
