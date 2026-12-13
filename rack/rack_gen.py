"""Hand-tool rack: the CLI generator (build123d) over the shared face profile.

World frame (as mounted): X = along wall, Y = out of wall (wall face at Y=0), Z = up.
Slot opening spans Z = 0 .. SLOT_OPEN; the hook bar sits in it (Z 0 .. NECK_TOP).

The rack FACE comes from rack/rack_geom.py -- one row of snap sockets or open
cradles on a rounded plate, with the solid hook band at the top. This module
extrudes that face DEPTH out of the wall, cuts chamfered lead-ins into every
socket, and unions the verified slathook.hook_part onto the band. Nothing in
front of the wall rises above NECK_TOP and the body hangs below the slot, so
the tilt-in stays on the proven profile.

The hook band runs the FULL face width, on purpose: printed on its side
(slathook.on_side -- the face stands vertical, the rack width becomes the print
height), a full-width band is a vertical fin from bed to top and needs no
support. A narrow centred band would leave the hook's underside as a ~15 mm
horizontal overhang at mid-print-height, and it can't be gusseted: material
below the bar would foul the slot floor and material behind the face would foul
the wall. The wide band also stiffens the top strip where the rack carries the
most load.

Retention (decided per family in rack/sizes.json): hex keys/bits/drivers get
closed snap sockets (bore = tool + rack_geom.SOCKET_CLEARANCE, chamfered both
ends); wrenches/pliers get open cradles (gravity + friction, opening = tool +
rack_geom.CRADLE_CLEARANCE). Printed fits are empirical -- rack_fit_coupon.stl
sweeps both clearances around the shipped defaults, and the middle feature of
each sweep is exactly the geometry the racks ship at, so the winning coupon
feature reads back as an offset on the clearance.

Outputs (in rack/stl), all in print orientation (on_side), no supports:
  rack_hex.stl / rack_bits.stl / rack_driver.stl / rack_wrench.stl /
  rack_pliers.stl      one rack per tool family of rack/sizes.json
  rack_fit_coupon.stl  retention fit coupon, prints bore-axis-up like a sleeve

Usage:
    uv run python rack/rack_gen.py                 # all families + coupon
    uv run python rack/rack_gen.py hex wrench      # just those families
    uv run python rack/rack_gen.py hex --count 4 --width 120
    uv run python rack/rack_gen.py --sizes my_sizes.json --out /tmp/racks
Every run self-checks the parts it builds (solid probes keeper_gen style:
bores open and built-sized, chamfers present, cradles open, hook band solid,
hook behind the wall, nothing above NECK_TOP in front of the wall, tilt-in
across the whole lip range) before exporting.
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build123d import *
from shapely.geometry import Polygon

from rack.rack_geom import (CRADLE_CLEARANCE, DEPTH, RETENTIONS, SOCKET_CLEARANCE, TOP, TALL,
                            WEB, load_sizes, rack_profile, rack_tools)
from slathook import HOOK, LIP_RANGE, NECK_TOP, hook_part, hook_profile_pts, on_side
from slathook.tiltsim import can_insert
from snapfit import chamfered_bore

# ---------------- rack ----------------
BORE_CHAMFER = 1.0     # lead-in chamfer on every socket-bore entry, both ends
BED_CHAMFER = 0.5     # elephant-foot relief on the bed-contact edges
# ---------------- retention fit coupon ----------------
# Representative tools, one per retention shape: the coupon sweeps the two
# clearance constants around their shipped defaults; the middle feature of each
# sweep is exactly the shipped rack geometry, so a winning coupon feature reads
# back as an offset on SOCKET_CLEARANCE / CRADLE_CLEARANCE.
COUPON_HEX = 4.0        # hex key, across flats (mid DIN 911 size)
COUPON_DRIVER = 6.0    # round driver shank diameter
COUPON_JAW = 10.0       # wrench jaw width (mid metric range)
SOCKET_STEPS = (-0.2, 0.0, 0.2)    # clearance offsets around SOCKET_CLEARANCE (0.4)
CRADLE_STEPS = (-0.4, 0.0, 0.4)    # clearance offsets around CRADLE_CLEARANCE (0.8)
COUPON_LEN = 16.0       # engagement depth to judge by hand
COUPON_NOTCH_DEPTH = 8.0
COUPON_WALL = 2.2       # same wall as the PTFE sleeves
COUPON_MARGIN = 3.0     # face margin around the outermost feature


def _hex_pts(across_flats, cx, cy):
    """Pointy-top hexagon corners in the XY plane -- the same orientation
    rack_geom uses for its hex bores (vertical flats, keys enter key-vertical)."""
    r = across_flats / math.sqrt(3.0)
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
            for a in [i * 60.0 + 90.0 for i in range(6)]]


def _clearance_for(retention, override):
    if override is not None:
        return override
    return SOCKET_CLEARANCE if retention == "snap" else CRADLE_CLEARANCE


def _bed_relief(plate, width):
    """Elephant-foot relief on the plate's two straight bed-contact edges.

    Printed on its side, the bed face is the plate's right edge (x = width);
    where it meets the front/back faces (y = 0 and y = DEPTH) are clean 90 deg
    edges -- cut a 45 deg wedge (a triangular prism) along each so the first
    layer's bulge stays inside the intended footprint. The corner arcs meet the
    bed face tangentially, and OCC chamfers on tangent edges come out
    unpredictable, so those are left sharp; the hook band is unioned after this
    and keeps its own sharp bed edges, as swivel_base and the keepers do."""
    xmax = plate.bounding_box().max.X
    bed = [f for f in plate.faces()
           if abs(f.normal_at().X) > 0.9999 and abs(f.center().X - xmax) < 1e-3
           and abs(f.bounding_box().min.X - xmax) < 1e-3]
    if not bed:
        return plate
    z0 = bed[0].bounding_box().min.Z - 0.25
    z1 = bed[0].bounding_box().max.Z + 0.25
    for y_edge, s in ((0.0, 1.0), (DEPTH, -1.0)):
        # triangle below/above the 45 deg line through (width - BED_CHAMFER, y_edge)
        pts = [(width - 1.5, y_edge - s), (width + 1.0, y_edge - s),
               (width + 1.0, y_edge + 1.5 * s)]
        with BuildPart() as c:
            with BuildSketch(Plane.XY.offset(z0)):
                with BuildLine():
                    Polyline(*pts, close=True)
                make_face()
            extrude(amount=z1 - z0)
        plate = plate - c.part
    return plate


def rack(tools, width=None, pitch=None, retention=None, clearance=None):
    """One rack, built mounted, hook band included. Returns (part, meta); meta
    is rack_geom's layout dict plus the effective per-tool clearances."""
    face, meta = rack_profile(tools, width=width, pitch=pitch, retention=retention,
                              clearance=clearance)
    if meta["second_hook"]:
        raise ValueError(f"rack face is {TOP - meta['z_bot']:.0f} mm tall -- the slathook "
                         f"rule wants a second hook at SLOT_PITCH, which this generator "
                         f"does not ship; keep the face under {TALL:.0f} mm")
    w = meta["width"]
    with BuildPart() as p:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*[(x, z) for x, z in face.exterior.coords], close=True)
            make_face()
            for ring in face.interiors:
                with BuildLine():
                    Polyline(*[(x, z) for x, z in ring.coords], close=True)
                make_face(mode=Mode.SUBTRACT)
        extrude(amount=-DEPTH)     # Plane.XZ normal is -Y: negative = out of the wall
        # round sockets: the snapfit primitive re-cuts the bore identically and
        # countersinks both entries; hex bores are chamfered by edge selection.
        # Everything non-hex is a round bore, matching rack_geom.bore_profile --
        # cradle-family tools overridden to retention="snap" fall back to round.
        for i, t in enumerate(tools):
            if meta["retentions"][i] != "snap" or meta["shapes"][i] == "hex":
                continue
            d = t["size"] + _clearance_for("snap", clearance)
            chamfered_bore(Location((meta["positions"][i], DEPTH, meta["z_row"]), (-90, 0, 0)),
                           d, BORE_CHAMFER, DEPTH,
                           Location((meta["positions"][i], 0, meta["z_row"]), (90, 0, 0)))
        hex_edges = []
        for i, t in enumerate(tools):
            if meta["retentions"][i] != "snap" or meta["shapes"][i] != "hex":
                continue
            f = t["size"] + _clearance_for("snap", clearance)
            side = f / math.sqrt(3.0)
            xc, zc = meta["positions"][i], meta["z_row"]
            for yy in (0.0, DEPTH):
                cands = [e for e in p.edges().filter_by(GeomType.LINE)
                         if abs(e.center().Y - yy) < 0.01 and abs(e.length - side) < 0.05
                         and abs(math.hypot(e.center().X - xc, e.center().Z - zc)
                                 - f / 2.0) < 0.05]
                if len(cands) != 6:
                    raise RuntimeError(f"hex bore {i}: found {len(cands)} entry edges, "
                                       f"expected 6")
                hex_edges += cands
        if hex_edges:
            v0 = p.part.volume
            chamfer(hex_edges, length=BORE_CHAMFER)
            assert p.part.volume < v0, "bore chamfers must remove material"
    part = _bed_relief(p.part, w)
    part = part + hook_part(w).moved(Location((w / 2, 0, 0)))
    meta["clearances"] = [_clearance_for(r, clearance) for r in meta["retentions"]]
    return part, meta


def fit_coupon():
    """Retention fit coupon: a sleeve-style block (bore axis up, like
    snapfit.sleeve) carrying both clearance sweeps -- three hex sockets and
    three round sockets around SOCKET_CLEARANCE, three open cradle notches
    around CRADLE_CLEARANCE. The middle feature of each sweep is exactly the
    shipped rack geometry. Returns (part, dict of layout numbers)."""
    # each sweep centres on the SHIPPED bore (tool size + its clearance), so the
    # middle feature is exactly the geometry the racks ship at
    hex_af = [COUPON_HEX + SOCKET_CLEARANCE + s for s in SOCKET_STEPS]     # across flats
    rnd_d = [COUPON_DRIVER + SOCKET_CLEARANCE + s for s in SOCKET_STEPS]   # diameter
    notch_w = [COUPON_JAW + CRADLE_CLEARANCE + s for s in CRADLE_STEPS]    # opening
    kinds = ["hex"] * 3 + ["round"] * 3 + ["cradle"] * 3
    sizes = hex_af + rnd_d + notch_w
    extents = [2.0 / math.sqrt(3.0) * f for f in hex_af] + rnd_d + notch_w
    xs, x = [], COUPON_MARGIN                                  # per-feature spacing
    for e in extents:
        xs.append(x + e / 2.0)
        x += e + WEB
    w = x - WEB + COUPON_MARGIN
    t = max(rnd_d) + 2 * COUPON_WALL                           # round bores set it
    with BuildPart() as p:
        Box(w, t, COUPON_LEN, align=(Align.MIN, Align.CENTER, Align.MIN))
        fillet(p.edges().filter_by(Axis.Z), radius=t / 2 - 0.01)      # rounded ends
        fillet(p.edges().group_by(Axis.Z)[-1], radius=0.8)             # far face
        chamfer(p.edges().group_by(Axis.Z)[0], length=BED_CHAMFER)    # bed edge
        # cradle notches: U-slots open at the +Y edge -- straight run plus a
        # round end -- cut through the full height
        for i, kind in enumerate(kinds):
            if kind != "cradle":
                continue
            nw = sizes[i]
            y_round = t / 2 - COUPON_NOTCH_DEPTH + nw / 2       # round-end centre
            y_out = t / 2 + 0.5                                 # overshoot past edge
            with Locations(Location((xs[i], (y_out + y_round) / 2, COUPON_LEN / 2))):
                Box(nw, y_out - y_round, COUPON_LEN + 2, mode=Mode.SUBTRACT)
            with Locations(Location((xs[i], y_round, COUPON_LEN / 2))):
                Cylinder(nw / 2, COUPON_LEN + 2, mode=Mode.SUBTRACT)
        # hex sockets: prisms through the full height (overshot ends)
        for i, kind in enumerate(kinds):
            if kind != "hex":
                continue
            with BuildSketch(Plane.XY.offset(-1.0)) as sk:
                with BuildLine():
                    Polyline(*_hex_pts(sizes[i], xs[i], 0.0), close=True)
                make_face()
            extrude(amount=COUPON_LEN + 2.0, mode=Mode.SUBTRACT)
        # round sockets: the snapfit primitive cuts bore + both countersinks
        for i, kind in enumerate(kinds):
            if kind != "round":
                continue
            chamfered_bore(Location((xs[i], 0, COUPON_LEN), (0, 0, 0)), sizes[i],
                           BORE_CHAMFER, COUPON_LEN, Location((xs[i], 0, 0), (180, 0, 0)))
        # hex socket entries: clean 90 deg edges at z = 0 and z = COUPON_LEN
        hex_edges = []
        for i, kind in enumerate(kinds):
            if kind != "hex":
                continue
            side = sizes[i] / math.sqrt(3.0)
            for zz in (0.0, COUPON_LEN):
                cands = [e for e in p.edges().filter_by(GeomType.LINE)
                         if abs(e.center().Z - zz) < 0.01 and abs(e.length - side) < 0.05
                         and abs(math.hypot(e.center().X - xs[i], e.center().Y)
                                 - sizes[i] / 2.0) < 0.05]
                if len(cands) != 6:
                    raise RuntimeError(f"coupon hex {i}: found {len(cands)} entry edges, "
                                       f"expected 6")
                hex_edges += cands
        v0 = p.part.volume
        chamfer(hex_edges, length=BORE_CHAMFER)
        assert p.part.volume < v0, "coupon bore chamfers must remove material"
    return p.part, dict(kinds=kinds, sizes=sizes, positions=xs, width=w, thickness=t)


def tilt_in(z0):
    """2D tilt-in result for the rack's Y-Z silhouette (hook + face) across
    LIP_RANGE. The face is a solid rectangle in silhouette -- cradle notches
    only remove material, so the rectangle is conservative."""
    poly = Polygon(hook_profile_pts(DEPTH, z0, TOP))
    return {L: can_insert(poly, L, cav_top=HOOK["ztop"] + 2) for L in LIP_RANGE}


# ---------------- self-checks ----------------

def _overlap(a, b):
    return (a & b).volume


def check_rack(part, meta, tools):
    """Solid-probe checks on a built rack (keeper_gen pattern): sockets open
    and built-sized with chamfered entries, cradles open with walls, hook band
    solid, hook behind the wall, bed relief present, nothing above NECK_TOP in
    front of the wall, tilt-in across the whole lip range."""
    assert part.is_valid and len(part.solids()) == 1, "rack not one valid solid"
    for i, t in enumerate(tools):
        r, x, cl = meta["retentions"][i], meta["positions"][i], meta["clearances"][i]
        if r == "snap":
            d, zc = t["size"] + cl, meta["z_row"]
            probe = Cylinder(0.3, 200, rotation=(90, 0, 0)).moved(Location((x, 0, zc)))
            assert _overlap(part, probe) < 1e-3, f"{t['name']}: bore blocked"
            # built size, not arithmetic: mid-depth a solid of radius d/2 - 0.1
            # must clear and a ring straddling d/2 must hit material
            at = lambda rr: Cylinder(rr, 1.0, rotation=(90, 0, 0)).moved(
                Location((x, DEPTH / 2, zc)))
            assert _overlap(part, at(d / 2 - 0.1)) < 1e-3, f"{t['name']}: bore undersized"
            assert _overlap(part, at(d / 2 + 0.1) - at(d / 2 - 0.1)) > 1e-3, \
                f"{t['name']}: bore oversized"
            for yy in (0.15, DEPTH - 0.15):     # chamfered entries stay clear
                ring = Cylinder(d / 2 + 0.3, 0.2, rotation=(90, 0, 0)).moved(
                    Location((x, yy, zc)))
                assert _overlap(part, ring) < 1e-3, f"{t['name']}: entry not chamfered at y={yy}"
        else:
            w, seat = t["size"] + cl, meta["seat"]
            probe = Box(w - 0.2, DEPTH - 2.0, 6.0).moved(Location((x, DEPTH / 2, seat - 3.0)))
            assert _overlap(part, probe) < 1e-3, f"{t['name']}: cradle pocket blocked"
            mouth = Box(w - 0.2, DEPTH - 2.0, 1.0).moved(
                Location((x, DEPTH / 2, meta["z_bot"] + 0.5)))
            assert _overlap(part, mouth) < 1e-3, f"{t['name']}: cradle mouth not open"
            for sgn in (1, -1):
                wall = Box(0.4, DEPTH - 2.0, 6.0).moved(
                    Location((x + sgn * (w / 2 + 0.6), DEPTH / 2, seat - 3.0)))
                assert _overlap(part, wall) > 1e-3, f"{t['name']}: cradle wall missing"
    # hook band solid across the face; hook present behind the wall
    W = meta["width"]
    band = Box(W - 2.0, DEPTH - 1.0, TOP - 2.0).moved(Location((W / 2, DEPTH / 2, TOP / 2)))
    assert _overlap(part, band) > 0.99 * band.volume, "hook band not solid"
    bar = Box(10.0, 4.0, 4.0).moved(Location((W / 2, -9.0, 4.0)))
    assert _overlap(part, bar) > 1e-3, "hook missing behind the wall (hook_part union failed)"
    # bed relief: a probe just inside the bed edge on the cut side is clear and
    # material remains just past the 45 deg wedge
    for yy in (0.0, DEPTH):
        sgn = 1 if yy == 0.0 else -1
        zmid = (meta["z_bot"] + TOP) / 2
        clear = Box(0.2, 0.2, 4.0).moved(Location((W - 0.15, yy + sgn * 0.15, zmid)))
        assert _overlap(part, clear) < 1e-3, f"bed relief missing at y={yy}"
        keep = Box(0.2, 0.2, 4.0).moved(Location((W - 0.85, yy + sgn * 0.15, zmid)))
        assert _overlap(part, keep) > 1e-3, f"bed relief cut too deep at y={yy}"
    # nothing IN FRONT of the wall rises above the neck (the hook's own riser
    # climbs behind the wall face, which is fine)
    front_zone = Box(400, DEPTH + 1, 400, align=(Align.CENTER, Align.MIN, Align.CENTER))
    front = part & front_zone
    assert front.bounding_box().max.Z <= NECK_TOP + 1e-6, "rises above NECK_TOP"
    res = tilt_in(part.bounding_box().min.Z)
    assert all(v is True for v in res.values()), f"tilt-in failed: {res}"
    return res


def check_coupon(part, cm):
    """Coupon probes (keeper_fit_test pattern): every socket open, built-sized
    and chamfered both ends; cradle notches open at the right widths with walls
    beside them; the coupon carries the shipped clearances."""
    assert part.is_valid and len(part.solids()) == 1, "coupon not one valid solid"
    assert SOCKET_STEPS[1] == 0.0 and CRADLE_STEPS[1] == 0.0, \
        "coupon must ship the default clearances in the middle"
    for i, kind in enumerate(cm["kinds"]):
        x, s = cm["positions"][i], cm["sizes"][i]
        if kind == "cradle":
            # probe in the notch's straight run (the round end narrows at the
            # sides), overshooting the open edge into air
            y_round = cm["thickness"] / 2 - COUPON_NOTCH_DEPTH + s / 2
            y_hi = cm["thickness"] / 2 + 0.5
            probe = Box(s - 0.2, y_hi - y_round - 0.1, COUPON_LEN - 2.0).moved(
                Location((x, (y_round + 0.1 + y_hi) / 2, COUPON_LEN / 2)))
            assert _overlap(part, probe) < 1e-3, f"cradle notch {i} blocked"
            for sgn in (1, -1):
                wall = Box(0.4, 2.0, COUPON_LEN - 2.0).moved(
                    Location((x + sgn * (s / 2 + 0.6), cm["thickness"] / 2 - 1.5,
                              COUPON_LEN / 2)))
                assert _overlap(part, wall) > 1e-3, f"cradle notch {i} wall missing"
        else:
            probe = Cylinder(0.3, 200).moved(Location((x, 0, 0)))
            assert _overlap(part, probe) < 1e-3, f"coupon {kind} {i} blocked"
            clear = Cylinder(s / 2 - 0.1, 1.0).moved(Location((x, 0, COUPON_LEN / 2)))
            assert _overlap(part, clear) < 1e-3, f"coupon {kind} {i} undersized"
            ring = (Cylinder(s / 2 + 0.1, 1.0) - Cylinder(s / 2 - 0.1, 1.0)).moved(
                Location((x, 0, COUPON_LEN / 2)))
            assert _overlap(part, ring) > 1e-3, f"coupon {kind} {i} oversized"
            for zz in (0.15, COUPON_LEN - 0.15):
                ring = Cylinder(s / 2 + 0.3, 0.2).moved(Location((x, 0, zz)))
                assert _overlap(part, ring) < 1e-3, \
                    f"coupon {kind} {i} entry not chamfered at z={zz}"
    bb = part.bounding_box().size
    assert abs(bb.X - cm["width"]) < 1e-6 and abs(bb.Y - cm["thickness"]) < 1e-6, "coupon size"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Build the parametric hand-tool rack family (see rack/sizes.json).")
    ap.add_argument("families", nargs="*", help="families to build (default: all in the dataset)")
    ap.add_argument("--sizes", help="tool-size dataset (default: rack/sizes.json)")
    ap.add_argument("--count", type=int, help="keep only the first N tools per family")
    ap.add_argument("--width", type=float, help="rack width (mm)")
    ap.add_argument("--pitch", type=float, help="uniform slot pitch (mm)")
    ap.add_argument("--retention", choices=RETENTIONS, help="override the dataset retention")
    ap.add_argument("--clearance", type=float, help="override both retention clearances (mm)")
    ap.add_argument("--out", default=None, help="STL directory (default: rack/stl)")
    a = ap.parse_args(argv)

    sizes = load_sizes(a.sizes)
    names = a.families or list(sizes["families"])
    unknown = [n for n in names if n not in sizes["families"]]
    if unknown:
        ap.error(f"unknown families {unknown}; have {list(sizes['families'])}")
    out = Path(a.out) if a.out else Path(__file__).resolve().parent / "stl"
    out.mkdir(parents=True, exist_ok=True)

    parts = {}
    for name in names:
        tools = rack_tools(sizes, name)
        if a.count:
            tools = tools[:a.count]
        part, meta = rack(tools, width=a.width, pitch=a.pitch, retention=a.retention,
                          clearance=a.clearance)
        res = check_rack(part, meta, tools)
        parts[f"rack_{name}"] = on_side(part)
        print(f"rack_{name:8s} {meta['n']:2d} tools, face {meta['width']:6.1f} x "
              f"{meta['height']:5.1f} mm, "
              f"{sum(r == 'snap' for r in meta['retentions'])} sockets, "
              f"tilt-in PASS (lips {LIP_RANGE})")

    coupon, cm = fit_coupon()
    check_coupon(coupon, cm)
    parts["rack_fit_coupon"] = coupon
    print(f"rack_fit_coupon  {len(cm['kinds']) - 3} sockets + 3 cradle notches "
          f"sweeping the shipped clearances "
          f"({SOCKET_STEPS[0]:+.1f}/0/{SOCKET_STEPS[2]:+.1f} and "
          f"{CRADLE_STEPS[0]:+.1f}/0/{CRADLE_STEPS[2]:+.1f} mm), middle = shipped")

    for name, part in parts.items():
        export_stl(part, str(out / f"{name}.stl"))
        bb = part.bounding_box().size
        assert bb.X <= 250 and bb.Y <= 210 and bb.Z <= 220, f"{name} exceeds the bed"
        print(f"{name:16s} valid={part.is_valid} vol={part.volume:8.1f} mm3 "
              f"size={bb.X:.1f} x {bb.Y:.1f} x {bb.Z:.1f}")
    return parts


if __name__ == "__main__":
    main()