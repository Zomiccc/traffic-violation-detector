"""
Configuration for the AI Traffic Violation Detection System.
Adjust these values for your camera/video setup.
"""

# Speed limit in km/h - vehicles above this get a red box (violation)
SPEED_LIMIT_KMH = 50

# Two horizontal reference lines (y pixel coordinates) for speed estimation.
# Vehicles are timed crossing from LINE_1 to LINE_2.
# Set according to your video (e.g. 0.3 * height and 0.7 * height).
# If None, they'll be auto-set to 30% and 70% of frame height.
LINE_1_Y_RATIO = 0.35   # top line (fraction of frame height)
LINE_2_Y_RATIO = 0.65   # bottom line

# Real-world distance between the two lines in meters (calibrate for your camera).
DISTANCE_BETWEEN_LINES_METERS = 10.0

# YOLO model: "yolov8n.pt" (fast), "yolov8s.pt", "yolov8m.pt" (more accurate)
YOLO_MODEL = "yolov8n.pt"

# COCO class IDs for vehicles: car, motorcycle, bus, truck
VEHICLE_CLASS_IDS = [2, 3, 5, 7]

# Output
OUTPUT_VIDEO_SUFFIX = "_annotated"
OUTPUT_CSV_NAME = "violations.csv"
OUTPUT_SNAPSHOTS_DIR = "violation_snapshots"
