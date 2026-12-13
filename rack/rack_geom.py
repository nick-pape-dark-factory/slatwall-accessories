"""Hand-tool rack geometry: pure Python (numpy + shapely), no CAD kernel and no solver.

Shared by the CLI generator (rack/rack_gen.py: extrude the face, union slathook.hook_part,
on_side) and -- the same arrangement as bracket/shelf_geom.py -- by the browser configurator
(site/rack, Pyodide), which runs this very module.

Coordinates (as mounted): the profile is the rack FACE -- x = along the wall (x = 0 is the
rack's left edge), z = up (z = 0 is the slot bottom the hook bar sits in) -- extruded
`depth` out of the wall (+y) by the caller. Tools sit in sockets (closed bores, friction-snap
retention) or open cradles (pushed up from below, gravity + friction); the solid band at the
top (z 0..NECK_TOP) is where slathook.hook_part unions on. Nothing in front of the wall may
rise above NECK_TOP (slathook rule), so the face tops out at TOP = NECK_TOP and hangs below
the slot. Tool sizes and provenance live in rack/sizes.json.

Print orientation (slathook.on_side): the face stands vertical on the bed, so the rack width
along the wall becomes the print height -- keep width <= MAX_WIDTH (220 mm) and it prints
standing in one piece; wider racks should be split into modular tiles. As mounted the
bore/cradle axes are wall-normal, so they print horizontally: teardrop the round tops when
extruding if the slicer needs it.

    uv run python rack/rack_geom.py            # self-checks against rack/sizes.json
    from rack_geom import load_sizes, rack_tools, rack_profile
    face, meta = rack_profile(rack_tools(load_sizes(), "hex"))
"""
import json
import math
from pathlib import Path

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from slathook.profile import NECK_TOP, SLOT_OPEN, SLOT_PITCH

TOP = NECK_TOP            # face top = top of the hook bar; nothing in front of the wall may rise above it
MAX_WIDTH = 220.0         # print-height cap when standing on the bed (MK4); wider = modular tiles
MAX_HEIGHT = 200.0        # face-height cap: the spec's part limit is 220 mm; 200 is conservative
                          # against the bed's 210 mm Y when the face prints on its side
EDGE = 6.0                # face margin around the outermost sockets
CORNER_R = 3.0            # rounded face corners (bed-edge elephant foot is B2's chamfer work)
WEB = 2.4                 # material between adjacent sockets/cradles (>= 4 lines at the 0.6 mm nozzle)
SOCKET_DROP = 2.0         # socket bores start this far below the slot-bottom line
DEPTH = 24.0              # socket depth out of the wall (tool engagement; the caller extrudes this far)
SOCKET_CLEARANCE = 0.4   # bore = tool size + this (same convention as the PTFE sleeve: 4.0 tube -> 4.4 bore)
CRADLE_CLEARANCE = 0.8   # cradle opening = jaw/head width + this (open cradles are loose: the coupon decides)
CRADLE_SEAT = -18.0      # cradle seat centre line: the rounded end the tool bottoms out on
CRADLE_LEN = 16.0        # cradle mouth (plate bottom edge) to seat centre
FLARE = 1.5              # lead-in flare per side at the cradle mouth
FLARE_H = 4.0            # flare height
# "hex"/"round" are bore cross-sections; "cradle" is a family hint (open-pocket tools) --
# a cradle-family tool overridden to retention="snap" falls back to a round bore
SHAPES = ("hex", "round", "cradle")
RETENTIONS = ("snap", "cradle")
TALL = 125.0             # bodies taller than this want a second hook at SLOT_PITCH (slathook rule)


def load_sizes(path=None):
    """The tool-size dataset. path=None reads the committed rack/sizes.json; pass a path for
    an edited set. The browser side fetches the same JSON text and json.loads it itself."""
    if path is None:
        path = Path(__file__).resolve().parent / "sizes.json"
    return json.loads(Path(path).read_text())


def family(sizes, name):
    """One family entry from the dataset (label, shape, retention default, tools, provenance)."""
    return sizes["families"][name]


def rack_tools(sizes, name):
    """Tools of one family, each with the family's shape and default retention resolved in."""
    fam = family(sizes, name)
    return [dict(t, shape=fam["shape"], retention=fam["retention"]) for t in fam["tools"]]


def _hex_pts(across_flats, cx, cz):
    """Pointy-top hexagon (vertical flats left/right), across-flats wide, centred on (cx, cz)."""
    r = across_flats / math.sqrt(3.0)
    a = np.radians(np.arange(6) * 60.0 + 90.0)
    return np.column_stack([cx + r * np.cos(a), cz + r * np.sin(a)])


def bore_profile(tool, clearance=SOCKET_CLEARANCE):
    """Closed socket bore for `tool`, centred on the origin: hex across-flats = size + clearance
    (anti-rotates hex keys), round = diameter + clearance. The snap lip and entry chamfers are
    3D work for rack_gen.py (they ride the fit coupon); this is the bore cross-section."""
    f = tool["size"] + clearance
    if tool.get("shape", "round") == "hex":
        return Polygon([tuple(p) for p in _hex_pts(f, 0.0, 0.0)])
    return Point(0.0, 0.0).buffer(f / 2.0, quad_segs=48)


def cradle_void(tool, clearance=CRADLE_CLEARANCE, length=CRADLE_LEN,
                z_mouth=0.0, flare=FLARE, flare_h=FLARE_H):
    """Open cradle pocket for `tool` at x = 0: a round-bottomed U with a flared mouth. The tool
    is pushed up from below (the mouth sits on the plate's bottom edge), its jaw/head region is
    captured by the walls and bottoms out on the rounded seat. The seat sits `length` above the
    mouth, so the caller's `bots = seat - length` and this void can never drift apart. The void
    extends 1 mm below the mouth so the difference opens the notch cleanly through the edge."""
    w = tool["size"] + clearance
    seat = z_mouth + length
    body = LineString([(0.0, z_mouth - 1.0), (0.0, seat)]).buffer(w / 2.0, cap_style=1)
    mouth = Polygon([(-w / 2 - flare, z_mouth), (w / 2 + flare, z_mouth),
                     (w / 2, z_mouth + flare_h), (-w / 2, z_mouth + flare_h)])
    return unary_union([body, mouth])


def _extent(tool, retention, clearance):
    """Horizontal room one slot needs: the bore itself, or the cradle pocket incl. its flare."""
    w = tool["size"] + clearance
    return w + 2.0 * FLARE if retention == "cradle" else w


def _auto_positions(extents, web=WEB, edge=EDGE):
    """x positions + face width for per-tool spacing: each slot gets its own extent, neighbours
    share a web."""
    xs, x = [], edge
    for e in extents:
        xs.append(x + e / 2.0)
        x += e + web
    return np.array(xs), 2.0 * edge + sum(extents) + web * (len(extents) - 1)


def rack_profile(tools, width=None, pitch=None, retention=None, clearance=None, depth=DEPTH,
                 seat=CRADLE_SEAT, length=CRADLE_LEN, web=WEB, edge=EDGE):
    """One-row rack FACE for `tools` (tool dicts: name, size, optional shape/retention -- see
    rack/sizes.json). Returns (face, meta): face is the rack face as a single shapely Polygon
    (holes = snap sockets, edge notches = cradles) in the (x along wall, z up) plane, to be
    extruded `depth` out of the wall by the caller; meta carries the layout numbers.

    Parametric knobs: count = len(tools); width/pitch None = auto (per-tool extents + web);
    retention overrides the per-tool default ("snap" closes a bore, "cradle" cuts an open
    pocket); a single clearance value overrides both per-retention defaults. Raises ValueError
    when the slots would collide, the width is out of the printable range, or the cradles reach
    the socket row or the hook band."""
    if not tools:
        raise ValueError("rack needs at least one tool")
    tools = [dict(t) for t in tools]
    for t in tools:
        if not t.get("size", 0) > 0:
            raise ValueError(f"tool {t.get('name', '?')!r} needs a positive size")
        if not t.get("name"):
            raise ValueError(f"tool of size {t['size']:g} mm needs a name")
    ret = []
    for t in tools:
        r = retention or t.get("retention")            # the call knob beats the dataset default
        if r is None:
            r = "cradle" if t.get("shape", "round") == "cradle" else "snap"
        if r not in RETENTIONS:
            raise ValueError(f"retention {r!r} not in {RETENTIONS}")
        t["shape"] = t.get("shape", "round")
        if t["shape"] not in SHAPES:
            raise ValueError(f"shape {t['shape']!r} not in {SHAPES}")
        ret.append(r)
    cl = {k: (clearance if clearance is not None else
              (SOCKET_CLEARANCE if k == "snap" else CRADLE_CLEARANCE)) for k in RETENTIONS}
    extents = np.array([_extent(t, r, cl[r]) for t, r in zip(tools, ret)])
    n = len(tools)

    # x layout: explicit pitch (uniform) or width (spread evenly), else per-tool auto spacing
    if pitch is not None and pitch <= 0:
        raise ValueError("pitch must be positive")
    if width is not None and width < 2.0 * edge + extents.max():
        raise ValueError(f"width {width:g} mm too narrow for {n} slots (min {2.0 * edge + extents.max():.1f} mm)")
    if pitch is not None:
        for i in range(n - 1):
            if pitch < (extents[i] + extents[i + 1]) / 2.0 + web:
                raise ValueError(f"pitch {pitch:g} mm collides slots {i + 1}/{i + 2} "
                                 f"(need >= {(extents[i] + extents[i + 1]) / 2.0 + web:.1f} mm)")
        xs = (width - (n - 1) * pitch) / 2.0 + np.arange(n) * pitch if width is not None \
            else edge + extents[0] / 2.0 + np.arange(n) * pitch
        width = width if width is not None else 2.0 * edge + extents[0] / 2.0 + extents[-1] / 2.0 + (n - 1) * pitch
    elif width is not None:
        pitch = (width - 2.0 * edge - extents.max()) / max(n - 1, 1)
        for i in range(n - 1):
            if pitch < (extents[i] + extents[i + 1]) / 2.0 + web:
                raise ValueError(f"width {width:g} mm packs slots {i + 1}/{i + 2} too tight "
                                 f"(need pitch >= {(extents[i] + extents[i + 1]) / 2.0 + web:.1f} mm)")
        xs = (width - (n - 1) * pitch) / 2.0 + np.arange(n) * pitch
    else:
        xs, width = _auto_positions(extents, web, edge)
    # the print cap applies to the FINAL width of every layout path (explicit, pitch-only,
    # auto spacing) -- the pitch-only and auto paths compute it above, so it must be checked here
    if width > MAX_WIDTH:
        raise ValueError(f"width {width:g} mm exceeds the {MAX_WIDTH:g} mm print-height cap -- "
                         "split the rack into modular tiles")
    if xs[0] - extents[0] / 2.0 < edge - 1e-6 or xs[-1] + extents[-1] / 2.0 > width - edge + 1e-6:
        raise ValueError("slots run past the face margins -- widen the rack or lower the count")

    # z layout: one row of bores below the slot line; cradle seats below that
    snap = [i for i in range(n) if ret[i] == "snap"]
    crad = [i for i in range(n) if ret[i] == "cradle"]

    def bore_h(i):                       # vertical extent of a snap bore: across-corners / diameter
        f = tools[i]["size"] + cl["snap"]
        return 2.0 / math.sqrt(3.0) * f if tools[i]["shape"] == "hex" else f

    h_max = max((bore_h(i) for i in snap), default=0.0)
    z_row = -(h_max / 2.0 + SOCKET_DROP) if snap else None
    crad_w = [tools[i]["size"] + cl["cradle"] for i in crad]
    if crad:
        if seat + max(crad_w) / 2.0 > -SOCKET_DROP:
            raise ValueError(f"cradle pockets reach up to z = {seat + max(crad_w) / 2.0:.1f}, "
                             f"keep them below z = {-SOCKET_DROP:.1f} (lower CRADLE_SEAT)")
        if snap and seat + max(crad_w) / 2.0 > (z_row - h_max / 2.0) - web:
            raise ValueError("cradle pockets overlap the socket row in z -- this module keeps "
                             "one retention mode per rack: use a uniform retention (retention= "
                             "override) or lower CRADLE_SEAT so the cradles stay below the row")
    bots = ([seat - length] if crad else []) + ([z_row - h_max / 2.0 - edge] if snap else [])
    z_bot = min(bots)
    if TOP - z_bot > MAX_HEIGHT:
        raise ValueError(f"rack {TOP - z_bot:.0f} mm tall exceeds the bed -- split into tiles")

    plate = box(0.0, z_bot, width, TOP).buffer(-CORNER_R, join_style=1).buffer(CORNER_R, join_style=1)
    voids = []
    for t, r, x in zip(tools, ret, xs):
        if r == "snap":
            voids.append(affinity.translate(bore_profile(t, cl["snap"]), x, z_row))
        else:
            voids.append(affinity.translate(cradle_void(t, cl["cradle"], length, z_bot), x, 0.0))
    face = plate.difference(unary_union(voids))
    if not isinstance(face, Polygon):
        raise ValueError("sockets/cradles split the face into pieces -- raise web/edge or lower the count")
    if not face.is_valid:
        raise ValueError("boolean difference produced invalid geometry -- check web/edge/clearances")
    meta = dict(n=n, width=float(width), height=TOP - z_bot, depth=depth, positions=[float(x) for x in xs],
                retentions=ret, shapes=[t["shape"] for t in tools], names=[t["name"] for t in tools],
                sizes=[t["size"] for t in tools], extents=[float(e) for e in extents],
                z_row=z_row, seat=seat if crad else None, z_bot=z_bot, bounds=face.bounds,
                top=TOP, slot_open=SLOT_OPEN, slot_pitch=SLOT_PITCH, second_hook=TOP - z_bot > TALL)
    return face, meta


if __name__ == "__main__":
    sizes = load_sizes()

    # dataset: every family the rack spec names, with a real provenance note and usable sizes
    fams = sizes["families"]
    assert set(fams) >= {"hex", "bits", "driver", "wrench", "pliers"}, "families missing from sizes.json"
    for name, fam in fams.items():
        for key in ("label", "shape", "measure", "retention", "provenance", "tools"):
            assert key in fam, f"{name}: sizes.json entry missing {key!r}"
        assert fam["shape"] in SHAPES, f"{name}: bad shape {fam['shape']!r}"
        assert fam["retention"] in RETENTIONS, f"{name}: bad retention {fam['retention']!r}"
        assert len(fam["provenance"]) > 40, f"{name}: provenance note is a stub"
        assert fam["tools"], f"{name}: no tools"
        for t in fam["tools"]:
            assert t["name"] and t["size"] > 0, f"{name}: bad tool entry {t!r}"

    def holes_of(face):
        # shapely does not guarantee interior ordering: sort by left edge so each tool pairs
        # with the right hole and the web check below compares genuinely adjacent sockets
        return sorted((Polygon(r) for r in face.interiors), key=lambda h: h.bounds[0])

    total = 0
    for name, fam in fams.items():
        tools = rack_tools(sizes, name)
        face, meta = rack_profile(tools)
        assert isinstance(face, Polygon) and face.is_valid, f"{name}: face is not one valid polygon"
        assert face.area > 0, f"{name}: empty face"
        assert face.bounds[3] <= TOP + 1e-9, f"{name}: something rises above NECK_TOP (blocks tilt-in)"
        assert meta["width"] <= MAX_WIDTH + 1e-9, f"{name}: rack wider than the bed allows"
        assert meta["height"] <= MAX_HEIGHT + 1e-9, f"{name}: rack taller than the bed allows"
        assert not meta["second_hook"], f"{name}: hook band rule -- document a second hook"
        # the hook band (z 0..TOP) stays solid across the face for hook_part to union onto
        assert face.covers(box(EDGE, 0.0, meta["width"] - EDGE, TOP)), f"{name}: hook band not solid"
        holes = holes_of(face)
        n_snap = sum(r == "snap" for r in meta["retentions"])
        assert len(holes) == n_snap, f"{name}: {len(holes)} holes for {n_snap} snap tools"
        placed = list(zip(tools, meta["retentions"], meta["positions"]))
        for (t, x), hole in zip([(t, x) for t, r, x in placed if r == "snap"], holes):
            cl = SOCKET_CLEARANCE
            assert abs(hole.bounds[2] - hole.bounds[0] - (t["size"] + cl)) < 0.05, \
                f"{name}/{t['name']}: bore width != size + clearance"
            assert hole.bounds[0] >= EDGE - 1e-6 and hole.bounds[2] <= meta["width"] - EDGE + 1e-6, \
                f"{name}/{t['name']}: bore runs past the face margins"
            assert hole.bounds[1] > meta["z_bot"] and hole.bounds[3] < 0.0, \
                f"{name}/{t['name']}: bore outside the plate"
        for t, r, x in placed:
            if r != "cradle":
                continue
            w = t["size"] + CRADLE_CLEARANCE
            assert not face.contains(Point(x, meta["seat"])), f"{name}/{t['name']}: cradle seat filled"
            assert not face.contains(Point(x, meta["z_bot"] + 0.5)), \
                f"{name}/{t['name']}: cradle mouth not open at the bottom edge"
            for sgn in (1, -1):
                assert face.contains(Point(x + sgn * (w / 2.0 + 0.8), meta["seat"])), \
                    f"{name}/{t['name']}: cradle wall missing"
        for i in range(len(holes) - 1):                     # shared webs between adjacent sockets
            assert holes[i].distance(holes[i + 1]) >= WEB - 0.05, f"{name}: web too thin"
        total += meta["n"]
        print(f"  {name:8s} {meta['n']:2d} tools, {meta['width']:6.1f} x {meta['height']:5.1f} mm face, "
              f"{n_snap} sockets, {meta['n'] - n_snap} cradles, bottom z = {meta['z_bot']:.1f}")

    # parametric knobs: count, pitch, width, retention -- and the guards that reject bad values
    hexs = rack_tools(sizes, "hex")
    _, full = rack_profile(hexs)
    _, few = rack_profile(hexs[:3])
    assert few["n"] == 3 and few["width"] < full["width"], "count does not shrink the rack"
    face_p, meta_p = rack_profile(hexs, pitch=20.0)
    assert np.allclose(np.diff(meta_p["positions"]), 20.0), "uniform pitch not applied"
    face_w, meta_w = rack_profile(hexs, width=180.0)
    assert meta_w["width"] == 180.0 and meta_w["positions"][0] > meta_p["positions"][0] \
        and np.all(np.diff(meta_w["positions"]) > 0), "explicit width not spread"
    linesman = rack_tools(sizes, "pliers")[-1]
    for bad in (lambda: rack_profile(hexs, pitch=5.0), lambda: rack_profile(hexs, width=250.0),
                lambda: rack_profile(hexs, width=20.0), lambda: rack_profile([]),
                lambda: rack_profile(hexs, pitch=30.0),        # pitch-only path: 258 mm > cap
                lambda: rack_profile([linesman] * 8),          # auto spacing: 299 mm > cap
                lambda: rack_profile([{"size": 6.0}])):        # missing name -> ValueError
        try:
            bad()
            raise AssertionError("bad rack_profile input was accepted")
        except ValueError:
            pass
    face_c, meta_c = rack_profile(hexs, retention="cradle")     # hex keys as open cradles
    assert not holes_of(face_c) and meta_c["retentions"] == ["cradle"] * meta_c["n"], "retention override failed"
    face_s, meta_s = rack_profile(rack_tools(sizes, "wrench"), retention="snap")   # wrenches as snap bores
    assert len(holes_of(face_s)) == meta_s["n"], "wrench snap override failed"

    print(f"rack geometry self-checks passed: {len(fams)} families, {total} tools -- "
          f"bores at size + {SOCKET_CLEARANCE} mm, cradles at size + {CRADLE_CLEARANCE} mm, "
          f"webs {WEB} mm, hook band solid to z = {TOP:g}")