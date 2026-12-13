
import time

from .annotate import annotate
from .braille import brf_to_unicode_lines, mask_to_char, mask_to_dots
from .checks import run_checks
from .detection import RCell, analyze
from .errors import HTTPException
from .preprocessing import preprocess
from .schemas import Cell, Position, ProcessResponse
from .translation import translate_document


def _counts(cells):
    red = sum(
        c.status == "suspicious"
        for c in cells
    )

    return len(cells) - red, red


def _dictionary_warning(checks):
    if checks.dictionary_available:
        return []

    return [
        "The English word check is unavailable because the wordfreq package "
        "is not installed. Only cell clarity and basic Braille rules were applied. "
        "Install it with: pip install wordfreq"
    ]


def run_image_pipeline(img):
    t0 = time.perf_counter()

    pre = preprocess(img)

    warnings = list(pre.quality.warnings)

    if not pre.quality.is_acceptable:
        warnings.append(
            "The image quality is outside the recommended range. "
            "The system continued processing, but some cells may require "
            "manual verification."
        )

    try:
        an = analyze(pre)

    except ValueError as e:
        raise HTTPException(422, str(e))

    cells = an.cells

    if an.noise_dots:
        warnings.append(
            f"{an.noise_dots} isolated marks outside the detected Braille "
            "grid were ignored."
        )

    checks = run_checks(an.lines)

    warnings += _dictionary_warning(checks)

    tr = translate_document(
        an.lines,
        checks.reports
    )

    green, red = _counts(cells)

    scale = pre.scale

    schema_cells = []

    for c in cells:
        schema_cells.append(
            Cell(
                cell_id=c.id,
                line_index=c.line,
                position=Position(
                    x=int(c.bbox[0] / scale),
                    y=int(c.bbox[1] / scale),
                    width=int(c.bbox[2] / scale),
                    height=int(c.bbox[3] / scale)
                ),
                dots=c.dots,
                braille=mask_to_char(c.mask),
                status=c.status,
                confidence=c.confidence,
                failed_checks=c.failed_checks,
                note=c.note
            )
        )

    summary = (
        f"{len(cells)} Braille cells detected across "
        f"{len(an.lines)} line(s). "
        f"{green} cells passed the available checks and "
        f"{red} cells were marked for review. "
        "A suspicious cell is not necessarily an incorrect cell."
    )

    return ProcessResponse(
        success=True,
        input_kind="image",
        translated_text=tr["text"],
        segments=tr["segments"],
        total_cells=len(cells),
        green_cells=green,
        red_cells=red,
        processing_time=round(
            time.perf_counter() - t0,
            3
        ),
        cells=schema_cells,
        trace=tr["trace"],
        suggestions=checks.suggestions,
        annotated_image=annotate(
            img,
            cells,
            scale
        ),
        summary=summary,
        translator=tr["engine"],
        warnings=warnings
    )


def run_brf_pipeline(text: str):
    t0 = time.perf_counter()

    lines, unknown = brf_to_unicode_lines(text)

    if not lines:
        raise HTTPException(
            422,
            "The BRF file contains no Braille content."
        )

    rows = []
    cell_id = 0

    for line_index, line in enumerate(lines):
        row = []

        for k, ch in enumerate(line):
            mask = ord(ch) - 0x2800

            if mask == 0:
                continue

            cell_id += 1

            row.append(
                RCell(
                    id=cell_id,
                    line=line_index,
                    k=k,
                    mask=mask,
                    dots=mask_to_dots(mask)
                )
            )

        rows.append(row)

    checks = run_checks(rows)

    tr = translate_document(
        rows,
        checks.reports
    )

    green, red = _counts(
        [
            cell
            for row in rows
            for cell in row
        ]
    )

    warnings = _dictionary_warning(checks)

    if unknown:
        warnings.append(
            f"{unknown} unrecognized character(s) were treated as blank cells."
        )

    return ProcessResponse(
        success=True,
        input_kind="brf",
        translated_text=tr["text"],
        segments=tr["segments"],
        total_cells=cell_id,
        green_cells=green,
        red_cells=red,
        processing_time=round(
            time.perf_counter() - t0,
            3
        ),
        trace=tr["trace"],
        suggestions=checks.suggestions,
        summary=(
            f"Digital BRF document containing {cell_id} cells. "
            f"{red} cell(s) were marked for review. "
            "Visual cell-clarity checking applies only to image documents."
        ),
        translator=tr["engine"],
        warnings=warnings
    )
