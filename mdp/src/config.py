import json
import os
from pathlib import Path

CONFIG_FILE_PATH = Path(__file__).with_name("config.json")

DEFAULT_CONFIG = {
    "headless": True,
    "save_output": True,
    "output_dir": "outputs",
    "use_camera": True,
}

# Start with display-based default, then override from JSON and finally from env.
display_value = os.environ.get("DISPLAY", "")
auto_headless = not bool(display_value and display_value.strip())

json_config = {}
if CONFIG_FILE_PATH.exists():
    try:
        with CONFIG_FILE_PATH.open("r", encoding="utf-8") as file:
            json_config = json.load(file)
            if not isinstance(json_config, dict):
                json_config = {}
    except (json.JSONDecodeError, OSError):
        json_config = {}

CONFIG = {**DEFAULT_CONFIG, **json_config}

HEADLESS = CONFIG.get("headless", auto_headless)
if "HEADLESS" in os.environ:
    HEADLESS = os.environ.get("HEADLESS", "True").strip().lower() in ("1", "true", "yes")

SAVE_OUTPUT = bool(CONFIG.get("save_output", True))
OUTPUT_DIR = str(CONFIG.get("output_dir", "outputs"))
USE_CAMERA = bool(CONFIG.get("use_camera", True))
