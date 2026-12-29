"""Vector markings on the rudder and fin, with no registration-specific mesh edits."""

from PIL import Image, ImageDraw

from .mesh import font

SUN = "#ffdc22"


def outline(draw, point, fill, start, *edges):
    """Closed cubic path in the artist's local chart, transformed after subdivision."""
    a, path = start, [point(*start)]
    for segment in edges:
        if len(segment) == 2:
            a = segment
            path.append(point(*a))
            continue
        bx, by, cx, cy, dx, dy = segment
        for j in range(1, 29):
            t = j / 28
            q = 1 - t
            x = q**3 * a[0] + 3 * q * t * (q * bx + t * cx) + t**3 * dx
            y = q**3 * a[1] + 3 * q * t * (q * by + t * cy) + t**3 * dy
            path.append(point(x, y))
        a = dx, dy
    draw.polygon(path, fill)


def fin_chart(side, ng):
    """Map a fraction of the local chord onto the shared fin/rudder UV sheet."""
    # Top down. Continuation of ng.fin and Transport.vertical including root sweep.
    rows = (
        [
            (0, 701, 896),
            (0.024, 677, 892),
            (0.63, 236, 747),
            (0.70, 175, 732),
            (0.76, 89, 719),
            (1, -195, 690),
        ]
        if ng
        else [(0, 619, 837), (0.035, 577, 835), (0.71, 109, 736), (0.86, -40, 720), (1, -315, 679)]
    )

    def project(u, v):
        for (t, a, b), (end, c, d) in zip(rows, rows[1:], strict=False):
            if v <= end:
                k = (v - t) / (end - t)
                x = (a + k * (c - a)) * (1 - u) + (b + k * (d - b)) * u
                return 512 + side * (512 - x), v * 1024
        raise ValueError(v)

    return project


def hna(draw, project):
    """Redraw the left B-1728 and right B-5712 cloud, including the leading-edge cut."""

    def pt(x, y):
        v = (y - 32) / 160
        lead, aft = 670 - 126 * v, 703 - 41 * v
        return project((x - lead) / (aft - lead), v)

    def gold(start, *edges):
        outline(draw, pt, SUN, start, *edges)

    gold((638, 72), (654, 72, 646, 90, 617, 91))
    gold((645, 66), (675, 71, 665, 96, 610, 104), (614, 99), (657, 92, 669, 72, 645, 66))
    gold((648, 66), (684, 72, 683, 104, 600, 116), (605, 110), (670, 102, 680, 74, 648, 66))
    gold(
        (651, 66),
        (706, 73, 695, 117, 632, 129),
        (600, 135, 580, 150, 562, 163),
        (591, 122),
        (672, 113, 702, 81, 651, 66),
    )
    gold(
        (557, 170),
        (592, 140, 634, 127, 644, 145),
        (656, 167, 608, 178, 602, 162),
        (596, 149, 620, 145, 617, 152),
        (605, 152, 612, 163, 623, 157),
        (638, 147, 608, 133, 557, 170),
    )


def flag(draw, project, emirates):
    """Swept flag bands. The Emirates red hoist starts at the foot of the fin."""

    def band(color, a, b, offset, bow):
        outline(
            draw,
            project,
            color,
            (-0.25, a),
            (0.30, a + bow, 0.71, a + offset - bow, 1.2, a + offset),
            (1.2, b + offset),
            (0.71, b + offset - bow, 0.30, b + bow, -0.25, b),
        )

    if emirates:
        band("#007947", 0.10, 0.29, 0.14, 0.12)
        band("#13161b", 0.49, 0.70, 0.14, 0.12)
        outline(
            draw, project, "#dc182c", (-0.3, 0.26), (0.50, 0.49, 0.44, 0.78, 0.73, 1), (-0.3, 1)
        )
    else:
        band("#d81434", 0.29, 0.49, -0.18, 0.18)
        band("#102750", 0.59, 0.75, -0.17, 0.16)
        band("#d81434", 0.79, 0.93, 0.01, -0.16)


def slope_text(image, project, txt, face, angle, scale):
    """Keep the lettering readable on both sides while following the fin sweep."""
    label = Image.new("L", (950, 340))
    draw = ImageDraw.Draw(label)
    draw.text((475, 170), txt, fill=255, font=font(194, face), anchor="mm")
    label = label.crop(label.getbbox())
    label = label.resize(scale, Image.Resampling.LANCZOS).rotate(
        angle, expand=True, resample=Image.Resampling.BICUBIC
    )
    x, y = project(0.48, 0.49)
    image.paste(
        "#ffffff",
        (
            int(x - label.width / 2),
            int(y - label.height / 2),
            int(x - label.width / 2) + label.width,
            int(y - label.height / 2) + label.height,
        ),
        label,
    )
