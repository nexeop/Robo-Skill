"""Shared builder for Ma'am's white cat-eye sunglasses (Video 4): used on her head (81_teacher_v2.py) and on the
skeleton's skull (24c_v4_story.py), so the glasses Buzz takes are the same ones the skeleton ends up wearing.
sunglasses_bm(bm, width) builds them in a canonical frame: x = wearer's right, y = front, z = up, origin = bridge
centre; material index 0 = frame, 1 = lenses."""
import math

from mathutils import Vector


def _lens_outline(cx, w, h, sx, n=40):
    """cat-eye outline (x, z) around (cx, 0): wider at the top, outer top corner swept up."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        x = abs(c) ** 0.7 * math.copysign(1, c) * w / 2
        z = abs(s) ** 0.8 * math.copysign(1, s) * h / 2
        if s > 0:
            z *= 1.0 + 0.25 * max(0.0, c * sx)          # outer top corner up
        else:
            z *= 0.85 - 0.15 * max(0.0, -c * sx)        # rounder, shorter at the inner bottom
        if s > 0 and c * sx > 0.3:
            x *= 1.08
        pts.append((cx + x, z))
    return pts


def sunglasses_bm(bm, width=0.36, frame_mat=0, lens_mat=1):
    lw = width * 0.40            # one lens
    lh = width * 0.22
    gap = width * 0.10
    t = width * 0.06             # frame thickness (depth) - chunky so it reads on a phone
    rim = width * 0.055          # frame band width
    for sx in (1, -1):
        cx = sx * (gap / 2 + lw / 2)
        outer = _lens_outline(cx, lw + 2 * rim, lh + 2 * rim, sx)
        inner = _lens_outline(cx, lw, lh, sx)
        # frame band: front + back faces + outer and inner walls
        fo = [bm.verts.new((x, t / 2, z)) for x, z in outer]
        fi = [bm.verts.new((x, t / 2, z)) for x, z in inner]
        bo = [bm.verts.new((x, -t / 2, z)) for x, z in outer]
        bi = [bm.verts.new((x, -t / 2, z)) for x, z in inner]
        n = len(outer)
        for i in range(n):
            j = (i + 1) % n
            for quad in ((fo[i], fo[j], fi[j], fi[i]), (bo[j], bo[i], bi[i], bi[j]), (fo[j], fo[i], bo[i], bo[j]), (fi[i], fi[j], bi[j], bi[i])):
                f = bm.faces.new(quad); f.material_index = frame_mat
        # lens (dark), slightly behind the frame front
        lv = [bm.verts.new((x, 0.0, z)) for x, z in inner]
        f = bm.faces.new(lv); f.material_index = lens_mat
        # temple arm from the outer edge going back
        x0 = cx + sx * (lw / 2 + rim * 0.5)
        z0 = lh * 0.25
        arm = []
        for k, (dy, dz) in enumerate(((0, 0), (-width * 0.06, 0), (-width * 0.75, -width * 0.02), (-width * 0.95, -width * 0.10))):
            arm.append((x0 + sx * width * 0.02 * min(k, 1), dy - t / 2, z0 + dz))
        aw, ah = width * 0.03, width * 0.06
        rings = []
        for (x, y, z) in arm:
            rings.append([bm.verts.new((x + ax, y, z + az)) for ax, az in ((-aw / 2, -ah / 2), (aw / 2, -ah / 2), (aw / 2, ah / 2), (-aw / 2, ah / 2))])
        for a, b in zip(rings[:-1], rings[1:]):
            for i in range(4):
                f = bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i])); f.material_index = frame_mat
        for r_ in (rings[0], rings[-1]):
            f = bm.faces.new(r_ if r_ is rings[-1] else list(reversed(r_))); f.material_index = frame_mat
    # bridge
    bw, bh = gap + rim * 2, lh * 0.16
    vs = []
    for x, z in ((-bw / 2, lh * 0.18), (bw / 2, lh * 0.18), (bw / 2, lh * 0.18 + bh), (-bw / 2, lh * 0.18 + bh)):
        vs.append((x, z))
    fr = [bm.verts.new((x, t / 2, z)) for x, z in vs]
    bk = [bm.verts.new((x, -t / 2, z)) for x, z in vs]
    f = bm.faces.new(fr); f.material_index = frame_mat
    f = bm.faces.new(list(reversed(bk))); f.material_index = frame_mat
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new((fr[j], fr[i], bk[i], bk[j])); f.material_index = frame_mat
    return bm
