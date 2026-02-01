# AI Traffic Violation Detection System (MVP)

Detect vehicles in a video, track them, estimate speed between two reference lines, and flag **overspeeding** with red boxes. Compliant vehicles get green boxes. Outputs an annotated video and a CSV log of violations.

## Features

- **Video input**: Process any uploaded traffic video frame by frame.
- **Vehicle detection**: YOLOv8 detects cars, motorcycles, buses, trucks.
- **Vehicle tracking**: ByteTrack assigns stable IDs across frames.
- **Speed estimation**: Two horizontal reference lines; time between crossings → speed (km/h).
- **Violation detection**: Speed &gt; limit → **red box** (overspeeding); else **green box**.
- **Visual feedback**: Bounding boxes, vehicle ID, speed, violation type on video.
- **Data logging**: CSV with vehicle ID, violation type, speed, timestamp, frame; optional crop snapshots.

## Setup

```bash
cd traffic-violation-detector
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
```

On first run, Ultralytics will download the YOLOv8 model (e.g. `yolov8n.pt`).

## Usage

```bash
# Default: speed limit and line positions from config.py
python run.py path/to/your_traffic_video.mp4

# Custom speed limit and output folder
python run.py video.mp4 --speed-limit 60 --output-dir ./output

# Adjust reference lines (Y ratio 0–1) and real-world distance
python run.py video.mp4 --line1 0.3 --line2 0.7 --distance 15

# No violation snapshots, quiet mode
python run.py video.mp4 --no-snapshots --quiet
```

## Configuration

Edit `config.py` to change:

- `SPEED_LIMIT_KMH` – speed limit (km/h).
- `LINE_1_Y_RATIO`, `LINE_2_Y_RATIO` – reference line positions (fraction of frame height).
- `DISTANCE_BETWEEN_LINES_METERS` – real-world distance between the two lines (calibrate for your camera).
- `YOLO_MODEL` – e.g. `yolov8n.pt` (fast) or `yolov8s.pt` / `yolov8m.pt` (more accurate).

## Output

- **Annotated video**: `{input_name}_annotated.mp4` in the output directory (yellow = reference lines, green = OK, red = overspeeding).
- **violations.csv**: Columns `vehicle_id`, `violation_type`, `speed_kmh`, `timestamp_sec`, `frame`, `snapshot`.
- **violation_snapshots/** (optional): Crop images of each violating vehicle.

## Calibration

Speed is computed as `distance_meters / time_seconds * 3.6` (km/h). Set `DISTANCE_BETWEEN_LINES_METERS` to the real distance between the two reference lines in your scene (e.g. measure with a known length or use a known-speed vehicle once).

## Tech

- **Python 3.10+**
- **OpenCV** – video I/O and drawing.
- **Ultralytics YOLOv8** – object detection + ByteTrack tracking.
- **CSV** – violation log.

## Optional extensions (not in MVP)

- Helmet detection (motorcycles).
- Red-light violation (ROI + traffic light state).
