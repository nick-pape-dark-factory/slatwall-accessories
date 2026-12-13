"""Slatwall small-parts keepers: parametric chamfered-bore / slot blocks.

World frame (as mounted): X = along wall, Y = out of wall (wall face at Y=0), Z = up.
Slot opening spans Z = 0 .. SLOT_OPEN.

A keeper is a block hanging below the slot from the standard hook, with one or
more parametric features that retain small parts:

  * bore keepers (USB-C, Lightning, barrel jacks): n chamfered through-bores
    in a row, axis front-to-back. The plug is pushed in from the front and
    held by friction -- the bore is the connector's nominal cross-section plus
    KEEPER_FIT. Retention is empirical, so keeper_fit_test.stl sweeps the fit
    around nominal: print it, push each connector in, keep the bore that holds
    with a firm but one-hand pull.
  * slot keepers (SD, microSD, label/tag): n open-top chamfered slots. The card
    or tag stack stands in its slot, held by slot friction and gravity, and
    protrudes far enough to grab.

Mounting decision: independent hanging -- every keeper carries its own copy of
the verified hook, so the tilt-in stays on the proven profile and there is no
new rail geometry to validate. A common rail can be added later without
changing these parts (they would just hang off it instead of the wall).

Outputs (in keepers/stl), all in print orientation, no supports:
  keeper_usbc.stl       2 bores, USB-C plug (bore = nominal + fit)
  keeper_lightning.stl  2 bores, Lightning plug
  keeper_barrel.stl     2 bores, 5.5 x 2.1 mm DC barrel plug
  keeper_sd.stl         1 slot, SD card
  keeper_microsd.stl    2 slots, microSD cards
  keeper_label.stl       1 slot, label/tag stack
  keeper_fit_test.stl  insert-force coupon: 9 bores (shipped bore -0.3 / 0 /
                        +0.3 for each connector family, left to right: USB-C,
                        Lightning, barrel; the middle bore is exactly the
                        shipped nominal + KEEPER_FIT geometry), prints like a
                        sleeve. The repo treats fit tests as ground truth --
                        this picks the real bore fit.

Self-check (builds, verifies, exports):  python keepers/keeper_gen.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build123d import *
from shapely.geometry import Polygon

from slathook import HOOK, NECK_TOP, LIP_RANGE, hook_profile_pts, hooked_body, on_side
from slathook.tiltsim import can_insert
from snapfit import chamfered_bore

# ---------------- shared ----------------
BODY_D = 14.0        # block depth out from the wall face (proven on the swivel base)
WALL = 2.2           # material around a bore/slot (the proven PTFE sleeve wall)
WEB = 2.4            # material between adjacent bores/slots
BORE_CHAMFER = 1.0   # lead-in chamfer on both bore ends
SLOT_CHAMFER = 0.8   # 45 deg lead-in flare on slot mouths
MIN_WALL = 1.2       # repo minimum wall (3 lines at 0.4 mm nozzle)
# ---------------- connector keepers ----------------
# Nominal plug cross-sections (mm), typical overmould / barrel sizes. Starting
# points only -- the coupon is the ground truth for the printed fit.
CONNECTORS = {
    "usbc": 8.9,       # USB-C plug across the overmould (8.34 mm shell + mould)
    "lightning": 7.0,  # Lightning plug across the overmould
    "barrel": 5.5,     # 5.5 x 2.1 mm DC barrel plug
}
KEEPER_FIT = 0.2      # keeper bore = nominal + this; the coupon sweeps the real fit
COUPON_STEPS = (-0.3, 0.0, 0.3)  # coupon bores around each family's shipped bore
                                 # (nominal + KEEPER_FIT), so the middle bore is
                                 # the exact shipped geometry and a winning bore
                                 # reads back as a fit offset on KEEPER_FIT.
COUPON_LEN = 12.0
# ---------------- slot keepers ----------------
# (width, thickness, slot depth) of the retained part; slot = part + CARD_FIT.
SD_CARD = (24.0, 2.1, 14.0)      # SD card (24 x 32 x 2.1)
MICROSD_CARD = (11.2, 1.0, 9.0)  # microSD card (11 x 15 x 1)
LABEL_TAG = (40.0, 5.0, 12.0)    # label/tag stack: 40 mm tags, up to 5 mm thick
CARD_FIT = 0.5
# ---------------- default counts ----------------
KEEPER_N = dict(usbc=2, lightning=2, barrel=2, sd=1, microsd=2, label=1)


def bore_keeper(n: int, bore_d: float) -> Part:
    """n friction bores in a row, hung from the standard hook. Built mounted."""
    w = (n - 1) * (bore_d + WEB) + bore_d + 2 * WALL
    zc = -(bore_d / 2 + WALL + 3.0)      # bore centre, comfortably below the slot
    z0 = zc - bore_d / 2 - WALL
    p = hooked_body(w, BODY_D, z0, NECK_TOP)
    with p:
        for i in range(n):
            x = (i - (n - 1) / 2) * (bore_d + WEB)
            # explicit exit_loc: the derived placement carries ~1e-15 mm
            # rotation rounding (snapfit.chamfered_bore docstring), so every
            # call site here passes it explicitly, like fit_coupon does.
            chamfered_bore(Location((x, BODY_D, zc), (-90, 0, 0)), bore_d, BORE_CHAMFER, BODY_D,
                           Location((x, 0, zc), (90, 0, 0)))
    return p.part


def slot_cutter(x: float, slot_w: float, slot_t: float, depth: float) -> Part:
    """One slot cutter: straight walls down to SLOT_CHAMFER below the top face,
    then a 45 deg lead-in flare opening past it. Built at slot centre (x, 0)."""
    yc = BODY_D / 2
    secs = [(NECK_TOP - depth, slot_w, slot_t),
            (NECK_TOP - SLOT_CHAMFER, slot_w, slot_t),
            (NECK_TOP, slot_w + 2 * SLOT_CHAMFER, slot_t + 2 * SLOT_CHAMFER),
            (NECK_TOP + 0.5, slot_w + 2 * (SLOT_CHAMFER + 0.5), slot_t + 2 * (SLOT_CHAMFER + 0.5))]
    with BuildPart() as fl:
        for z, sw, st in secs:
            with BuildSketch(Plane.XY.offset(z)):
                with Locations(Location((x, yc, 0))):
                    Rectangle(sw, st)
        loft(ruled=True)   # ruled: smooth lofts of these sections come out inverted
    return fl.part


def slot_keeper(n: int, slot_w: float, slot_t: float, depth: float) -> Part:
    """n open-top slots with 45 deg lead-in flares. Built mounted."""
    pitch = slot_w + 2 * WALL
    w = (n - 1) * pitch + slot_w + 2 * WALL
    z0 = NECK_TOP - depth - WALL         # slot floor, with WALL of material under it
    xs = [(i - (n - 1) / 2) * pitch for i in range(n)]
    p = hooked_body(w, BODY_D, z0, NECK_TOP)
    part = p.part
    for x in xs:
        part = part - slot_cutter(x, slot_w, slot_t, depth)
    return part


def fit_coupon() -> Part:
    """Insert-force retention coupon: one row of chamfered bores sweeping the fit
    around each connector family's *shipped* bore (nominal + KEEPER_FIT), so the
    middle bore of each family is exactly the geometry the keepers ship at -- a
    winning coupon bore reads back directly as an offset on KEEPER_FIT for that
    family. Built bore-axis-up (print orientation), like snapfit.sleeve. Order
    left to right: USB-C, Lightning, barrel -- each at shipped -0.3 / shipped /
    shipped + 0.3 mm.

    The exit_loc is passed explicitly (not derived): the derived placement
    carries ~1e-15 mm rotation rounding, and this file passes it at every
    chamfered_bore call site (see bore_keeper)."""
    bores = [nom + KEEPER_FIT + s for nom in CONNECTORS.values() for s in COUPON_STEPS]
    pitch = max(bores) + WEB
    w = (len(bores) - 1) * pitch + max(bores) + 2 * WALL
    t = max(bores) + 2 * WALL
    with BuildPart() as p:
        Box(w, t, COUPON_LEN, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(p.edges().filter_by(Axis.Z), radius=t / 2 - 0.01)
        fillet(p.edges().group_by(Axis.Z)[-1], radius=0.8)   # far face (top in print)
        chamfer(p.edges().group_by(Axis.Z)[0], length=0.5)   # bed edge: no elephant foot
        for i, d in enumerate(bores):
            x = (i - (len(bores) - 1) / 2) * pitch
            chamfered_bore(Location((x, 0, COUPON_LEN), (0, 0, 0)), d, BORE_CHAMFER, COUPON_LEN,
                           Location((x, 0, 0), (180, 0, 0)))
    return p.part


def tilt_in(z0: float) -> dict:
    """2D tilt-in result for a keeper's Y-Z silhouette (hook + body), across LIP_RANGE."""
    poly = Polygon(hook_profile_pts(BODY_D, z0, NECK_TOP))
    return {L: can_insert(poly, L, cav_top=HOOK["ztop"] + 2) for L in LIP_RANGE}


if __name__ == "__main__":
    out = Path(__file__).parent / "stl"
    out.mkdir(exist_ok=True)

    bore_d = {fam: nom + KEEPER_FIT for fam, nom in CONNECTORS.items()}
    slot_dims = {
        "sd": tuple(v + (CARD_FIT if i < 2 else 0.0) for i, v in enumerate(SD_CARD)),
        "microsd": tuple(v + (CARD_FIT if i < 2 else 0.0) for i, v in enumerate(MICROSD_CARD)),
        "label": tuple(v + (CARD_FIT if i < 2 else 0.0) for i, v in enumerate(LABEL_TAG)),
    }
    mounted = {
        "keeper_usbc": bore_keeper(KEEPER_N["usbc"], bore_d["usbc"]),
        "keeper_lightning": bore_keeper(KEEPER_N["lightning"], bore_d["lightning"]),
        "keeper_barrel": bore_keeper(KEEPER_N["barrel"], bore_d["barrel"]),
        "keeper_sd": slot_keeper(KEEPER_N["sd"], *slot_dims["sd"]),
        "keeper_microsd": slot_keeper(KEEPER_N["microsd"], *slot_dims["microsd"]),
        "keeper_label": slot_keeper(KEEPER_N["label"], *slot_dims["label"]),
    }
    parts = {**{k: on_side(v) for k, v in mounted.items()}, "keeper_fit_test": fit_coupon()}

    def overlap(a, b) -> float:
        return (a & b).volume

    # ---- bore keepers: bores open, chamfered both ends, sized vs the connectors ----
    for fam in CONNECTORS:
        part = mounted[f"keeper_{fam}"]
        assert part.is_valid, f"keeper_{fam} invalid"
        bore = bore_d[fam]
        # bore vs nominal connector dims: the plug must enter, not press on the shell
        assert abs(bore - (CONNECTORS[fam] + KEEPER_FIT)) < 1e-6, f"{fam} bore not nominal+fit"
        assert bore >= CONNECTORS[fam], f"{fam} bore smaller than the plug"
        # bores go through (probe along Y at the bore centre)
        n = KEEPER_N[fam]
        zc = -(bore / 2 + WALL + 3.0)
        for i in range(n):
            x = (i - (n - 1) / 2) * (bore + WEB)
            probe = Cylinder(0.3, 200, rotation=(90, 0, 0)).moved(Location((x, 0, zc)))
            assert overlap(part, probe) < 1e-3, f"{fam} bore {i} blocked"
            # built diameter, not just arithmetic: mid-depth (clear of the
            # 1.0 mm entry chamfers) a solid of bore/2 - 0.1 must fit inside the
            # bore, and a ring straddling bore/2 must hit material --
            # the same way rack_geom checks hole bounds against size + clearance
            at_mid = lambda c: c.moved(Location((x, BODY_D / 2, zc)))
            clear = Cylinder(bore / 2 - 0.1, 1.0, rotation=(90, 0, 0))
            assert overlap(part, at_mid(clear)) < 1e-3, f"{fam} bore {i} undersized"
            ring = at_mid(Cylinder(bore / 2 + 0.1, 1.0, rotation=(90, 0, 0)) - clear)
            assert overlap(part, ring) > 1e-3, f"{fam} bore {i} oversized"
            # chamfered entries: a probe ring just inside each face stays clear
            for yy in (BODY_D - 0.15, 0.15):
                ring = Cylinder(bore / 2 + 0.3, 0.2, rotation=(90, 0, 0)).moved(Location((x, yy, zc)))
                assert overlap(part, ring) < 1e-3, f"{fam} bore {i} entry not chamfered at y={yy}"
        print(f"keeper_{fam:10s} {n} bores: nominal {CONNECTORS[fam]:.1f} mm, "
              f"bore {bore:.1f} mm (fit +{KEEPER_FIT:.1f}), open, chamfered both ends")

    # ---- slot keepers: slots open, flared mouths, solid floors, walls >= MIN_WALL ----
    for fam in ("sd", "microsd", "label"):
        part = mounted[f"keeper_{fam}"]
        assert part.is_valid, f"keeper_{fam} invalid"
        sw, st, depth = slot_dims[fam]
        n = KEEPER_N[fam]
        pitch = sw + 2 * WALL
        assert (BODY_D - st) / 2 >= MIN_WALL, f"keeper_{fam} slot front/back wall too thin"
        assert WALL >= MIN_WALL and WEB >= MIN_WALL, f"keeper_{fam} web too thin"
        for i in range(n):
            x = (i - (n - 1) / 2) * pitch
            # slot interior clear (the card path), floor solid below it
            probe = Box(sw - 0.2, st - 0.2, depth - 1.0).moved(
                Location((x, BODY_D / 2, NECK_TOP - depth / 2 - 0.5)))
            assert overlap(part, probe) < 1e-3, f"keeper_{fam} slot {i} blocked"
            floor = Box(sw - 1.0, st - 1.0, 0.5).moved(
                Location((x, BODY_D / 2, NECK_TOP - depth - WALL / 2)))
            assert overlap(part, floor) > 1e-3, f"keeper_{fam} slot {i} has no floor"
            # 45 deg flare: material is gone just under the top face, beside the slot
            flare = Box(0.2, 0.2, 0.2).moved(
                Location((x + sw / 2 + SLOT_CHAMFER / 2, BODY_D / 2, NECK_TOP - 0.15)))
            assert overlap(part, flare) < 1e-3, f"keeper_{fam} slot {i} mouth not chamfered"
        print(f"keeper_{fam:10s} {n} slots: {sw:.1f} x {st:.1f} mm, {depth:.0f} deep, "
              f"open, flared mouths, solid floors")

    # ---- coupon: 9 bores, open, chamfered both ends, right width ----
    coupon = parts["keeper_fit_test"]
    assert coupon.is_valid, "coupon invalid"
    c_bores = [nom + KEEPER_FIT + s for nom in CONNECTORS.values() for s in COUPON_STEPS]
    # the shipped default must be on the coupon: middle bore of each family is
    # exactly the keeper geometry (nominal + KEEPER_FIT)
    for nom in CONNECTORS.values():
        assert nom + KEEPER_FIT in c_bores, "coupon does not test the shipped fit"
    pitch = max(c_bores) + WEB
    assert abs(coupon.bounding_box().size.X - ((len(c_bores) - 1) * pitch + max(c_bores) + 2 * WALL)) < 1e-6, "coupon width"
    for i, d in enumerate(c_bores):
        x = (i - (len(c_bores) - 1) / 2) * pitch
        probe = Cylinder(0.3, 200).moved(Location((x, 0, 0)))
        assert overlap(coupon, probe) < 1e-3, f"coupon bore {i} blocked"
        # built diameter at mid-depth (clear of the entry chamfers), same
        # solid-probe pattern as the bore keepers above
        clear = Cylinder(d / 2 - 0.1, 1.0).moved(Location((x, 0, COUPON_LEN / 2)))
        assert overlap(coupon, clear) < 1e-3, f"coupon bore {i} undersized"
        ring = (Cylinder(d / 2 + 0.1, 1.0) - Cylinder(d / 2 - 0.1, 1.0)).moved(
            Location((x, 0, COUPON_LEN / 2)))
        assert overlap(coupon, ring) > 1e-3, f"coupon bore {i} oversized"
        for zz in (0.15, COUPON_LEN - 0.15):
            ring = Cylinder(d / 2 + 0.3, 0.2).moved(Location((x, 0, zz)))
            assert overlap(coupon, ring) < 1e-3, f"coupon bore {i} entry not chamfered at z={zz}"
    print(f"keeper_fit_test  {len(c_bores)} bores "
          f"({', '.join(f'{d:.1f}' for d in c_bores)}), open, chamfered both ends, "
          f"middle-of-each-family = shipped fit")

    # ---- tilt-in: every hanging variant, across the whole lip range ----
    tilt_cache = {}
    for fam in list(CONNECTORS) + ["sd", "microsd", "label"]:
        part = mounted[f"keeper_{fam}"]
        z0 = part.bounding_box().min.Z
        assert z0 < 0, f"keeper_{fam} does not hang below the slot"
        if z0 not in tilt_cache:            # identical silhouettes are solved once
            tilt_cache[z0] = tilt_in(z0)
        res = tilt_cache[z0]
        assert all(v is True for v in res.values()), f"keeper_{fam} tilt-in failed: {res}"
        print(f"keeper_{fam:10s} tilt-in: PASS (lips {LIP_RANGE})")

    # ---- nothing IN FRONT of the wall rises above the neck (the hook's own
    # ---- riser climbs behind the wall face, which is fine) ----
    front_zone = Box(400, BODY_D + 1, 400, align=(Align.CENTER, Align.MIN, Align.CENTER))
    for name, part in mounted.items():
        front = part & front_zone
        assert front.bounding_box().max.Z <= NECK_TOP + 1e-6, f"{name} rises above NECK_TOP"

    # ---- export, print orientation ----
    for name, part in parts.items():
        export_stl(part, str(out / f"{name}.stl"))
        bb = part.bounding_box().size
        assert bb.X <= 250 and bb.Y <= 210 and bb.Z <= 220, f"{name} exceeds the bed"
        print(f"{name:16s} valid={part.is_valid} vol={part.volume:8.1f} mm3 "
              f"size={bb.X:.1f} x {bb.Y:.1f} x {bb.Z:.1f}")
