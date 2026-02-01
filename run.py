#!/usr/bin/env python3
"""
CLI entry point for the AI Traffic Violation Detection System.
Usage:
  python run.py path/to/video.mp4
  python run.py path/to/video.mp4 --speed-limit 60 --output-dir ./output
"""

import argparse
import sys
from pathlib import Path

from detector import run_detection


def main():
    parser = argparse.ArgumentParser(
        description="AI Traffic Violation Detection: detect vehicles, track, estimate speed, flag overspeeding."
    )
    parser.add_argument(
        "video",
        type=str,
        help="Path to input video file (e.g. traffic.mp4)",
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default=None,
        help="Directory for output video and CSV (default: same as input video)",
    )
    parser.add_argument(
        "--speed-limit",
        type=float,
        default=None,
        help=f"Speed limit in km/h (default: from config, e.g. 50)",
    )
    parser.add_argument(
        "--line1",
        type=float,
        default=None,
        help="Line 1 Y ratio 0–1 (default: from config)",
    )
    parser.add_argument(
        "--line2",
        type=float,
        default=None,
        help="Line 2 Y ratio 0–1 (default: from config)",
    )
    parser.add_argument(
        "--distance",
        type=float,
        default=None,
        help="Distance between lines in meters (default: from config)",
    )
    parser.add_argument(
        "--no-snapshots",
        action="store_true",
        help="Do not save violation crop images",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Less console output",
    )
    args = parser.parse_args()

    video_path = Path(args.video)
    if not video_path.is_file():
        print(f"Error: Video file not found: {video_path}", file=sys.stderr)
        sys.exit(1)

    try:
        result = run_detection(
            video_path=str(video_path),
            output_dir=args.output_dir,
            speed_limit_kmh=args.speed_limit,
            line1_ratio=args.line1,
            line2_ratio=args.line2,
            distance_meters=args.distance,
            save_snapshots=not args.no_snapshots,
            verbose=not args.quiet,
        )
        if args.quiet:
            print(result["output_video"], result["violations_count"])
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
