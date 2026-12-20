#!/usr/bin/env python3
"""Draws the app's brand assets: the Top Shelf picture and the home-screen icon.

    python3 tools/make-brand-assets.py

Needs Pillow and nothing else; no network, no randomness, so the same script
gives the same pictures. It writes into
App/Assets.xcassets/App Icon & Top Shelf Image.brandassets and docs/assets:

  Top Shelf Image        1920x720 (1x), 3840x1440 (2x)
  Top Shelf Image Wide   2320x720 (1x), 4640x1440 (2x)
  App Icon               Back and Front, 400x240 (1x), 800x480 (2x)
  App Icon - App Store   Back and Front, 1280x768
  docs/assets/icon.png   the flattened icon for the website, 512x307

The Top Shelf picture is "Grooves" (#262): a near-black ground with the fine
grooves of a record, a warm sheen, and the record's yolk label rising from the
top edge. tvOS fills the screen under the picture with a blurred mirror image
of it, so the picture ends in plain ground: nothing is left there to mirror.

The icon is one record on a flat yolk field, in two layers: the field (Back)
and the record with its shadow (Front).
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "App" / "Assets.xcassets" / "App Icon & Top Shelf Image.brandassets"
WEBSITE_ICON = ROOT / "docs" / "assets" / "icon.png"

GROUND = (0x0B, 0x0A, 0x09)
YOLK = (0xF4, 0xC4, 0x44)  # Theme.yolk

# 4x4 ordered dither, so the faint sheen does not band in 8 bits. A value that
# is already a whole number stays as it is, so the plain ground stays plain.
BAYER = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


# --------------------------------------------------------------------------
# Top Shelf: "Grooves"
# --------------------------------------------------------------------------
#
# Lengths below are in the units of the design's mock-up, a home screen drawn
# 1280x720 with the dock's top edge 526 units down. tvOS 26 scales the wide
# picture to the width of the screen, which puts its bottom edge exactly on the
# dock's top edge (measured in the simulator: 2320x720 shown 1920x596 on a
# 1080p screen), and mirrors it from there down. So the picture is the mock-up
# from its top to the dock, 523 units tall at the screen's scale, and what it
# holds in its lowest 37% comes back, blurred, behind and under the dock.
# `unit` converts the mock-up's units to pixels.

SHELF_DESIGN_HEIGHT = 523.0
SHELF_CENTRE_Y = 60.0        # the record's centre
GROOVE_PITCH = 10.0          # one groove every 10 units ...
GROOVE_WIDTH = 1.0           # ... 1 unit wide,
GROOVE_ALPHA = 0.055         # white at 5.5%
SHEEN = (255, 236, 200)
# The sheen is a wedge of light around the centre. Angles in degrees,
# clockwise from straight up; each wedge rises from nothing to its peak and
# falls back. The first shows at the lower left. The second, from the
# mock-up's gradient, points up and lies wholly under the label; it is kept
# so that the picture follows the mock-up if the centre is ever moved.
SHEEN_WEDGES = (
    (200.0, 222.0, 248.0, 0.16),
    (330.0, 350.0, 375.0, 0.10),
)
LABEL_RADIUS = 170.0
SPINDLE_RADIUS = 11.0
HALO_INNER, HALO_OUTER = 180.0, 182.0   # the thin ring outside the label
HALO_ALPHA = 0.28
# The grooves fade out between these fractions of the height; below FADE_END
# the picture is exactly GROUND. Blurred, the grooves in the mirrored part
# cannot be told from the ground.
FADE_START, FADE_END = 300.0 / SHELF_DESIGN_HEIGHT, 0.90
# The sheen is bright enough to show in the mirror, so it goes sooner: it is
# gone above the rows that are mirrored under the dock (62% of the height down).
SHEEN_FADE_START, SHEEN_FADE_END = 0.40, 0.63


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def top_shelf(width, height):
    """The picture at width x height pixels, RGB."""
    unit = height / SHELF_DESIGN_HEIGHT
    cx, cy = width / 2.0, SHELF_CENTRE_Y * unit
    assert (SHELF_CENTRE_Y + HALO_OUTER) / SHELF_DESIGN_HEIGHT < FADE_START
    assert SHEEN_FADE_END < FADE_END

    ground_row = bytes(GROUND) * width
    rows = []
    hypot, atan2, degrees = math.hypot, math.atan2, math.degrees
    gr, gg, gb = GROUND
    half_groove = GROOVE_WIDTH / 2.0
    groove_centre = GROOVE_PITCH - half_groove
    halo_centre = (HALO_INNER + HALO_OUTER) / 2.0
    half_halo = (HALO_OUTER - HALO_INNER) / 2.0

    for y in range(height):
        keep = 1.0 - smoothstep((((y + 0.5) / height) - FADE_START) / (FADE_END - FADE_START))
        if keep <= 0.0:
            rows.append(ground_row)
            continue
        sheen_keep = 1.0 - smoothstep((((y + 0.5) / height) - SHEEN_FADE_START) / (SHEEN_FADE_END - SHEEN_FADE_START))
        row = bytearray(ground_row)
        dy = y + 0.5 - cy
        dither = BAYER[y & 3]
        for x in range(width):
            dx = x + 0.5 - cx
            r = hypot(dx, dy) / unit

            # How much of this pixel each shape covers (edges one pixel soft).
            label = min(1.0, max(0.0, (LABEL_RADIUS - r) * unit + 0.5))
            if label >= 1.0:
                spindle = min(1.0, max(0.0, (SPINDLE_RADIUS - r) * unit + 0.5))
                cr = YOLK[0] + (gr - YOLK[0]) * spindle
                cg = YOLK[1] + (gg - YOLK[1]) * spindle
                cb = YOLK[2] + (gb - YOLK[2]) * spindle
            else:
                groove = min(1.0, max(0.0, (half_groove - abs(r % GROOVE_PITCH - groove_centre)) * unit + 0.5))
                a = GROOVE_ALPHA * groove
                cr = gr + (255 - gr) * a
                cg = gg + (255 - gg) * a
                cb = gb + (255 - gb) * a

                angle = degrees(atan2(dx, -dy)) % 360.0
                for start, peak, end, strength in SHEEN_WEDGES:
                    t = angle if angle >= start else angle + 360.0
                    if start < t < end:
                        a = sheen_keep * strength * ((t - start) / (peak - start) if t < peak else (end - t) / (end - peak))
                        cr += (SHEEN[0] - cr) * a
                        cg += (SHEEN[1] - cg) * a
                        cb += (SHEEN[2] - cb) * a

                if keep < 1.0:
                    cr = gr + (cr - gr) * keep
                    cg = gg + (cg - gg) * keep
                    cb = gb + (cb - gb) * keep

                halo = min(1.0, max(0.0, (half_halo - abs(r - halo_centre)) * unit + 0.5))
                if halo > 0.0:
                    a = HALO_ALPHA * halo
                    cr += (YOLK[0] - cr) * a
                    cg += (YOLK[1] - cg) * a
                    cb += (YOLK[2] - cb) * a
                if label > 0.0:
                    cr += (YOLK[0] - cr) * label
                    cg += (YOLK[1] - cg) * label
                    cb += (YOLK[2] - cb) * label

            d = (dither[x & 3] + 0.5) / 16.0
            i = 3 * x
            row[i] = int(cr + d)
            row[i + 1] = int(cg + d)
            row[i + 2] = int(cb + d)
        rows.append(bytes(row))
    return Image.frombytes("RGB", (width, height), b"".join(rows))


def make_top_shelf():
    # Drawn once at the largest size; the others are cut and reduced from it,
    # so all four are the same picture.
    wide_2x = top_shelf(4640, 1440)
    left = (4640 - 3840) // 2
    plain_2x = wide_2x.crop((left, 0, left + 3840, 1440))
    save(wide_2x, BRAND / "Top Shelf Image Wide.imageset" / "topshelf-wide@2x.png")
    save(wide_2x.reduce(2), BRAND / "Top Shelf Image Wide.imageset" / "topshelf-wide.png")
    save(plain_2x, BRAND / "Top Shelf Image.imageset" / "topshelf@2x.png")
    save(plain_2x.reduce(2), BRAND / "Top Shelf Image.imageset" / "topshelf.png")


# --------------------------------------------------------------------------
# App icon: one record on a yolk field
# --------------------------------------------------------------------------

ICON_SIZE = (1280, 768)      # the App Store size; the others are reduced from it
ICON_OVERSAMPLE = 2
# The record's diameter as a share of the tile's height. Apple gives no number
# for the safe zone, only that a focused icon is cropped at its edges and the
# front layer most; 76% leaves 12% above and below the record.
RECORD_SHARE = 0.76
LABEL_SHARE = 0.34           # of the record's radius
SPINDLE_SHARE = 0.03
LABEL_TOP, LABEL_BOTTOM = (241, 182, 111), (206, 122, 54)   # around #E0934A
SPINDLE = (20, 14, 11)
GROOVES_FROM, GROOVES_TO = 0.37, 0.975
RECORD_GROOVE_PITCH = 0.031
RECORD_GROOVE_WIDTH = 0.006
SHADOW_DROP = 0.017          # of the tile's height
SHADOW_BLUR = 0.025
SHADOW_ALPHA = 0.52


def record(diameter):
    """The record, RGBA, on a transparent square `diameter` pixels wide."""
    radius = diameter / 2.0
    hypot, atan2, cos = math.hypot, math.atan2, math.cos
    light_from = math.radians(225.0)   # upper left
    half_groove = RECORD_GROOVE_WIDTH / 2.0
    rows = []
    for y in range(diameter):
        row = bytearray(4 * diameter)
        dy = y + 0.5 - radius
        for x in range(diameter):
            dx = x + 0.5 - radius
            r = hypot(dx, dy) / radius          # 0 at the centre, 1 at the rim
            alpha = min(1.0, max(0.0, (1.0 - r) * radius + 0.5))
            if alpha <= 0.0:
                continue

            # The vinyl: nearly black, lighter where the light falls on it,
            # by the label and at the rim.
            lit = max(0.0, cos(atan2(dy, dx) - light_from))
            v = 13.0 + 22.0 * lit + 10.0 * max(0.0, 1.0 - r / 0.75) ** 2 + 8.0 * r ** 6
            if GROOVES_FROM < r < GROOVES_TO:
                groove = min(1.0, max(0.0, (half_groove - abs(r % RECORD_GROOVE_PITCH - RECORD_GROOVE_PITCH / 2.0)) * radius + 0.5))
                v += 7.0 * groove
            cr, cg, cb = v, v, v + 2.5

            label = min(1.0, max(0.0, (LABEL_SHARE - r) * radius + 0.5))
            if label > 0.0:
                t = min(1.0, max(0.0, (dy / radius + LABEL_SHARE) / (2.0 * LABEL_SHARE)))
                spindle = min(1.0, max(0.0, (SPINDLE_SHARE - r) * radius + 0.5))
                lr = LABEL_TOP[0] + (LABEL_BOTTOM[0] - LABEL_TOP[0]) * t
                lg = LABEL_TOP[1] + (LABEL_BOTTOM[1] - LABEL_TOP[1]) * t
                lb = LABEL_TOP[2] + (LABEL_BOTTOM[2] - LABEL_TOP[2]) * t
                lr += (SPINDLE[0] - lr) * spindle
                lg += (SPINDLE[1] - lg) * spindle
                lb += (SPINDLE[2] - lb) * spindle
                cr += (lr - cr) * label
                cg += (lg - cg) * label
                cb += (lb - cb) * label

            i = 4 * x
            row[i] = int(cr + 0.5)
            row[i + 1] = int(cg + 0.5)
            row[i + 2] = int(cb + 0.5)
            row[i + 3] = int(alpha * 255.0 + 0.5)
        rows.append(bytes(row))
    return Image.frombytes("RGBA", (diameter, diameter), b"".join(rows))


def icon_front():
    """The Front layer at ICON_OVERSAMPLE times ICON_SIZE: the record and its shadow."""
    width, height = (side * ICON_OVERSAMPLE for side in ICON_SIZE)
    diameter = round(height * RECORD_SHARE / 2.0) * 2
    left, top = (width - diameter) // 2, (height - diameter) // 2

    drop = round(height * SHADOW_DROP)
    shape = Image.new("L", (width, height), 0)
    ImageDraw.Draw(shape).ellipse((left, top + drop, left + diameter - 1, top + drop + diameter - 1), fill=255)
    shape = shape.filter(ImageFilter.GaussianBlur(height * SHADOW_BLUR))
    front = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    front.putalpha(shape.point(lambda v: int(v * SHADOW_ALPHA + 0.5)))

    front.alpha_composite(record(diameter), (left, top))
    return front


def scaled(image, size):
    """`image` reduced to `size`; colour is weighted by alpha, so edges get no fringe."""
    if image.mode == "RGBA":
        return image.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    return image.resize(size, Image.LANCZOS)


def make_icon():
    front = icon_front()
    home = BRAND / "App Icon.imagestack"
    store = BRAND / "App Icon - App Store.imagestack"

    for size, path in (
        ((400, 240), home / "Front.imagestacklayer" / "Content.imageset" / "front-1x.png"),
        ((800, 480), home / "Front.imagestacklayer" / "Content.imageset" / "front-2x.png"),
        (ICON_SIZE, store / "Front.imagestacklayer" / "Content.imageset" / "appstore-front.png"),
    ):
        save(scaled(front, size), path)

    for size, path in (
        ((400, 240), home / "Back.imagestacklayer" / "Content.imageset" / "back-1x.png"),
        ((800, 480), home / "Back.imagestacklayer" / "Content.imageset" / "back-2x.png"),
        (ICON_SIZE, store / "Back.imagestacklayer" / "Content.imageset" / "appstore-back.png"),
    ):
        save(Image.new("RGB", size, YOLK), path)

    flat = Image.new("RGBA", front.size, YOLK + (255,))
    flat.alpha_composite(front)
    save(scaled(flat.convert("RGB"), (512, 307)), WEBSITE_ICON)


# --------------------------------------------------------------------------


def save(image, path):
    assert image.mode in ("RGB", "RGBA")
    if image.mode == "RGBA":
        # Colour under fully transparent pixels is noise from the resize; clear it.
        clear = image.getchannel("A").point(lambda a: 255 if a == 0 else 0)
        image.paste((0, 0, 0, 0), mask=clear)
    image.save(path, format="PNG", optimize=True)
    print(f"{image.width}x{image.height} {image.mode:4} {path.relative_to(ROOT)}")


def check_top_shelf_ends_plain():
    """The lowest tenth of every Top Shelf picture is the plain ground."""
    for path in sorted(BRAND.glob("Top Shelf Image*.imageset/*.png")):
        image = Image.open(path)
        foot = image.crop((0, image.height - image.height // 10, image.width, image.height))
        plain = Image.new("RGB", foot.size, GROUND)
        if image.mode != "RGB" or ImageChops.difference(foot, plain).getbbox():
            sys.exit(f"{path.name}: the foot of the picture is not plain ground")


if __name__ == "__main__":
    make_top_shelf()
    check_top_shelf_ends_plain()
    make_icon()
