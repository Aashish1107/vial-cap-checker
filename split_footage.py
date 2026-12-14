"""Cut a recorded station dashboard video (the Isaac Sim twin's three cameras tiled in one 1920x1080 frame) into one
lossless video per camera for capture.py, with the dashboard's drawings painted out:

python split_footage.py station_cycle_3cam.mp4 footage/station_cycle      # -> footage/station_cycle_{top,side,diag}.avi
python capture.py --top footage/station_cycle_top.avi --side footage/station_cycle_side.avi --diag footage/station_cycle_diag.avi --settle 0.25

The dashboard freezes each AFTER frame with a green (good) or red (defect) circle and label around the new slot.
capture.py's checks would take those for part of the scene, so every strong green or red pixel is inpainted away.
The tray's red clamp knobs go too, the same way in every frame, so they never show up as a change.
The dark box behind each top / 45-deg label stays: by colour it can't be told apart from the dark scene.
"""
import argparse

import cv2
import numpy as np

TILES = {"top": (12, 114, 636, 582), "side": (648, 172, 1272, 522), "diag": (1284, 172, 1908, 522)}  # x0 y0 x1 y1
LEAD_IN = 1.0  # s of the first frame before the footage: the dashboard starts mid-move, the trigger needs a still tray


def paint_out(img):
    """img with its drawn green / red strokes inpainted. Caps (yellow) and the arm (orange) are far from both rules."""
    b, g, r = (img[..., i].astype(np.int16) for i in range(3))
    drawn = ((g - np.maximum(r, b) > 40) | (r - np.maximum(g, b) > 70)).astype(np.uint8)
    return cv2.inpaint(img, cv2.dilate(drawn, np.ones((5, 5), np.uint8)), 3, cv2.INPAINT_TELEA)  # + anti-aliased edges


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="the dashboard recording")
    ap.add_argument("out", help="output prefix: writes <out>_top.avi, <out>_side.avi, <out>_diag.avi")
    args = ap.parse_args()
    cap = cv2.VideoCapture(args.video)
    fps, writers, n = cap.get(cv2.CAP_PROP_FPS), None, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        tiles = {cam: paint_out(frame[y0:y1, x0:x1]) for cam, (x0, y0, x1, y1) in TILES.items()}
        if writers is None:
            writers = {cam: cv2.VideoWriter(f"{args.out}_{cam}.avi", cv2.VideoWriter_fourcc(*"FFV1"), fps,
                                            im.shape[1::-1]) for cam, im in tiles.items()}
        for cam, im in tiles.items():
            for _ in range(1 + round(LEAD_IN * fps) if n == 0 else 1):
                writers[cam].write(im)
        n += 1
    if writers is None:
        raise SystemExit(f"can't read video {args.video}")
    for w in writers.values():
        w.release()
    print(f"{n} frames ({fps:g} fps) + {LEAD_IN:g} s lead-in -> {args.out}_{{top,side,diag}}.avi")


if __name__ == "__main__":
    main()
