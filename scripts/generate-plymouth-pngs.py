#!/usr/bin/env python3
"""Render Plymouth PNG assets from the authoritative AUREON SVGs.

Plymouth's image loader does not decode SVG files, so boot-time images must
be raster PNGs. This script keeps the theme PNGs reproducible from the single
source SVGs in config/includes.chroot/usr/share/aureonos/assets/.

Requirements:
  - python3-gi, gir1.2-rsvg-2.0, python3-gi-cairo, libcairo2
  - fonts-inter installed (or FONTCONFIG_FILE pointing at a fontconfig that
    can resolve "Inter")
"""

import subprocess
import sys
from pathlib import Path

import cairo
import gi

gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "config/includes.chroot/usr/share/aureonos/assets"
THEME = ROOT / "config/includes.chroot/usr/share/plymouth/themes/aureon"

RENDERS = (
    (ASSETS / "logo.svg", THEME / "logo.png"),
    (ASSETS / "text-logo.svg", THEME / "text-logo.png"),
)


def require_inter_font():
    try:
        family = subprocess.check_output(
            ["fc-match", "-f", "%{family}", "Inter"], text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"WARNING: could not query fontconfig for Inter: {exc}", file=sys.stderr)
        return
    if "Inter" not in family.split(","):
        sys.exit(
            "ERROR: Inter is not available (fc-match returned "
            f"{family!r}); install fonts-inter or set FONTCONFIG_FILE."
        )


def render(src, dst):
    if not src.is_file():
        sys.exit(f"ERROR: missing SVG source: {src}")
    handle = Rsvg.Handle.new_from_file(str(src))
    ok, width, height = handle.get_intrinsic_size_in_pixels()
    if not ok or width <= 0 or height <= 0:
        sys.exit(f"ERROR: SVG has no intrinsic pixel size: {src}")
    out_w = int(round(width))
    out_h = int(round(height))
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, out_w, out_h)
    cr = cairo.Context(surface)
    cr.set_source_rgba(0, 0, 0, 0)
    cr.paint()
    viewport = Rsvg.Rectangle()
    viewport.x = 0
    viewport.y = 0
    viewport.width = out_w
    viewport.height = out_h
    if not handle.render_document(cr, viewport):
        sys.exit(f"ERROR: failed to render {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    surface.write_to_png(str(dst))
    dst.chmod(0o644)
    data = dst.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        sys.exit(f"ERROR: output is not a PNG: {dst}")
    print(f"Wrote {dst.relative_to(ROOT)} ({out_w}x{out_h}, {len(data)} bytes)")


def main():
    require_inter_font()
    for src, dst in RENDERS:
        render(src, dst)


if __name__ == "__main__":
    main()
