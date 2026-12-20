"""Check character coverage and small-cap metrics in the built fonts.

Usage: uv run scripts/coverage.py FONT...
"""

import sys

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

ADDED = (
    "ʾʿʹʺʔʕʼʻ"  # Modifier letters and glottal stops
    "ḌḍḤḥḲḳṢṣṬṭẒẓḆḇḎḏḴḵṮṯẖḪḫ̱̮"  # Letters and marks below
    "⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉"
    "   ⁠"  # Thin, hair, and narrow no-break spaces; word joiner
    "′″⋯"
)


def check_small_caps(font):
    cmap = font.getBestCmap()
    digits = [cmap[ord(c)] + ".sc" for c in "0123456789"]
    for weight in range(100, 901, 50):
        glyphs = font.getGlyphSet(location={"wght": weight})

        def measure(name):
            pen = RecordingPen()
            glyphs[name].draw(pen)
            points = [pt for _, pts in pen.value for pt in pts]
            left, inner, _, right = sorted(x for x, y in points if y == 0)
            return max(y for x, y in points), inner - left, left, glyphs[name].width - right

        height, _, left, right = measure("H")
        _, stem, _, _ = measure("n")
        # Allow for rounding outline points and advances to whole font units.
        for metric, actual, expected in zip(
            ("height", "stem", "left bearing", "right bearing"),
            measure("H.sc"), (0.8 * height, stem, left, right),
        ):
            if abs(actual - expected) > 1:
                yield f"wght={weight}: H.sc {metric} {actual:g}, expected {expected:g}"
        if abs(glyphs["IJ.sc"].width - glyphs["I.sc"].width - glyphs["J.sc"].width) > 1:
            yield f"wght={weight}: IJ.sc advance differs from I.sc and J.sc together"
        if len({glyphs[name].width for name in digits}) != 1:
            yield f"wght={weight}: unequal tabular small-cap advances"


def main(paths):
    ok = True
    for path in paths:
        font = TTFont(path)
        cmap = font.getBestCmap()
        if missing := [f"U+{ord(c):04X}" for c in ADDED if ord(c) not in cmap]:
            print(f"{path}: missing {' '.join(missing)}")
            ok = False
        for error in check_small_caps(font):
            print(f"{path}: {error}")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
