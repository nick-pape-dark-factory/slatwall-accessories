"""Filament-spool holder (the hook comes from the slathook package).

World frame (as mounted): X = along wall, Y = out of wall (wall face at Y=0), Z = up.
Slot opening spans Z = 0 .. SLOT_OPEN.

A bracket that hangs below a slatwall slot carries a ~1 kg filament spool on a
printed split snap axle: the spool rides on the axle journal and unwinds freely,
and the axle clicks into the bracket from the front -- the same barb/washer/
chamfered-bore mechanism as ptfe/swivel_guide. The wall-side end of the axle
keeps the proven PTFE scale (7.9 pilot / 9.3 barb / 8.4 bore); only the journal
scales with the spool's hub hole, so any spool is one constant away
(SPOOL_HOLE_D -- measure yours; common 200 mm 1 kg spools run ~50-55 mm).

One hook suffices: the body hangs 22 mm below the slot (far under the ~125 mm
two-hook rule) and the spool is centred on X, so nothing twists the bracket
about the wall normal; the forward tip moment is carried by the hook lip,
the same load path the shelves use. A guide eye and a "remaining filament"
window are descoped: on an open wall holder the filament feeds straight off
the spool rim, and an eye on the bracket would sit behind the spool disc.

Outputs (in spool/stl, both print-orientation, no supports):
  spool_bracket.stl   hooks into a slatwall slot and hangs below it. Bore +
                      rear counterbore for the axle. Prints on its side.
  spool_axle.stl      split snap axle: journal for the spool, shoulder that
                      seats on the bracket face, pilot + barb that click
                      through the bore. Prints standing, journal on the bed.
Assembly: hang the bracket, push the axle in from the front until it clicks,
then slide the spool on from the front. To change spools, slide it back off;
the axle stays in the bracket.

Self-check (writes STLs):  python spool/spool_holder.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build123d import *

from slathook import NECK_TOP, hooked_body, on_side
from snapfit import chamfered_bore, snap_axle

# ---------------- spool (defaults: common ~1 kg; measure your spool) ----------------
SPOOL_OD = 200.0           # flange diameter
SPOOL_W = 60.0            # overall width
SPOOL_HOLE_D = 50.0        # hub hole the spool rides on (Prusa hub ~51; many 200 mm spools 50-55)
SPOOL_ROT_CLEARANCE = 0.6  # diametral journal-to-hole clearance so the spool unwinds freely
# ---------------- bracket (swivel_base pattern; bore scale is the proven PTFE one) ----------------
BODY_W = 24.0
BODY_D = 16.0
BODY_TOP = NECK_TOP        # nothing in front of the wall may rise above the neck
BORE_Z = -10.0             # pivot axis, below the slot
BODY_Z0 = BORE_Z - BODY_W / 2
BORE_D = 8.4             # axle bore
CB_D = 11.4              # rear counterbore the barb clicks into
CB_DEPTH = 4.5
BORE_CHAMFER = 1.2        # lead-in chamfer on the bore entry
# ---------------- snap axle ----------------
JOURNAL_D = SPOOL_HOLE_D - SPOOL_ROT_CLEARANCE   # spool bearing surface
JOURNAL_LEN = SPOOL_W + 2.0                      # spool width + margin to slide on
AXLE_D = 7.9                 # pilot through the bracket bore (proven PTFE value)
WASHER_H = 0.6               # shoulder thickness: spool hub clears the bracket face
BARB_SEAT = 0.3              # barb seat rests this far inside the counterbore floor plane
PILOT_LEN = BODY_D - CB_DEPTH + BARB_SEAT
SLIT_W = 2.2                 # lets the barb squeeze through the bore (proven PTFE values)
BARB_D = 9.3
BARB_LEN = 3.0
SLIT_FLOOR = 1.5              # slit stops this far above the shoulder (solid seat)
AXLE_H = JOURNAL_LEN + WASHER_H + PILOT_LEN + BARB_LEN


def spool_bracket() -> Part:
    p = hooked_body(BODY_W, BODY_D, BODY_Z0, BODY_TOP)
    with p:
        # through-bore, lead-in chamfer at both ends; the entry's local -Z must
        # point into the material, so the front face uses (-90, 0, 0)
        chamfered_bore(Location((0, BODY_D, BORE_Z), (-90, 0, 0)),
                       BORE_D, BORE_CHAMFER, BODY_D,
                       Location((0, 0, BORE_Z), (90, 0, 0)))
        # rear counterbore for the barb (Hole is symmetric, so the rotation
        # does not matter -- same call as ptfe_mount.swivel_base)
        with Locations(Location((0, 0, BORE_Z), (-90, 0, 0))):
            Hole(radius=CB_D / 2, depth=CB_DEPTH)
    return p.part


def spool_axle() -> Part:
    """Built in print orientation: journal end on the bed, axle up (+Z)."""
    with BuildPart() as p:
        # journal the spool rides on; bed edge chamfered (no elephant foot)
        Cylinder(JOURNAL_D / 2, JOURNAL_LEN, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chamfer(p.edges().group_by(Axis.Z)[0], length=0.5)
        # shoulder (same diameter as the journal) seats on the bracket face,
        # the pilot clicks through the bore, the barb flares into the rear
        # counterbore, and the slit lets the barb squeeze on the way through
        snap_axle(p, JOURNAL_LEN, shaft_d=AXLE_D, shaft_len=PILOT_LEN,
                  washer_d=JOURNAL_D, washer_h=WASHER_H,
                  barb_d=BARB_D, barb_len=BARB_LEN, slit_w=SLIT_W, slit_floor=SLIT_FLOOR)
    return p.part


def mounted_axle(axle: Part) -> Part:
    """The axle as it sits in a mounted bracket: shoulder seated on the front
    face, pilot in the bore, barb flared inside the rear counterbore."""
    return axle.rotate(Axis.X, 90).translate((0, BODY_D + JOURNAL_LEN + WASHER_H, BORE_Z))


def spool_proxy() -> Part:
    """A stand-in spool (OD x W disc, hub hole) seated on the journal, for
    clearance checks. Mounted orientation."""
    with BuildPart() as p:
        Cylinder(SPOOL_OD / 2, SPOOL_W, align=(Align.CENTER, Align.CENTER, Align.MIN))
        Cylinder(SPOOL_HOLE_D / 2, SPOOL_W + 2, align=(Align.CENTER, Align.CENTER, Align.MIN),
                 mode=Mode.SUBTRACT)
    return p.part.rotate(Axis.X, -90).translate((0, BODY_D + WASHER_H, BORE_Z))


if __name__ == "__main__":
    out = Path(__file__).parent / "stl"
    out.mkdir(exist_ok=True)
    bracket = spool_bracket()
    axle = spool_axle()

    def overlap(a, b) -> float:
        return (a & b).volume

    # ---- bracket: valid, bore through + chamfered entry, counterbore open ----
    assert bracket.is_valid, "bracket invalid"
    probe = Cylinder(0.3, 200, rotation=(90, 0, 0)).moved(Location((0, 0, BORE_Z)))
    assert overlap(bracket, probe) < 1e-3, "bracket bore blocked"
    entry = Cylinder(BORE_D / 2 + 0.3, 0.2, rotation=(90, 0, 0)).moved(
        Location((0, BODY_D - 0.15, BORE_Z)))
    assert overlap(bracket, entry) < 1e-3, "bore entry not chamfered"
    cb = Cylinder(CB_D / 2 - 0.4, CB_DEPTH - 0.4, rotation=(90, 0, 0)).moved(
        Location((0, CB_DEPTH / 2, BORE_Z)))
    assert overlap(bracket, cb) < 1e-3, "rear counterbore missing"
    # nothing in front of the wall rises above the neck (blocks tilt-in)
    above = Box(BODY_W + 20, BODY_D, 30, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
        Location((0, 0, NECK_TOP + 0.01)))
    assert overlap(bracket, above) < 1e-3, "material above the neck in front of the wall"

    # ---- axle: valid, sized as asked, slit splits pilot + barb ----
    assert axle.is_valid, "axle invalid"
    bb = axle.bounding_box()
    assert abs(bb.max.Z - AXLE_H) < 1e-6 and abs(bb.min.Z) < 1e-6, "axle height"
    assert abs(bb.size.X - JOURNAL_D) < 1e-6, "journal is the widest feature"
    assert BARB_D > BORE_D > AXLE_D, "barb must flare past the bore, pilot must clear it"
    slit_len = PILOT_LEN + BARB_LEN - SLIT_FLOOR          # slit runs from the barb tip down
    slit_probe = Cylinder(0.5, slit_len - 0.4).moved(
        Location((0, 0, JOURNAL_LEN + WASHER_H + SLIT_FLOOR + slit_len / 2)))
    assert overlap(axle, slit_probe) < 1e-3, "slit did not cut through pilot + barb"

    # ---- the real mechanism: axle clicked into the bracket bore ----
    fitted = mounted_axle(axle)
    assert overlap(fitted, bracket) < 1e-3, "axle fouls the bracket bore (no clearance fit)"
    # barb seat rests just inside the counterbore floor plane, tip never pokes
    # past the rear face; the flare is what stops the axle being pulled out
    flare_y = BODY_D - PILOT_LEN
    assert 0 < flare_y < CB_DEPTH and flare_y > CB_DEPTH - BARB_SEAT - 1e-6, "barb seat depth"
    assert BODY_D - PILOT_LEN - BARB_LEN > 0, "barb tip pokes past the rear face"

    # ---- spool proxy: rides on the journal, clears bracket and axle ----
    spool = spool_proxy()
    assert overlap(spool, bracket) < 1e-3, "spool fouls the bracket"
    assert overlap(spool, fitted) < 1e-3, "spool hole too tight on the journal"

    # ---- print-orientation fit: bed <= 250x210, height <= 220 ----
    for name, part in (("bracket", on_side(bracket)), ("axle", axle)):
        s = part.bounding_box().size
        assert s.X <= 250 and s.Y <= 210 and s.Z <= 220, f"{name} does not fit the bed"

    # ---- tilt-in: the full hanging outline inserts across the lip range ----
    from shapely.geometry import Polygon
    from slathook import HOOK, LIP_RANGE, hook_profile_pts
    from slathook.tiltsim import can_insert
    outline = Polygon(hook_profile_pts(BODY_D, BODY_Z0, NECK_TOP))
    for lip in LIP_RANGE:
        assert can_insert(outline, lip, cav_top=HOOK["ztop"] + 2) is True, \
            f"tilt-in fails at lip {lip}"

    parts = {"spool_bracket": on_side(bracket), "spool_axle": axle}
    for name, part in parts.items():
        export_stl(part, str(out / f"{name}.stl"))
        s = part.bounding_box().size
        print(f"{name:16s} valid={part.is_valid} vol={part.volume:8.1f} mm3 "
              f"size={s.X:.1f} x {s.Y:.1f} x {s.Z:.1f}")
    print(f"spool {SPOOL_OD:.0f} x {SPOOL_W:.0f} mm, hub hole {SPOOL_HOLE_D:.0f} mm -> "
          f"journal {JOURNAL_D:.1f} mm ({SPOOL_ROT_CLEARANCE:.1f} mm running clearance)")