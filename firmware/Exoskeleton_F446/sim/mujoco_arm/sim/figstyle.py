"""Output for the report figures: transparent PNG plus an SVG copy.

The charts are placed on a white page in the Markdown/Word report, so the
figure itself must not paint a background: ``transparent=True`` leaves the
page colour visible and lets the same file sit on a dark slide. The SVG copy
is for layout work and vector export.
"""

from __future__ import annotations

from pathlib import Path

PNG_DPI = 200


def save(fig, stem: str | Path, dpi: int = PNG_DPI) -> tuple[Path, Path]:
    """Write ``<stem>.png`` (transparent) and ``<stem>.svg``; return both."""
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    png = stem.with_suffix(".png")
    svg = stem.with_suffix(".svg")
    fig.savefig(png, dpi=dpi, transparent=True)
    fig.savefig(svg, transparent=True)
    return png, svg
