"""
AI Traffic Violation Detection System - Core detector.
Detects vehicles, tracks them, estimates speed between two lines,
and flags overspeeding with red boxes; compliant vehicles get green boxes.
"""

import csv
import os
import time
from pathlib import Path
from collections import defaultdict

import cv2
import numpy as np
from ultralytics import YOLO

import config


# Crossing state: "none" | "line1" | "done"
def _center(box_xyxy):
    x1, y1, x2, y2 = box_xyxy
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def _crossed_line(prev_y, curr_y, line_y, direction_down=True):
    """True if center crossed line in the given direction (default: moving down)."""
    if prev_y is None:
        return False
    if direction_down:
        return prev_y < line_y <= curr_y or prev_y <= line_y < curr_y
    return prev_y > line_y >= curr_y or prev_y >= line_y > curr_y


def run_detection(
    video_path: str,
    output_dir: str | None = None,
    speed_limit_kmh: float | None = None,
    line1_ratio: float | None = None,
    line2_ratio: float | None = None,
    distance_meters: float | None = None,
    save_snapshots: bool = True,
    verbose: bool = True,
):
    """
    Run full pipeline: load video, detect & track vehicles, estimate speed,
    draw red/green boxes, log violations, write annotated video and CSV.
    """
    speed_limit_kmh = speed_limit_kmh or config.SPEED_LIMIT_KMH
    line1_ratio = line1_ratio if line1_ratio is not None else config.LINE_1_Y_RATIO
    line2_ratio = line2_ratio if line2_ratio is not None else config.LINE_2_Y_RATIO
    distance_meters = distance_meters or config.DISTANCE_BETWEEN_LINES_METERS

    video_path = Path(video_path)
    if not video_path.is_file():
        raise FileNotFoundError(f"Video not found: {video_path}")

    out_dir = Path(output_dir or video_path.parent)
    out_dir.mkdir(parents=True, exist_ok=True)
    snapshots_dir = out_dir / config.OUTPUT_SNAPSHOTS_DIR
    if save_snapshots:
        snapshots_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    line1_y = int(height * line1_ratio)
    line2_y = int(height * line2_ratio)

    out_name = video_path.stem + config.OUTPUT_VIDEO_SUFFIX + video_path.suffix
    out_video_path = out_dir / out_name
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_video_path), fourcc, fps, (width, height))

    model = YOLO(config.YOLO_MODEL)
    vehicle_ids = set(config.VEHICLE_CLASS_IDS)

    # Per-track_id: { "state": "none"|"line1"|"done", "prev_y": float, "time_line1": float, "speed_kmh": float }
    track_state = defaultdict(lambda: {"state": "none", "prev_y": None, "time_line1": None, "speed_kmh": None})
    # Simple centroid tracking: match detections to previous frame by nearest center (no lap dependency)
    next_tid = 1
    prev_centroids = []  # list of (tid, (cx, cy))
    MAX_MATCH_DIST = 80.0  # pixels

    logged_ids = set()
    violations_rows = []

    frame_idx = 0
    t0 = time.perf_counter()

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame_time = frame_idx / fps

        results = model.predict(
            frame,
            classes=list(vehicle_ids),
            verbose=False,
        )

        if results and len(results) > 0:
            r = results[0]
            boxes = r.boxes
            if boxes is None or len(boxes) == 0:
                prev_centroids = []
            elif boxes is not None:
                xyxy = boxes.xyxy.cpu().numpy()
                cls = boxes.cls.cpu().numpy().astype(int)
                centers = [_center(box) for box in xyxy]
                # Match to previous frame by nearest centroid
                used_prev = set()
                tid_list = []
                for i in range(len(xyxy)):
                    cx, cy = centers[i]
                    best_tid = None
                    best_d = MAX_MATCH_DIST
                    for j, (ptid, (pcx, pcy)) in enumerate(prev_centroids):
                        if j in used_prev:
                            continue
                        d = np.hypot(cx - pcx, cy - pcy)
                        if d < best_d:
                            best_d = d
                            best_tid = ptid
                            best_j = j
                    if best_tid is not None:
                        used_prev.add(best_j)
                        tid_list.append(best_tid)
                    else:
                        tid_list.append(next_tid)
                        next_tid += 1
                prev_centroids = [(tid_list[i], centers[i]) for i in range(len(xyxy))]
                # Only consider vehicle classes for drawing/tracking
                for i in range(len(xyxy)):
                    box = xyxy[i]
                    c = cls[i]
                    if c not in vehicle_ids:
                        continue
                    tid = tid_list[i]
                    cx, cy = _center(box)
                    state = track_state[tid]
                    prev_y = state["prev_y"]

                    # Crossing line1 (top) -> line2 (bottom): vehicle moving down
                    if state["state"] == "none":
                        if _crossed_line(prev_y, cy, line1_y, direction_down=True):
                            state["state"] = "line1"
                            state["time_line1"] = frame_time
                    elif state["state"] == "line1":
                        if _crossed_line(prev_y, cy, line2_y, direction_down=True):
                            dt = frame_time - state["time_line1"]
                            if dt > 0:
                                speed_ms = distance_meters / dt
                                state["speed_kmh"] = speed_ms * 3.6
                            state["state"] = "done"

                    state["prev_y"] = float(cy)

                    # Decide color and label
                    speed_kmh = state["speed_kmh"]
                    if speed_kmh is not None:
                        is_violation = speed_kmh > speed_limit_kmh
                        color = (0, 0, 255) if is_violation else (0, 255, 0)  # BGR red / green
                        label = f"ID:{tid} {speed_kmh:.0f} km/h {'OVERSPEED' if is_violation else 'OK'}"
                        if is_violation and tid not in logged_ids:
                            logged_ids.add(tid)
                            snap_name = ""
                            if save_snapshots:
                                x1, y1, x2, y2 = map(int, box)
                                crop = frame[max(0, y1):y2, max(0, x1):x2]
                                if crop.size > 0:
                                    snap_name = f"violation_{tid}_frame{frame_idx}.jpg"
                                    snap_path = snapshots_dir / snap_name
                                    cv2.imwrite(str(snap_path), crop)
                            violations_rows.append({
                                "vehicle_id": tid,
                                "violation_type": "overspeeding",
                                "speed_kmh": round(speed_kmh, 1),
                                "timestamp_sec": round(frame_time, 2),
                                "frame": frame_idx,
                                "snapshot": snap_name,
                            })
                    else:
                        color = (200, 200, 200)
                        label = f"ID:{tid}"

                    x1, y1, x2, y2 = map(int, box)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(
                        frame, label, (x1, y1 - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA
                    )

        # Draw reference lines
        cv2.line(frame, (0, line1_y), (width, line1_y), (255, 255, 0), 2)
        cv2.line(frame, (0, line2_y), (width, line2_y), (255, 255, 0), 2)
        cv2.putText(frame, "Line 1", (10, line1_y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        cv2.putText(frame, "Line 2", (10, line2_y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        cv2.putText(frame, f"Limit: {speed_limit_kmh} km/h", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        writer.write(frame)
        frame_idx += 1
        if verbose and frame_idx % 50 == 0:
            print(f"  Frame {frame_idx}/{total_frames}")

    cap.release()
    writer.release()

    # Write CSV
    csv_path = out_dir / config.OUTPUT_CSV_NAME
    csv_fields = ["vehicle_id", "violation_type", "speed_kmh", "timestamp_sec", "frame", "snapshot"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(violations_rows)

    elapsed = time.perf_counter() - t0
    if verbose:
        print(f"Done. Processed {frame_idx} frames in {elapsed:.1f}s")
        print(f"Output video: {out_video_path}")
        print(f"Violations: {len(violations_rows)} logged to {csv_path}")

    return {
        "output_video": str(out_video_path),
        "violations_csv": str(csv_path),
        "violations_count": len(violations_rows),
        "frames_processed": frame_idx,
    }
