"""ASCII sparkline rendering for terminal graphs."""

from __future__ import annotations

BLOCKS = " \u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588"


def sparkline(values: list[float], width: int = 0) -> str:
    """Render a sparkline string from a list of values."""
    if not values:
        return ""

    if width > 0 and len(values) > width:
        step = len(values) / width
        sampled = []
        for i in range(width):
            start = int(i * step)
            end = int((i + 1) * step)
            sampled.append(max(values[start:end]))
        values = sampled

    lo = min(values)
    hi = max(values)
    rng = hi - lo if hi != lo else 1.0

    result = []
    for v in values:
        normalized = (v - lo) / rng
        idx = int(normalized * (len(BLOCKS) - 1))
        result.append(BLOCKS[idx])
    return "".join(result)


def graph_ascii(
    values: list[float],
    height: int = 8,
    width: int = 40,
    min_label: str = "",
    max_label: str = "",
) -> str:
    """Render a simple ASCII line graph with axis labels."""
    if not values:
        return "  (no data)"

    if len(values) > width:
        step = len(values) / width
        sampled = []
        for i in range(width):
            start = int(i * step)
            end = int((i + 1) * step)
            sampled.append(max(values[start:end]))
        values = sampled

    lo = min(values)
    hi = max(values)
    rng = hi - lo if hi != lo else 1.0

    lines: list[str] = []
    for row in range(height - 1, -1, -1):
        threshold = lo + (row / (height - 1)) * rng if height > 1 else lo
        label = ""
        if row == height - 1:
            label = f"{max_label or f'{hi:.0f}'} "
        elif row == 0:
            label = f"{min_label or f'{lo:.0f}'} "
        else:
            label = "  "

        line_chars = []
        for v in values:
            normalized = (v - lo) / rng
            bar_height = int(normalized * (height - 1))
            if bar_height >= row:
                line_chars.append("\u2588")
            else:
                line_chars.append(" ")
        lines.append(f"{label}\u2502{''.join(line_chars)}")

    lines.append(f"  \u2514{''.join('\u2500' for _ in range(len(values)))}")
    return "\n".join(lines)


def format_bytes(n: float) -> str:
    """Format bytes into human-readable string."""
    if n < 1024:
        return f"{n:.0f} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    if n < 1024 * 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB"
    return f"{n / (1024 * 1024 * 1024):.2f} GB"


def format_rate(bps: float) -> str:
    """Format bytes per second."""
    if bps < 1024:
        return f"{bps:.0f} B/s"
    if bps < 1024 * 1024:
        return f"{bps / 1024:.1f} KB/s"
    return f"{bps / (1024 * 1024):.1f} MB/s"


def progress_bar(percent: float, width: int = 10) -> str:
    """Render a progress bar like ███████░░░."""
    clamped = max(0.0, min(100.0, percent))
    filled = int(clamped / 100.0 * width)
    return "\u2588" * filled + "\u2591" * (width - filled)
