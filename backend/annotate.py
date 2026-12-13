
import base64

import cv2
import numpy as np

COLORS = {"correct": (60, 160, 40), "suspicious": (40, 40, 220)}  # BGR
MAX_SIDE = 2000


def annotate(img, cells, scale) -> str:
    """Draws boxes on a COPY of the original image, adds a legend band, returns base64 JPEG."""
    H, W = img.shape[:2]
    f = min(1.0, MAX_SIDE / max(H, W))
    out = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img.copy()
    H, W = out.shape[:2]
    k = f / scale
    t = max(2, int(round(W / 500)))

    for c in cells:
        x, y, w, h = [v * k for v in c.bbox]
        cv2.rectangle(out, (int(x), int(y)), (int(x + w), int(y + h)), COLORS[c.status], t)

    band = max(56, int(W * 0.07))
    fs, th = band / 80.0, max(1, int(band / 40))
    canvas = np.full((H + band, W, 3), 255, np.uint8)
    canvas[band:] = out
    x = int(band * 0.3)

    for label, key in [("Green: passed checks", "correct"), ("Red: suspicious", "suspicious")]:
        cv2.rectangle(canvas, (x, int(band * 0.25)), (x + int(band * 0.5), int(band * 0.75)), COLORS[key], -1)
        x += int(band * 0.65)
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, fs, th)
        cv2.putText(canvas, label, (x, int(band * 0.62)), cv2.FONT_HERSHEY_SIMPLEX, fs,
                    (40, 40, 40), th, cv2.LINE_AA)
        x += tw + int(band * 0.6)

    ok, buf = cv2.imencode(".jpg", canvas, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return base64.b64encode(buf.tobytes()).decode()
