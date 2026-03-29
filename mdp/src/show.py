import os
import json
import cv2
import numpy as np


def spots(data_directory: str):
    image = cv2.imread("temp/test.jpg")

    with open(os.path.join(data_directory, "config.json"), "r") as file:
        data = json.load(file)

    for row in data["spots"]:
        for spot in row:
            cv2.rectangle(
                image,
                spot[0:2],
                spot[2:4],
                (100, 255, 100),
                3,
            )

    cv2.imshow("Spots", image)
    cv2.waitKey(0)


# Threshold visualization isn't needed with YOLO-based detection.
# keep stub in case future debugging is required.
def threshold(data_directory: str):
    print("Thresholds no longer used; use YOLO model outputs instead.")
