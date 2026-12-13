ASCII_BRAILLE = " A1B'K2L@CIF/MSP\"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\\0Z7(_?W]#Y)="
BLANK = "\u2800"


def mask_to_char(mask: int) -> str:
    return chr(0x2800 + mask)


def mask_to_dots(mask: int):
    return [i + 1 for i in range(6) if mask & (1 << i)]


def dots_to_mask(dots) -> int:
    m = 0
    for n in dots:
        m |= 1 << (n - 1)
    return m


def brf_to_unicode_lines(text: str):
    """Convert BRF (Braille ASCII) to lines of Unicode Braille. Returns (lines, unknown_count)."""
    lines, unknown = [], 0
    for raw in text.replace("\r", "").replace("\f", "").split("\n"):
        out = []
        for ch in raw:
            idx = ASCII_BRAILLE.find(ch.upper())
            if idx < 0:
                unknown += 1
                idx = 0
            out.append(mask_to_char(idx))
        lines.append("".join(out))
    while lines and not lines[-1].strip(BLANK):
        lines.pop()
    return lines, unknown