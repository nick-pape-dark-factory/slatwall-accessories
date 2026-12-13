"""Shared snap-fit + bore primitives, extracted from ptfe/ptfe_mount.py.

The PTFE swivel guide proved this mechanism on the wall: a split snap axle
clicks through a chamfered bore and the barb locks behind the part being
fastened, and rows of chamfered bores bundle tubes. These builders are that
mechanism, parameterized, so new accessories reuse the validated geometry
instead of re-deriving it.

Quick use (all builders work inside an open build123d builder unless noted):

    with BuildPart() as p:
        Box(24, 14, 20)                                   # your body: y=-7..7, z=0..20
        chamfered_bore(Location((0, 7, 10), (-90, 0, 0)),
                      hole_d=8.4, chamfer=1.2, depth=14)  # through-bore, chamfered both ends
        snap_axle(p, base_z=20, shaft_d=7.9, shaft_len=10.2)  # axle up +Z off the top face
    part = p.part

    sleeve(n, hole_d=4.4, pitch=6.6, length=14, wall=2.2)  # standalone bundling sleeve

Print conventions follow ptfe_mount: bed edges chamfered (no elephant foot),
every bore entry chamfered as a lead-in, walls thick enough for three
perimeter lines. Defaults are the proven PTFE values (4.4 mm bores on
6.6 mm pitch for 4 mm tube, 7.9 mm axle with a 9.3 mm barb); override them
for other fits -- retention is empirical, so print a fit test first.

Self-check (writes no files):  python snapfit/snapfit.py
"""
from build123d import *


def snap_axle(part: BuildPart, base_z: float = 0.0, *, shaft_d: float, shaft_len: float,
              washer_d: float = 12.0, washer_h: float = 0.6,
              barb_d: float = 9.3, barb_len: float = 3.0, slit_w: float = 2.2,
              root_fillet: float = 0.5, barb_step: float = 0.8,
              barb_relief: float = 0.9, slit_floor: float = 1.5) -> None:
    """Split snap axle, added to the caller's open builder `part`.

    The washer seat sits on `base_z` and the axle grows up +Z: washer,
    shaft, a root fillet where they meet (stress relief), the barb, and the
    slit that lets the barb squeeze as it passes through a bore. Push the
    axle in from the front until it clicks; the barb flares out behind the
    part being fastened. `shaft_len` is the caller's stack-up (gap +
    material thickness + a bit); the other defaults are the proven PTFE
    swivel values. `part` is passed in so the root fillet can find its edge.
    """
    with Locations((0, 0, base_z)):
        Cylinder(washer_d / 2, washer_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    z0 = base_z + washer_h
    with Locations((0, 0, z0 - 0.01)):
        Cylinder(shaft_d / 2, shaft_len + 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN))
    root = [e for e in part.edges().filter_by(GeomType.CIRCLE)
            if abs(e.center().Z - z0) < 0.02 and abs(e.radius - shaft_d / 2) < 0.01]
    fillet(root, radius=root_fillet)
    zb = z0 + shaft_len
    # explicit-profile revolve: the pending-sketch route (BuildSketch + revolve)
    # doesn't cross function boundaries, so it can't be used from a helper
    barb_face = Face(Wire.make_polygon(
        [Vector(0, 0, zb), Vector(barb_d / 2, 0, zb), Vector(barb_d / 2, 0, zb + barb_step),
         Vector(shaft_d / 2 - barb_relief, 0, zb + barb_len), Vector(0, 0, zb + barb_len)],
        close=True))
    revolve(barb_face, axis=Axis.Z)
    with Locations((0, 0, zb + barb_len)):
        Box(slit_w, barb_d + 2, shaft_len + barb_len - slit_floor,
            align=(Align.CENTER, Align.CENTER, Align.MAX), mode=Mode.SUBTRACT)


def chamfered_bore(entry: Location, hole_d: float, chamfer: float, depth: float,
                  exit_loc: Location | None = None) -> None:
    """Through-bore with a lead-in chamfer at both ends, cut from the
    caller's open builder.

    `entry` sits on the near face and drills `depth` along its -Z; a 90 deg
    countersink of `chamfer` width softens both entries so the mating part
    finds the hole. `exit_loc` is the far-face Location with the drill
    direction reversed; it is derived from `entry` + `depth` when omitted.
    Pass it explicitly when bit-identical output matters -- the derived
    placement carries ~1e-15 mm rotation rounding.
    """
    r = hole_d / 2
    cs_r = r + chamfer
    with Locations(entry):
        CounterSinkHole(radius=r, counter_sink_radius=cs_r, depth=depth, counter_sink_angle=90)
    if exit_loc is None:
        exit_loc = (entry * Location((0, 0, -depth))) * Rotation(180, 0, 0)
    with Locations(exit_loc):
        CounterSinkHole(radius=r, counter_sink_radius=cs_r, depth=0.01, counter_sink_angle=90)


def sleeve(n: int, hole_d: float, pitch: float, length: float, wall: float,
           bore_chamfer: float = 0.8, edge_chamfer: float = 0.5,
           top_fillet: float = 0.8) -> Part:
    """Standalone bundling sleeve: `n` chamfered bores in a row, built
    tube-axis-up (print orientation), like ptfe_mount's sleeve_N parts.

    The block is `hole_d + 2*wall` thick with fully-rounded sides, a
    `top_fillet` on the far face and a small chamfer on the bed edge.
    Returns the part; the detail defaults are the proven PTFE values.
    """
    w = (n - 1) * pitch + hole_d + 2 * wall
    t = hole_d + 2 * wall
    with BuildPart() as p:
        Box(w, t, length, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(p.edges().filter_by(Axis.Z), radius=t / 2 - 0.01)
        fillet(p.edges().group_by(Axis.Z)[-1], radius=top_fillet)
        chamfer(p.edges().group_by(Axis.Z)[0], length=edge_chamfer)
        for i in range(n):
            x = (i - (n - 1) / 2) * pitch
            chamfered_bore(Location((x, 0, length), (0, 0, 0)), hole_d, bore_chamfer, length,
                           Location((x, 0, 0), (180, 0, 0)))
    return p.part


if __name__ == "__main__":
    HOLE_D, PITCH, CHAMFER = 4.4, 6.6, 0.8          # proven PTFE tube values
    BORE_D, BORE_CHAMFER = 8.4, 1.2                  # swivel-base bore
    AXLE_D, WASHER_H, BARB_D, BARB_LEN = 7.9, 0.6, 9.3, 3.0

    def overlap(a, b) -> float:
        return (a & b).volume

    # sleeves: n bores in a row, all the way through, chamfered both ends
    for n in (2, 3, 4, 5):
        s = sleeve(n, HOLE_D, PITCH, 14.0, 2.2)
        assert s.is_valid, f"sleeve_{n} invalid"
        bb = s.bounding_box().size
        assert abs(bb.X - ((n - 1) * PITCH + HOLE_D + 4.4)) < 1e-6, f"sleeve_{n} width"
        assert abs(bb.Y - (HOLE_D + 4.4)) < 1e-6 and abs(bb.Z - 14.0) < 1e-6, f"sleeve_{n} depth/height"
        for i in range(n):
            x = (i - (n - 1) / 2) * PITCH
            probe = Cylinder(0.3, 200).moved(Location((x, 0, 0)))
            assert overlap(s, probe) < 1e-3, f"sleeve_{n} bore {i} blocked"
            for zz in (0.15, 13.85):     # a chamfered entry leaves this probe clear
                ring = Cylinder(HOLE_D / 2 + 0.3, 0.2).moved(Location((x, 0, zz)))
                assert overlap(s, ring) < 1e-3, f"sleeve_{n} bore {i} entry not chamfered at z={zz}"
        print(f"sleeve_{n}: {n} bores through, chamfered both ends, valid")

    # snap axle on its own: valid solid, slit splits shaft + barb, sized as asked
    SHAFT_LEN = 10.2
    with BuildPart() as axle_b:
        snap_axle(axle_b, 0.0, shaft_d=AXLE_D, shaft_len=SHAFT_LEN)
    axle = axle_b.part
    assert axle.is_valid, "snap axle invalid"
    bb = axle.bounding_box()
    assert abs(bb.min.Z) < 1e-6 and abs(bb.max.Z - (WASHER_H + SHAFT_LEN + BARB_LEN)) < 1e-6, "axle height"
    slit_probe = Cylinder(0.5, 11.7).moved(Location((0, 0, 8.05)))   # inside the slit gap
    assert overlap(axle, slit_probe) < 1e-3, "slit did not cut through shaft + barb"
    print("snap axle: valid, slit splits the barb, root fillet applied")

    # the real mechanism: axle clicked through a chamfered plate bore.
    # Washer seats on the front face, shaft slides through the bore with
    # clearance, barb flares out behind it (barb > bore > shaft).
    PLATE_T = 14.0
    with BuildPart() as plate_b:
        Box(24.0, 24.0, PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chamfered_bore(Location((0, 0, PLATE_T), (0, 0, 0)), BORE_D, BORE_CHAMFER, PLATE_T,
                       Location((0, 0, 0), (180, 0, 0)))
    plate = plate_b.part
    assert plate.is_valid, "demo plate invalid"
    assert BARB_D > BORE_D > AXLE_D, "barb must flare past the bore, shaft must clear it"
    with BuildPart() as fitted_b:
        snap_axle(fitted_b, -WASHER_H, shaft_d=AXLE_D, shaft_len=PLATE_T + 0.3)
    fitted = fitted_b.part
    assert fitted.is_valid, "fitted axle invalid"
    assert overlap(fitted, plate) < 1e-3, "axle fouls the plate bore (no clearance fit)"
    print("snap axle fit: slides through the bore, washer seats, barb clears the back face")

    # chamfered_bore with a derived exit location (the auto path)
    with BuildPart() as auto:
        Box(20.0, 10.0, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN))   # y=-5..5
        chamfered_bore(Location((0, 5, 5), (-90, 0, 0)), HOLE_D, CHAMFER, 10.0)
    assert auto.part.is_valid, "auto-exit bore plate invalid"
    probe = Cylinder(0.3, 200, rotation=(90, 0, 0)).moved(Location((0, 0, 5)))
    assert overlap(auto.part, probe) < 1e-3, "auto-exit bore blocked"
    for yy in (-4.85, 4.85):     # a chamfered entry leaves this probe clear
        ring = Cylinder(HOLE_D / 2 + 0.3, 0.2, rotation=(90, 0, 0)).moved(Location((0, yy, 5)))
        assert overlap(auto.part, ring) < 1e-3, f"auto-exit bore entry not chamfered at y={yy}"
    print("chamfered_bore: derived exit works, bore through, chamfered both ends")