import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .translation import (CAPITAL, DIGIT_MASKS, LETTER_MASKS, NUMBER,
                          masks_to_text, split_words)

try:
    from wordfreq import zipf_frequency
    HAS_WORDFREQ = True
except Exception:
    zipf_frequency = None
    HAS_WORDFREQ = False

CLARITY_MIN = 0.60             
CLARITY_MIN_VALID_WORD = 0.40  
MIN_ZIPF = 3.0                 
SUGGEST_MIN_ZIPF = 3.0       
MAX_OPTIONS = 3

_WORD = re.compile(r"[A-Za-z]+(?:['\-][A-Za-z]+)*")
_EDGE = re.compile(r"^[^A-Za-z0-9]+|[^A-Za-z0-9]+$")


@dataclass
class CheckResult:
    suggestions: List[dict] = field(default_factory=list)
    reports: Dict[Tuple[int, int], dict] = field(default_factory=dict)
    dictionary_available: bool = HAS_WORDFREQ


def _mark(cell, check: str, note: str):
    cell.status = "suspicious"
    if check not in cell.failed_checks:
        cell.failed_checks.append(check)
    cell.note = (cell.note + " " + note).strip()


def _clarity_problem(c, strict: bool = True) -> Optional[str]:
    """Strict: normal thresholds plus faint-mark check.
    Lenient (word already verified): hard floor only, faint marks ignored."""
    floor = CLARITY_MIN if strict else CLARITY_MIN_VALID_WORD
    reasons = []
    if c.confidence < floor:
        reasons.append(f"The dots are hard to see clearly (clarity {c.confidence:.2f}).")
    if strict and c.weak:
        reasons.append("A faint mark appears where a dot could be.")
    return " ".join(reasons) or None


def _core(text: str) -> str:
    return _EDGE.sub("", text)


def _word_problem(text: str, masks: List[int]) -> Optional[str]:
    if "\ufffd" in text:
        return "it contains a dot pattern that is not a Grade 1 letter, number or punctuation mark"

    for i, m in enumerate(masks):
        nxt = masks[i + 1] if i + 1 < len(masks) else None
        if m == CAPITAL and nxt not in LETTER_MASKS:
            return "a capital sign is not followed by a letter"
        if m == NUMBER and nxt not in DIGIT_MASKS:
            return "a number sign is not followed by a digit"

    core = _core(text)
    if HAS_WORDFREQ and _WORD.fullmatch(core):
        if zipf_frequency(core.lower(), "en") < MIN_ZIPF:
            return f"'{core}' is not a recognised English word"
    return None


def _is_verified_word(text: str, problem: Optional[str]) -> bool:
    """True only when the dictionary is available, the word passed Check 2,
    and it is made of letters (so numbers/punctuation-only tokens stay strict)."""
    return (
        problem is None
        and HAS_WORDFREQ
        and _WORD.fullmatch(_core(text)) is not None
    )


def _possible_words(word) -> List[Tuple[str, int]]:
    """One-dot changes that turn the word into a common English word."""
    if not HAS_WORDFREQ:
        return []
    masks = [c.mask for c in word]
    original = masks_to_text(masks).lower()
    best: Dict[str, Tuple[float, int]] = {}

    for ci, cell in enumerate(word):
        for bit in range(6):
            new = masks[:]
            new[ci] ^= 1 << bit
            if new[ci] == 0:
                continue
            text = masks_to_text(new)
            if text.lower() == original or _word_problem(text, new):
                continue
            core = _core(text)
            if not _WORD.fullmatch(core):
                continue
            score = zipf_frequency(core.lower(), "en")
            if score >= SUGGEST_MIN_ZIPF and (text not in best or score > best[text][0]):
                best[text] = (score, cell.id)

    ranked = sorted(best.items(), key=lambda kv: kv[1][0], reverse=True)
    return [(t, cid) for t, (_, cid) in ranked[:MAX_OPTIONS]]


def run_checks(lines) -> CheckResult:
    res = CheckResult()

    for li, line in enumerate(lines):
        for wi, word in enumerate(split_words(line)):
            masks = [c.mask for c in word]
            text = masks_to_text(masks)

            problem = _word_problem(text, masks)
            verified = _is_verified_word(text, problem)

            unclear = []
            for c in word:
                cp = _clarity_problem(c, strict=not verified)
                if cp:
                    _mark(c, "clarity", cp)
                    unclear.append(c.id)

            if problem:
                options = _possible_words(word)
                red_ids = {cid for _, cid in options} or {c.id for c in word}
                for c in word:
                    if c.id in red_ids:
                        _mark(c, "word", f"The word '{text}' looks suspicious: {problem}.")
                if options:
                    res.suggestions.append({
                        "line_index": li, "word_index": wi, "original": text,
                        "options": [t for t, _ in options],
                        "cell_ids": sorted(red_ids),
                    })

            res.reports[(li, wi)] = {"unclear_ids": unclear, "word_problem": problem}

    return res