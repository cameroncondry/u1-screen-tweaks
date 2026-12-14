"""Give the stock U1 message strip its full width, including when dimmed."""

from bisect import bisect_left

from filament import Filament
from framebuffer import BYTES_PER_PIXEL, ROW_STRIDE, SCREEN_HEIGHT, Screen

MESSAGE_TOP = 295
MESSAGE_START = MESSAGE_TOP * ROW_STRIDE
# The strand never reaches the rightmost column. Its background is black when
# clear and uniformly gray during a message. Ignore the native alpha byte.
PROBES = tuple(
    (row + 1) * ROW_STRIDE - BYTES_PER_PIXEL
    for row in (MESSAGE_TOP, (MESSAGE_TOP + SCREEN_HEIGHT) // 2, SCREEN_HEIGHT - 1)
)


def message_visible(screen: Screen) -> bool:
    samples = [screen[start : start + 3] for start in PROBES]
    for color in samples:
        if color[0] and color[0] == color[1] == color[2] and samples.count(color) > 1:
            return True
    return False


def visible_frame(
    screen: Screen, strand: Filament, pixels: list[bytes]
) -> tuple[bool, list[tuple[int, int]], list[bytes]]:
    spans = strand.spans
    # Keep the badge before the removable tail so the painter can retain every
    # unaffected span across a message transition.
    badge_start = len(strand.lengths)
    cutoff = bisect_left(spans, (MESSAGE_START, MESSAGE_START), hi=badge_start)
    kept = spans[:cutoff] + spans[badge_start:]
    paint = pixels[:cutoff] + pixels[badge_start:]
    if message_visible(screen):
        return True, kept, paint
    kept.extend(spans[cutoff:badge_start])
    # The strand's fourth byte is zero until composition. Reserve the two
    # measured stock grays here so even crash recovery recognizes a takeover.
    # Other exact RGB collisions with native drawing remain ambiguous.
    for line in pixels[cutoff:badge_start]:
        paint.append(
            line.replace(b"\x08" * 3, b"\x09\x08\x08").replace(b"\x0e" * 3, b"\x0f\x0e\x0e")
        )
    return False, kept, paint
