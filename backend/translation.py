from typing import Dict, List, Optional, Tuple

from .braille import dots_to_mask, mask_to_char

ENGINE_LABEL = "Built-in Grade 1 (uncontracted) translator"

CAPITAL = 32   # dot 6
NUMBER = 60    # dots 3-4-5-6
GRADE1_INDICATOR = 48  # dots 5-6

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

# One-cell punctuation (dot 2-3-6 is handled separately: quote or question mark)
_PUNCT = {
    2: ",", 6: ";", 18: ":", 50: ".", 22: "!",
    36: "-", 4: "'", 52: "\u201d",
}
QUOTE_OR_QUESTION = 38  # dots 2-3-6

# Two- and three-cell punctuation, longest first
_SEQ = [
    ((50, 50, 50), "..."),
    ((16, 32, 36), "\u2014"),   # long dash
    ((32, 36), "\u2013"),       # dash
    ((16, 35), "("),
    ((16, 28), ")"),
    ((40, 35), "["),
    ((40, 28), "]"),
    ((56, 12), "/"),
    ((32, 38), "\u2018"),       # opening single quote
    ((32, 52), "\u2019"),       # closing single quote
]

LETTER_MASKS = set(_LETTER)
DIGIT_MASKS = set(_DIGIT)

# Alphabet order used to detect letters that are printed one by one
_EN = "abcdefghijklmnopqrstuvwxyz"
_FR = "abcdefghijklmnopqrstuvxyzw"
_NEXT = {}
for _order in (_EN, _FR):
    for _i in range(len(_order) - 1):
        _NEXT.setdefault(_order[_i], set()).add(_order[_i + 1])


def translate_masks(masks) -> Tuple[str, Optional[str]]:
    """Dot masks -> (text, problem). problem is a short reason or None."""
    out: List[str] = []
    problem: Optional[str] = None
    cap = capword = num = False
    i, n = 0, len(masks)

    while i < n:
        m = masks[i]

        if m == 0:
            out.append(" ")
            cap = capword = num = False
            i += 1
            continue

        seq_hit = False
        for seq, ch in _SEQ:
            if tuple(masks[i:i + len(seq)]) == seq:
                out.append(ch)
                i += len(seq)
                cap = capword = num = False
                seq_hit = True
                break
        if seq_hit:
            continue

        if m == CAPITAL:
            if (i + 2 < n and masks[i + 1] == CAPITAL
                    and masks[i + 2] in _LETTER):
                capword = True
                i += 2
            elif i + 1 < n and masks[i + 1] in _LETTER:
                cap = True
                i += 1
            else:
                problem = problem or "a capital sign is not followed by a letter"
                i += 1
            num = False
            continue

        if m == NUMBER:
            if i + 1 < n and masks[i + 1] in _DIGIT:
                num = True
            else:
                problem = problem or "a number sign is not followed by a digit"
            i += 1
            continue

        if m == GRADE1_INDICATOR and i + 1 < n and masks[i + 1] in _LETTER:
            num = False
            i += 1
            continue

        if num and m in _DIGIT:
            out.append(_DIGIT[m])
            i += 1
            continue

        if num and m in (50, 2) and i + 1 < n and masks[i + 1] in _DIGIT:
            out.append("." if m == 50 else ",")
            i += 1
            continue

        num = False

        if m in _LETTER:
            c = _LETTER[m]
            out.append(c.upper() if (cap or capword) else c)
            cap = False
        elif m == QUOTE_OR_QUESTION:
            opening = not out or out[-1] in " ([\u201c\u2018"
            out.append("\u201c" if opening else "?")
            capword = False
        elif m in _PUNCT:
            out.append(_PUNCT[m])
            capword = False
        else:
            out.append("\ufffd")
            problem = problem or (
                "it contains a dot pattern that is not a Grade 1 letter, "
                "number or punctuation mark"
            )
            capword = False
        i += 1

    return "".join(out), problem


def grade1(b: str) -> str:
    """Unicode braille string -> text. Unknown patterns become U+FFFD."""
    return translate_masks([ord(ch) - 0x2800 for ch in b])[0]


def masks_to_text(masks) -> str:
    return translate_masks(list(masks))[0]


def _gap_split(line):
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


def _is_letter_by_letter(run) -> bool:
    """True when a run with no gaps is really separate letters in alphabet
    order (e.g. a chart printed a b c d ... with equal spacing)."""
    if len(run) < 4:
        return False
    letters = [_LETTER.get(c.mask) for c in run]
    pairs = list(zip(letters, letters[1:]))
    hits = sum(
        1 for a, b in pairs
        if a and b and b in _NEXT.get(a, ())
    )
    return hits >= 3 and hits >= 0.6 * len(pairs)


def _spread(run):
    """Split an unspaced run into one token per letter. Capital and number
    signs stay attached to the cell that follows them."""
    tokens, pending = [], []
    for c in run:
        if c.mask in (CAPITAL, NUMBER):
            pending.append(c)
            continue
        tokens.append(pending + [c])
        pending = []
    if pending:
        tokens.append(pending)
    return tokens


def split_words(line):
    """Cells on one line -> words. A gap of one empty cell slot starts a new
    word. Letters printed one by one (alphabet charts) become separate words."""
    out = []
    for run in _gap_split(line):
        if _is_letter_by_letter(run):
            out.extend(_spread(run))
        else:
            out.append(run)
    return out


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