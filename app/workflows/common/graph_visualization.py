import struct
import zlib
from pathlib import Path

from app.core.config import Settings, get_settings

VALID_WORKFLOW_NAMES = {"requirements", "planning", "codegen"}

WORKFLOW_STEPS = {
    "requirements": [
        "START",
        "LOAD DOCUMENTS",
        "EXTRACT REQUIREMENTS",
        "SELF CRITIQUE GAP ANALYSIS",
        "CLARIFY OR RENDER",
        "RENDER REQUIREMENTS ARTIFACTS",
        "APPROVAL INTERRUPT",
        "END",
    ],
    "planning": [
        "START",
        "LOAD APPROVED REQUIREMENTS",
        "COMPLEXITY ROUTER",
        "PATTERN SELECTOR",
        "RESEARCHER SUBGRAPH",
        "ARCHITECT",
        "PLANNER",
        "CRITIC LOOP",
        "PERSIST PLAN",
        "APPROVAL INTERRUPT",
        "END",
    ],
    "codegen": [
        "START",
        "LOAD APPROVED PLAN",
        "DYNAMIC TASK SUBGRAPH",
        "DEVELOPER",
        "PARALLEL REVIEWERS",
        "BUNDLE WORKSPACE",
        "FINAL APPROVAL INTERRUPT",
        "END",
    ],
}

# Compact 5x7 bitmap font for visible dependency-free PNG rendering.
FONT = {
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}

Color = tuple[int, int, int]


def graph_cache_dir(settings: Settings | None = None) -> Path:
    _ = settings or get_settings()
    directory = Path("generated/graph_png_cache")
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def cached_graph_png_path(workflow_name: str, settings: Settings | None = None) -> Path:
    if workflow_name not in VALID_WORKFLOW_NAMES:
        raise ValueError(f"Unknown workflow graph: {workflow_name}")
    return graph_cache_dir(settings) / f"{workflow_name}_graph.png"


def render_graph_png(workflow_name: str, compiled_graph=None) -> Path:
    """Render and cache workflow graph PNG.

    If a compiled LangGraph graph is supplied, the real Mermaid PNG is used.
    Otherwise we generate a visible dependency-free PNG diagram so the endpoint
    never returns a blank 1x1 placeholder.
    """
    path = cached_graph_png_path(workflow_name)
    if compiled_graph is not None:
        png_bytes = compiled_graph.get_graph().draw_mermaid_png()
    else:
        png_bytes = _render_static_workflow_png(workflow_name)
    path.write_bytes(png_bytes)
    return path


def _render_static_workflow_png(workflow_name: str) -> bytes:
    steps = WORKFLOW_STEPS[workflow_name]
    width = 1200
    box_w = 430
    box_h = 58
    gap = 26
    top = 95
    height = max(720, top + len(steps) * (box_h + gap) + 60)
    canvas = _new_canvas(width, height, (248, 250, 252))

    _draw_text(canvas, 40, 30, f"{workflow_name.upper()} WORKFLOW", scale=4, color=(15, 23, 42))
    _draw_text(canvas, 42, 68, "AI AGENT FACTORY", scale=2, color=(71, 85, 105))

    center_x = width // 2
    x = center_x - box_w // 2
    y = top
    previous_center = None
    for index, step in enumerate(steps):
        fill = (219, 234, 254) if index not in {0, len(steps) - 1} else (220, 252, 231)
        outline = (37, 99, 235) if index not in {0, len(steps) - 1} else (22, 163, 74)
        _draw_rect(canvas, x, y, box_w, box_h, fill=fill, outline=outline)
        _draw_wrapped_centered_text(canvas, x, y, box_w, box_h, step, scale=2, color=(15, 23, 42))
        current_center = (center_x, y + box_h // 2)
        if previous_center is not None:
            _draw_arrow(canvas, previous_center[0], previous_center[1] + box_h // 2, center_x, y)
        previous_center = current_center
        y += box_h + gap

    _draw_text(
        canvas,
        40,
        height - 45,
        "STATIC GRAPH RENDER - COMPILED LANGGRAPH PNG CAN REPLACE THIS",
        scale=2,
        color=(100, 116, 139),
    )
    return _encode_png(canvas)


def _new_canvas(width: int, height: int, color: Color) -> list[list[Color]]:
    return [[color for _ in range(width)] for _ in range(height)]


def _set_pixel(canvas: list[list[Color]], x: int, y: int, color: Color) -> None:
    if 0 <= y < len(canvas) and 0 <= x < len(canvas[0]):
        canvas[y][x] = color


def _draw_rect(
    canvas: list[list[Color]],
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    fill: Color,
    outline: Color,
) -> None:
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            _set_pixel(canvas, xx, yy, fill)
    for thickness in range(3):
        for xx in range(x, x + w):
            _set_pixel(canvas, xx, y + thickness, outline)
            _set_pixel(canvas, xx, y + h - 1 - thickness, outline)
        for yy in range(y, y + h):
            _set_pixel(canvas, x + thickness, yy, outline)
            _set_pixel(canvas, x + w - 1 - thickness, yy, outline)


def _draw_line(canvas: list[list[Color]], x1: int, y1: int, x2: int, y2: int, color: Color) -> None:
    if x1 == x2:
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for dx in (-1, 0, 1):
                _set_pixel(canvas, x1 + dx, y, color)
        return
    if y1 == y2:
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for dy in (-1, 0, 1):
                _set_pixel(canvas, x, y1 + dy, color)
        return


def _draw_arrow(canvas: list[list[Color]], x1: int, y1: int, x2: int, y2: int) -> None:
    color = (37, 99, 235)
    _draw_line(canvas, x1, y1, x2, y2 - 8, color)
    for offset in range(8):
        _draw_line(canvas, x2 - offset, y2 - 8 - offset, x2, y2, color)
        _draw_line(canvas, x2 + offset, y2 - 8 - offset, x2, y2, color)


def _draw_text(
    canvas: list[list[Color]],
    x: int,
    y: int,
    text: str,
    *,
    scale: int,
    color: Color,
) -> None:
    cursor = x
    for char in text.upper():
        glyph = FONT.get(char, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    for sy in range(scale):
                        for sx in range(scale):
                            _set_pixel(canvas, cursor + gx * scale + sx, y + gy * scale + sy, color)
        cursor += 6 * scale


def _text_width(text: str, scale: int) -> int:
    return len(text) * 6 * scale


def _draw_wrapped_centered_text(
    canvas: list[list[Color]],
    x: int,
    y: int,
    w: int,
    h: int,
    text: str,
    *,
    scale: int,
    color: Color,
) -> None:
    words = text.split()
    lines: list[str] = []
    current = ""
    max_chars = max(8, w // (6 * scale) - 2)
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    line_height = 9 * scale
    start_y = y + (h - len(lines) * line_height) // 2
    for index, line in enumerate(lines):
        tx = x + (w - _text_width(line, scale)) // 2
        _draw_text(canvas, tx, start_y + index * line_height, line, scale=scale, color=color)


def _encode_png(canvas: list[list[Color]]) -> bytes:
    height = len(canvas)
    width = len(canvas[0])
    raw = bytearray()
    for row in canvas:
        raw.append(0)
        for pixel in row:
            raw.extend(pixel)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)))
    png.extend(chunk(b"IDAT", zlib.compress(bytes(raw), level=9)))
    png.extend(chunk(b"IEND", b""))
    return bytes(png)
