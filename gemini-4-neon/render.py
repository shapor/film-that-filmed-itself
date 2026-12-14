#!/usr/bin/env python3
"""Multiprocessing recursive frame renderer and H.264 video encoder."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from build.layout import (
    PLAYER_START_FRAME,
    TimelineData,
    build_background,
    composite_player_reveal,
    prepare_timeline,
    render_ide_state,
)
from build.theme import FPS, H, TOTAL_FRAMES, W

# Per-worker globals initialized once per process
_BG: Image.Image | None = None
_TL: TimelineData | None = None
_THUMBS_DIR: Path | None = None
_BASE_PLAYER_IMG: Image.Image | None = None


def inner_frame_for(frame_idx: int, allow_recursion: bool) -> int:
    """Map outer player reveal frames (474..599) to inner video frame indices."""
    rel = max(0, frame_idx - PLAYER_START_FRAME)
    if not allow_recursion:
        # Pass 1 only references already-rendered build frames (0..473)
        span = TOTAL_FRAMES - 1 - PLAYER_START_FRAME
        return min(PLAYER_START_FRAME - 1, int((rel / max(1, span)) * (PLAYER_START_FRAME - 1)))

    # Recursive passes: play 0..474 fast, then dive into 474..596 (player inside player!)
    if rel < 74:
        return int((rel / 74.0) * PLAYER_START_FRAME)
    if rel < 110:
        t = (rel - 74) / 36.0
        return min(TOTAL_FRAMES - 4, PLAYER_START_FRAME + int(t * (TOTAL_FRAMES - 4 - PLAYER_START_FRAME)))
    return TOTAL_FRAMES - 4


def _init_worker(log_data: dict, root_str: str, thumbs_str: str) -> None:
    global _BG, _TL, _THUMBS_DIR, _BASE_PLAYER_IMG
    _BG = build_background()
    _TL = prepare_timeline(log_data, Path(root_str))
    _THUMBS_DIR = Path(thumbs_str)
    _BASE_PLAYER_IMG = render_ide_state(PLAYER_START_FRAME, _TL, _BG)


def _render_build_frame(frame_idx: int) -> tuple[int, bytes]:
    assert _BG is not None and _TL is not None and _THUMBS_DIR is not None
    img = render_ide_state(frame_idx, _TL, _BG)
    thumb = img.resize((720, 1280), Image.Resampling.BILINEAR)
    thumb.save(_THUMBS_DIR / f"f_{frame_idx:04d}.jpg", "JPEG", quality=90)
    return frame_idx, img.tobytes()


def _render_player_thumb(args: tuple[int, bool, int]) -> int:
    frame_idx, allow_rec, depth = args
    assert _BASE_PLAYER_IMG is not None and _THUMBS_DIR is not None
    inner_idx = inner_frame_for(frame_idx, allow_rec)
    inner_img = Image.open(_THUMBS_DIR / f"f_{inner_idx:04d}.jpg").convert("RGB")
    out = composite_player_reveal(_BASE_PLAYER_IMG, frame_idx, inner_img, inner_idx, depth)
    thumb = out.resize((720, 1280), Image.Resampling.BILINEAR)
    thumb.save(_THUMBS_DIR / f"next_{frame_idx:04d}.jpg", "JPEG", quality=92)
    return frame_idx


def _render_player_final(args: tuple[int, int]) -> tuple[int, bytes]:
    frame_idx, depth = args
    assert _BASE_PLAYER_IMG is not None and _THUMBS_DIR is not None
    inner_idx = inner_frame_for(frame_idx, True)
    inner_img = Image.open(_THUMBS_DIR / f"f_{inner_idx:04d}.jpg").convert("RGB")
    out = composite_player_reveal(_BASE_PLAYER_IMG, frame_idx, inner_img, inner_idx, depth)
    return frame_idx, out.tobytes()


def promote_thumbs(thumbs_dir: Path) -> None:
    for p in thumbs_dir.glob("next_*.jpg"):
        target = thumbs_dir / p.name.replace("next_", "f_")
        p.replace(target)


def render_video(out_mp4: Path, poster_png: Path, bitrate: str, workers: int) -> None:
    t0 = time.monotonic()
    log_path = ROOT_DIR / "build/session_log.json"
    log_data = json.loads(log_path.read_text(encoding="utf-8"))

    thumbs_dir = ROOT_DIR / "build/.thumbs"
    if thumbs_dir.exists():
        shutil.rmtree(thumbs_dir)
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libopenh264", "-b:v", bitrate,
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        with Pool(
            processes=workers,
            initializer=_init_worker,
            initargs=(log_data, str(ROOT_DIR), str(thumbs_dir)),
        ) as pool:
            # Stage 1: render and stream build frames 0..473
            for idx, raw in pool.imap(_render_build_frame, range(PLAYER_START_FRAME), chunksize=4):
                proc.stdin.write(raw)
            t1 = time.monotonic()
            print(f"stage 1 (build frames 0..{PLAYER_START_FRAME - 1}): {t1 - t0:.2f}s")

            # Stage 2: 2 recursive Droste thumbnail passes for player frames 474..599
            player_range = list(range(PLAYER_START_FRAME, TOTAL_FRAMES))
            list(pool.imap_unordered(_render_player_thumb, [(i, False, 1) for i in player_range], chunksize=4))
            promote_thumbs(thumbs_dir)
            list(pool.imap_unordered(_render_player_thumb, [(i, True, 2) for i in player_range], chunksize=4))
            promote_thumbs(thumbs_dir)
            t2 = time.monotonic()
            print(f"stage 2 (recursive passes x2): {t2 - t1:.2f}s")

            # Stage 3: final full-res 3-level recursive player frames 474..599
            poster_frame_idx = 582
            for idx, raw in pool.imap(_render_player_final, [(i, 3) for i in player_range], chunksize=4):
                proc.stdin.write(raw)
                if idx == poster_frame_idx:
                    Image.frombytes("RGB", (W, H), raw).save(poster_png, "PNG")
            t3 = time.monotonic()
            print(f"stage 3 (final 3x recursive player): {t3 - t2:.2f}s")
    finally:
        proc.stdin.close()
        rc = proc.wait()
        shutil.rmtree(thumbs_dir, ignore_errors=True)

    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {rc}")

    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"encoded {out_mp4.name}: {size_mb:.2f} MB in {time.monotonic() - t0:.2f}s")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render self-filming timelapse video")
    parser.add_argument("--out", default="build/video.mp4")
    parser.add_argument("--poster", default="build/poster.png")
    parser.add_argument("--bitrate", default="2.6M")
    parser.add_argument("--workers", type=int, default=min(16, os.cpu_count() or 4))
    args = parser.parse_args()
    render_video(ROOT_DIR / args.out, ROOT_DIR / args.poster, args.bitrate, args.workers)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
