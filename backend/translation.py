from typing import Dict, List, Optional, Tuple

from .braille import dots_to_mask, mask_to_char

ENGINE_LABEL = "Built-in Grade 1 (uncontracted) translator"

CAPITAL = 32   # dot 6
NUMBER = 60    # dots 3-4-5-6

_L = {
    "a": [1], "b": [1, 2], "c": [1, 4],
    "d": [1, 4, 5], "e": [1, 5], "f": [1, 2, 4],
    "g": [1, 2, 4, 5], "h": [1, 2, 5],
    "i": [2, 4], "j": [2, 4, 5], "k": [1, 3],
    "l": [1, 2, 3], "m": [1, 3, 4],
    "n": [1, 3, 4, 5], "o": [1, 3, 5],
    "p": [1, 2, 3, 4], "q": [1, 2, 3, 4, 5],
    "r": [1, 2, 3, 5], "s": [2, 3, 4],
    "t": [2, 3, 4, 5], "u": [1, 3, 6],
    "v": [1, 2, 3, 6], "w": [2, 4, 5, 6],
    "x": [1, 3, 4, 6], "y": [1, 3, 4, 5, 6],
    "z": [1, 3, 5, 6],
}

_LETTER = {dots_to_mask(v): k for k, v in _L.items()}
_DIGIT = {dots_to_mask(_L[c]): str((i + 1) % 10) for i, c in enumerate("abcdefghij")}
_PUNCT = {2: ",", 6: ";", 18: ":", 50: ".", 22: "!", 38: "?", 36: "-", 4: "'"}

LETTER_MASKS = set(_LETTER)
DIGIT_MASKS = set(_DIGIT)


def grade1(b: str) -> str:
    """Unicode braille string -> text. Unknown patterns become U+FFFD."""
    out, cap, num = [], False, False
    for ch in b:
        m = ord(ch) - 0x2800
        if m == 0:
            out.append(" ")
            cap = num = False
        elif m == CAPITAL:
            cap = True
        elif m == NUMBER:
            num = True
        elif num and m in _DIGIT:
            out.append(_DIGIT[m])
        else:
            num = False
            if m in _LETTER:
                c = _LETTER[m]
                out.append(c.upper() if cap else c)
                cap = False
            elif m in _PUNCT:
                out.append(_PUNCT[m])
            else:
                out.append("\ufffd")
    return "".join(out)


def masks_to_text(masks) -> str:
    return grade1("".join(mask_to_char(m) for m in masks))


def split_words(line):
    """Cells on one line -> words (a gap of one empty cell slot starts a new word)."""
    words, current, previous = [], [], None
    for cell in line:
        if previous is not None and cell.k - previous > 1:
            words.append(current)
            current = []
        current.append(cell)
        previous = cell.k
    if current:
        words.append(current)
    return words


def translate_document(lines, reports: Optional[Dict[Tuple[int, int], dict]] = None) -> dict:
    """reports[(line, word)] comes from checks.run_checks and is used for the trace."""
    reports = reports or {}
    out_lines, segments, trace = [], [], []

    for li, line in enumerate(lines):
        words = split_words(line)
        line_words = []

        for wi, word in enumerate(words):
            braille = "".join(mask_to_char(c.mask) for c in word)
            text = grade1(braille)
            red = any(c.status == "suspicious" for c in word)
            flag = "suspicious" if red else "ok"
            conf = round(min(c.confidence for c in word), 3)
            rep = reports.get(
                (li, wi), {"unclear_ids": [], "word_problem": None})

            indicators = []
            for c in word:
                if c.mask == CAPITAL:
                    indicators.append(f"capital sign at cell #{c.id}")
                elif c.mask == NUMBER:
                    indicators.append(f"number sign at cell #{c.id}")

            steps = [
                "Detected cells " + ", ".join(f"#{c.id}" for c in word)
                + " with dot patterns: "
                + " | ".join("-".join(map(str, c.dots)) for c in word),
                f"Converted each dot pattern to a Unicode Braille character: {braille}",
            ]
            if indicators:
                steps.append("Signs found: " + "; ".join(indicators))
            steps.append(f"Translated as Grade 1 (uncontracted) braille: '{text}'")

            if rep["unclear_ids"]:
                steps.append("Check 1 (cell clarity): not passed for cell(s) "
                             + ", ".join(f"#{i}" for i in rep["unclear_ids"]))
            else:
                steps.append("Check 1 (cell clarity): passed")

            if rep["word_problem"]:
                steps.append(f"Check 2 (word and rule validity): not passed - {rep['word_problem']}")
            else:
                steps.append("Check 2 (word and rule validity): passed")

            steps.append(f"Result: {'red (suspicious, needs checking)' if red else 'green (passed our checks)'}"
                         f"; lowest cell clarity {conf:.2f}")

            trace.append({
                "line": li, "word_index": wi,
                "cell_ids": [c.id for c in word],
                "braille": braille, "text": text,
                "confidence": conf, "flag": flag,
                "steps": [f"{i + 1}. {s}" for i, s in enumerate(steps)],
            })

            if wi > 0:
                segments.append({"text": " ", "flag": "ok"})
            segments.append({"text": text, "flag": flag})
            line_words.append(text)

        out_lines.append(" ".join(line_words))
        if li < len(lines) - 1:
            segments.append({"text": "\n", "flag": "ok"})

    return {"text": "\n".join(out_lines), "segments": segments,
            "trace": trace, "engine": ENGINE_LABEL}