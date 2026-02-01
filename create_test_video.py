"""
Create a short test video (random moving rectangles) to try the pipeline
when you don't have a real traffic video. Not for real speed calibration.
"""
import cv2
import numpy as np
from pathlib import Path

out_path = Path(__file__).parent / "test_traffic_sample.mp4"
w, h, fps = 640, 480, 25
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
writer = cv2.VideoWriter(str(out_path), fourcc, fps, (w, h))

# Simulate a few "vehicles" moving down (increasing y)
np.random.seed(42)
n_objects = 4
duration_sec = 5
total_frames = fps * duration_sec

# Each: (start_x, start_y, width, height, velocity_y pixels per frame)
objects = [
    (100 + i * 120, 0, 80, 50, 4 + i) for i in range(n_objects)
]

for frame_idx in range(total_frames):
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    frame[:] = (40, 40, 40)
    for i, (x, y, bw, bh, vy) in enumerate(objects):
        cy = int(y + frame_idx * vy) % (h + 100) - 50
        if 0 <= cy < h:
            cv2.rectangle(frame, (x, cy), (x + bw, cy + bh), (0, 200, 0), 2)
    writer.write(frame)

writer.release()
print(f"Created {out_path} ({duration_sec}s, {w}x{h})")
print("Run: python run.py test_traffic_sample.mp4")
