import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import cv2
import numpy as np

from .braille import dots_to_mask
from .preprocessing import PreprocessResult

STRAY_DEV = 0.5        
WEAK_FILL = 0.5        
STRAY_CONF_CAP = 0.55  
DUP_CONF_CAP = 0.5    


@dataclass
class Dot:
    x: float
    y: float
    area: float
    fill: float


@dataclass
class RCell:
    id: int = 0
    line: int = 0
    k: int = 0
    mask: int = 0
    dots: List[int] = field(default_factory=list)
    bbox: Tuple[int, int, int, int] = (0, 0, 0, 0)
    confidence: float = 1.0
    status: str = "correct"
    failed_checks: List[str] = field(default_factory=list)
    note: str = ""
    weak: Dict[int, float] = field(default_factory=dict)
    stray: List[dict] = field(default_factory=list)
    dup: bool = False
    slot_pos: Dict[int, Tuple[float, float]] = field(default_factory=dict)


@dataclass
class Analysis:
    cells: List[RCell]
    lines: List[List[RCell]]
    spacing: float
    pitch: float
    dot_radius: float
    n_dots: int
    noise_dots: int


def _extract(binary) -> List[Dot]:
    n, _, stats, cents = cv2.connectedComponentsWithStats(
        binary,
        connectivity=8
    )

    raw = []

    for i in range(1, n):
        x, y, w, h, area = stats[i]

        if area < 5 or w < 2 or h < 2:
            continue

        ratio = w / float(h)
        fill = area / float(w * h)

        if not 0.35 <= ratio <= 2.8:
            continue

        if fill < 0.12:
            continue

        raw.append(
            Dot(
                float(cents[i][0]),
                float(cents[i][1]),
                float(area),
                float(fill)
            )
        )

    if len(raw) < 6:
        return raw

    areas = np.array([d.area for d in raw], dtype=float)
    median = float(np.median(areas))

    filtered = [
        d for d in raw
        if 0.20 * median <= d.area <= 4.0 * median
    ]

    return filtered if len(filtered) >= 6 else raw


def detect_dots(pre: PreprocessResult):
    g = pre.gray.astype(np.float32)
    s = max(2.0, min(g.shape[:2]) * 0.006)  # dot scale, tune on your data
    dog = cv2.GaussianBlur(g, (0, 0), s) - cv2.GaussianBlur(g, (0, 0), s * 1.6)

    best_dots, best_binary = [], np.zeros(g.shape[:2], np.uint8)

    margin = int(4 * s)  # ignore junk at the image edge

    for resp in (dog, -dog):  # bright side and shadow side of embossed dots
        mask = (resp > resp.mean() + 2.5 * resp.std()).astype(np.uint8) * 255

        mask[:margin, :] = 0
        mask[-margin:, :] = 0
        mask[:, :margin] = 0
        mask[:, -margin:] = 0

        dots = _extract(mask)

        if len(dots) > len(best_dots):
            best_dots, best_binary = dots, mask

    return best_dots, best_binary


def _nn(pts):
    out = np.empty(len(pts))

    for s in range(0, len(pts), 500):
        dd = np.linalg.norm(
            pts[s:s + 500, None, :] -
            pts[None, :, :],
            axis=2
        )

        dd[
            np.arange(dd.shape[0]),
            s + np.arange(dd.shape[0])
        ] = np.inf

        out[s:s + 500] = dd.min(axis=1)

    return out


def _group_lines(dots, d):
    ds = sorted(dots, key=lambda t: t.y)

    groups = [[ds[0]]]

    for dot in ds[1:]:
        if dot.y - groups[-1][-1].y > 1.5 * d:
            groups.append([dot])
        else:
            groups[-1].append(dot)

    return groups


def _grid_cost(x, ph, P, d):
    r = np.mod(x - ph, P)

    dist = np.minimum(
        np.minimum(r, np.abs(r - d)),
        P - r
    )

    return float(
        np.minimum(dist, 0.5 * d).mean()
    )


def _fit_pitch(xs, d):
    x0 = xs.min()
    x = xs - x0

    if len(x) > 2500:
        x = np.random.default_rng(0).choice(
            x,
            2500,
            replace=False
        )

    best = (1e9, 2.4 * d, 0.0)

    for P in np.arange(2.15 * d, 3.3 * d, 0.02 * d):
        for ph in np.arange(0, P, 0.05 * d):
            cost = _grid_cost(x, ph, P, d)

            if cost < best[0]:
                best = (cost, P, ph)

    return best[1], best[2] + x0


def _fit_phase(xs, P, d, center):
    best = (1e9, center)

    for ph in np.arange(
        center - 0.4 * d,
        center + 0.4 * d + 1e-9,
        0.03 * d
    ):
        cost = _grid_cost(xs, ph, P, d)

        if cost < best[0]:
            best = (cost, ph)

    return best[1]


def analyze(pre: PreprocessResult) -> Analysis:
    dots, binary = detect_dots(pre)

    if len(dots) < 6:
        raise ValueError(
            "No Braille dots could be grouped reliably. "
            "Try a closer image with the Braille page filling more of the frame."
        )

    pts = np.array(
        [[dot.x, dot.y] for dot in dots]
    )

    d = float(
        np.percentile(_nn(pts), 35)
    )

    med = float(
        np.median([dot.area for dot in dots])
    )

    r = math.sqrt(med / math.pi)

    if d < 1.5 * r:
        raise ValueError(
            "The Braille dot spacing could not be estimated reliably. "
            "Try a closer photograph with more visible dot separation."
        )

    P, gphase = _fit_pitch(
        pts[:, 0],
        d
    )

    H, W = binary.shape

    lines_out = []
    noise = 0

    for li, ld in enumerate(_group_lines(dots, d)):
        ymin = min(dot.y for dot in ld)

        y0 = float(
            np.mean([
                dot.y
                for dot in ld
                if dot.y < ymin + 0.5 * d
            ])
        )

        xs = np.array([dot.x for dot in ld])

        ph = (
            _fit_phase(xs, P, d, gphase)
            if len(ld) >= 8
            else gphase
        )

        buckets: Dict[int, list] = {}

        for dot in ld:
            kk = int(
                math.floor(
                    (dot.x - ph + (P - d) / 2) / P
                )
            )

            col = (
                1
                if (dot.x - ph - kk * P) > d / 2
                else 0
            )

            row = int(
                round((dot.y - y0) / d)
            )

            rr_ = min(max(row, 0), 2)

            ex = ph + kk * P + col * d
            ey = y0 + rr_ * d

            dev = math.hypot(
                (dot.x - ex) / d,
                (dot.y - ey) / d
            )

            stray = row < 0 or row > 2 or dev > STRAY_DEV

            buckets.setdefault(kk, []).append({
                "dot": dot,
                "num": rr_ + 1 + 3 * col,
                "dev": dev,
                "stray": stray
            })

        line_cells = []

        for k in sorted(buckets):
            items = buckets[k]

            good = [
                item for item in items
                if not item["stray"]
            ]

            strays = [
                item for item in items
                if item["stray"]
            ]

            if not good:
                noise += len(strays)
                continue

            by_num = {}
            dup = False

            for item in good:
                if item["num"] in by_num:
                    dup = True

                    if item["dev"] < by_num[item["num"]]["dev"]:
                        by_num[item["num"]] = item
                else:
                    by_num[item["num"]] = item

            nums = sorted(by_num)

            confs = []

            for item in by_num.values():
                pos = 1 - min(
                    1.0,
                    item["dev"] / STRAY_DEV
                )

                ratio = max(
                    item["dot"].area / med,
                    1e-3
                )

                size = 1 - min(
                    1.0,
                    abs(math.log(ratio)) / math.log(2.2)
                )

                confs.append(
                    0.6 * pos + 0.4 * size
                )

            conf = min(confs)

            if strays:
                conf = min(conf, STRAY_CONF_CAP)

            if dup:
                conf = min(conf, DUP_CONF_CAP)

            cx = ph + k * P

            slot_pos = {
                n: (
                    cx + ((n - 1) // 3) * d,
                    y0 + ((n - 1) % 3) * d
                )
                for n in range(1, 7)
            }

            weak = {}

            rr = max(
                2,
                int(0.6 * r)
            )

            for n in range(1, 7):
                if n in by_num:
                    continue

                ex, ey = slot_pos[n]

                x1 = int(max(0, ex - rr))
                x2 = int(min(W, ex + rr + 1))

                y1 = int(max(0, ey - rr))
                y2 = int(min(H, ey + rr + 1))

                if x2 > x1 and y2 > y1:
                    v = float(
                        binary[y1:y2, x1:x2].mean()
                    ) / 255.0

                    if v >= WEAK_FILL:
                        weak[n] = round(v, 2)

            bx = int(max(0, cx - 1.3 * r))
            by = int(max(0, y0 - 1.3 * r))

            bw = int(
                min(W - bx, d + 2.6 * r)
            )

            bh = int(
                min(H - by, 2 * d + 2.6 * r)
            )

            line_cells.append(
                RCell(
                    k=k,
                    mask=dots_to_mask(nums),
                    dots=nums,
                    bbox=(bx, by, bw, bh),
                    confidence=round(conf, 3),
                    weak=weak,
                    dup=dup,
                    stray=[
                        {
                            "normal":
                            0.55 <= item["dot"].area / med <= 1.8
                        }
                        for item in strays
                    ],
                    slot_pos=slot_pos
                )
            )

        if line_cells:
            lines_out.append(line_cells)

    cid = 0
    all_cells = []

    for i, line_cells in enumerate(lines_out):
        for cell in line_cells:
            cid += 1

            cell.id = cid
            cell.line = i

            all_cells.append(cell)

    if not all_cells:
        raise ValueError(
            "Dots were found but could not be grouped into Braille cells. "
            "The image may have irregular spacing or perspective distortion."
        )

    return Analysis(
        all_cells,
        lines_out,
        d,
        P,
        r,
        len(dots),
        noise
    )