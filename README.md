# Slatwall accessories

Parametric [build123d](https://github.com/gumyr/build123d) slatwall parts, plus a few standalone
helpers. First set: PTFE tube routing for 3D printers.

**Verified to fit ProSlat carbon fiber slatwall.** The hook was designed from my own measurements
and refined over six printed fit tests. It is **not** a generic 3"-pitch slatwall hook. Print
`hook/fit_test.stl` first to check it on your panel.

## Parts

All STLs are in print orientation, with no supports needed.

| | File | Description |
|---|---|---|
| <img src="docs/img/swivel_base.png" width="160"> | [`ptfe/stl/swivel_base.stl`](ptfe/stl/swivel_base.stl) | Hooks into a slatwall slot and hangs below it. It has a bore with a lead-in chamfer and a rear counterbore for the guide's snap axle. Prints on its side. |
| <img src="docs/img/swivel_guide_5.png" width="160"> | [`ptfe/stl/swivel_guide_5.stl`](ptfe/stl/swivel_guide_5.stl) | Guide block with 5 full sleeves for 4 mm PTFE tube and a split snap axle. Hang the base, then push the axle in from the front until it clicks. It rotates freely, so tubes can leave at any angle. |
| <img src="docs/img/sleeve_2.png" width="160"> | [`ptfe/stl/sleeve_2.stl`](ptfe/stl/sleeve_2.stl) | Standalone bundling sleeve for 2 tubes (not slatwall). |
| <img src="docs/img/sleeve_3.png" width="160"> | [`ptfe/stl/sleeve_3.stl`](ptfe/stl/sleeve_3.stl) | Standalone bundling sleeve for 3 tubes. |
| <img src="docs/img/sleeve_4.png" width="160"> | [`ptfe/stl/sleeve_4.stl`](ptfe/stl/sleeve_4.stl) | Standalone bundling sleeve for 4 tubes. |
| <img src="docs/img/sleeve_5.png" width="160"> | [`ptfe/stl/sleeve_5.stl`](ptfe/stl/sleeve_5.stl) | Standalone bundling sleeve for 5 tubes. |
| <img src="docs/img/fit_test.png" width="160"> | [`hook/fit_test.stl`](hook/fit_test.stl) | Hook fit coupon. It prints in a few minutes; check it seats and doesn't wobble before you print real parts. |
| <img src="docs/img/spool_bracket.png" width="160"> | [`spool/stl/spool_bracket.stl`](spool/stl/spool_bracket.stl) | Filament-spool holder bracket. Hooks into a slatwall slot and hangs below it, with a bore + rear counterbore for the axle's snap barb. Prints on its side. |
| <img src="docs/img/spool_axle.png" width="160"> | [`spool/stl/spool_axle.stl`](spool/stl/spool_axle.stl) | Split snap axle for a ~1 kg spool. The spool rides on the journal and unwinds freely; push the axle in from the front until it clicks. Prints standing, no supports. |
| <img src="docs/img/keeper_usbc.png" width="160"> | [`keepers/stl/keeper_usbc.stl`](keepers/stl/keeper_usbc.stl) | Hanging keeper with 2 chamfered bores for USB-C plug ends. Push the plug in from the front; friction holds it. |
| <img src="docs/img/keeper_lightning.png" width="160"> | [`keepers/stl/keeper_lightning.stl`](keepers/stl/keeper_lightning.stl) | Hanging keeper with 2 bores for Lightning plug ends. |
| <img src="docs/img/keeper_barrel.png" width="160"> | [`keepers/stl/keeper_barrel.stl`](keepers/stl/keeper_barrel.stl) | Hanging keeper with 2 bores for 5.5 × 2.1 mm DC barrel plugs. |
| <img src="docs/img/keeper_sd.png" width="160"> | [`keepers/stl/keeper_sd.stl`](keepers/stl/keeper_sd.stl) | Hanging keeper with 1 flared slot for an SD card. |
| <img src="docs/img/keeper_microsd.png" width="160"> | [`keepers/stl/keeper_microsd.stl`](keepers/stl/keeper_microsd.stl) | Hanging keeper with 2 flared slots for microSD cards. |
| <img src="docs/img/keeper_label.png" width="160"> | [`keepers/stl/keeper_label.stl`](keepers/stl/keeper_label.stl) | Hanging keeper with 1 flared slot for a stack of labels/tags. |
| <img src="docs/img/keeper_fit_test.png" width="160"> | [`keepers/stl/keeper_fit_test.stl`](keepers/stl/keeper_fit_test.stl) | Insert-force coupon for the bore keepers: 9 bores sweeping ±0.3 mm around each connector's shipped bore (nominal + 0.2 mm), so the middle bore of each family is exactly what the keepers ship at. Print it first, find the bore that holds with a firm but one-hand pull, and read that result as an offset on the 0.2 mm fit for your keepers. |
| <img src="docs/img/rack_hex.png" width="160"> | [`rack/stl/rack_hex.stl`](rack/stl/rack_hex.stl) | Hand-tool rack with 9 hex-key sockets (1.5–10 mm, DIN 911). The hex bores also keep the keys from rotating. Prints on its side; the full-width hook band needs no support. |
| <img src="docs/img/rack_bits.png" width="160"> | [`rack/stl/rack_bits.stl`](rack/stl/rack_bits.stl) | Rack for 1/4″ hex driver bits: one socket size (6.35 mm shank) holds a whole bit set by the shank, business end free. |
| <img src="docs/img/rack_driver.png" width="160"> | [`rack/stl/rack_driver.stl`](rack/stl/rack_driver.stl) | Rack for round driver shafts (precision 4 mm, standard 6 mm, heavy/stubby 8 mm). |
| <img src="docs/img/rack_wrench.png" width="160"> | [`rack/stl/rack_wrench.stl`](rack/stl/rack_wrench.stl) | Rack with 10 open cradles for combination wrenches (metric 6–19 mm + SAE 1/4–5/8″). Tools push up from below and rest on the rounded seats. |
| <img src="docs/img/rack_pliers.png" width="160"> | [`rack/stl/rack_pliers.stl`](rack/stl/rack_pliers.stl) | Rack with 3 open cradles for pliers (needle-nose, combination, linesman heads). |
| <img src="docs/img/rack_fit_coupon.png" width="160"> | [`rack/stl/rack_fit_coupon.stl`](rack/stl/rack_fit_coupon.stl) | Retention fit coupon for the rack: 6 sockets + 3 cradle notches sweeping ±0.2 mm (sockets) / ±0.4 mm (cradles) around the shipped clearances — the middle feature of each sweep is exactly what the racks ship at. Print it first, find the feature that holds your tools, and read it as an offset on the clearance. |

PTFE holes are 4.4 mm (a sliding fit for 4 mm OD tube in PETG) at 6.6 mm pitch, chamfered at both ends.

Ready-made PrusaSlicer projects (MK4 Input Shaper, HF0.6 nozzle, Prusament PETG, 2 perimeters,
30% gyroid):

- [`ptfe/slatwall_ptfe_plate.3mf`](ptfe/slatwall_ptfe_plate.3mf): 4× 2-tube, 2× 3-tube, 2× 4-tube and
  4× 5-tube sleeves, plus 4 swivel sets. 0.15 mm layers, about 6 h.
- [`hook/hook_fit_test.3mf`](hook/hook_fit_test.3mf): the fit coupon at 0.40 mm layers.
- [`spool/out/print/spool_plate.3mf`](spool/out/print/spool_plate.3mf): spool bracket + snap axle,
  0.40 mm structural PETG.
- [`keepers/out/print/keepers_plate.3mf`](keepers/out/print/keepers_plate.3mf): the whole keeper
  family — 2× each hanging keeper plus the fit coupon — 0.40 mm layers.
- [`rack/out/print/rack_plate.3mf`](rack/out/print/rack_plate.3mf): all five family racks plus the
  retention fit coupon. 0.20 mm layers.

## Filament spool holder (`spool/`)

A bracket that hangs below a slatwall slot carries a ~1 kg spool on a printed split snap
axle — the same barb/washer/chamfered-bore mechanism as the PTFE swivel guide, at the same
proven scale on the wall side. Hang the bracket, push the axle in from the front until it
clicks, then slide the spool on from the front; it unwinds freely. To change spools, slide
the old one back off — the axle stays in the bracket.

Default set: a 200 mm OD × 60 mm wide spool with a 50 mm hub hole. Common 200 mm 1 kg spools
run 50–55 mm hub holes (the Prusa hub is ~51 mm), so **measure your spool** — every key
dimension is a module constant in [`spool/spool_holder.py`](spool/spool_holder.py), and the
self-checks re-verify the fit at whatever values you set:

```sh
uv run python spool/spool_holder.py    # regenerates both STLs + runs the self-checks
```

- **One hook, not two:** the body hangs 22 mm below the slot — far under the ~125 mm
  two-hook rule — and the spool is centred on the wall, so nothing twists the bracket about
  its normal. The forward tip load rides on the hook lip, the same load path the shelves use.
- **No published load rating (yet):** the sustained-load creep/buckling solve is a separate
  piece ([issue #4](https://github.com/nick-pape-dark-factory/slatwall-accessories/issues/4)).
  PETG creeps under sustained load — this is a shop organizer, not a crane; load-test before
  you trust it, and keep it out of hot sun.
- **Guide eye and "remaining filament" window: descoped.** On an open wall holder the
  filament feeds straight off the spool rim, and an eye on the bracket would sit behind the
  spool disc; a window would need a cover part.
- Print notes: Prusament PETG, 0.40 mm layers, 3 perimeters (structural config). The axle
  prints standing journal-down, the bracket on its side; both are support-free.

## The hook: reuse it for anything

<img src="docs/img/hook_profile.svg" width="380" align="right">

Every part hangs from the same hook profile. Seen from the side it's a thick "Z":

- a flat 8 mm bar through the 10 mm slot, reaching 14.5 mm behind the wall face;
- a 4 mm riser up to 19 mm, leaning forward 0.30 mm per mm of height, like the panel maker's
  own wire hook;
- a 7 mm radius on the lower back corner, so the part can rock in through the slot.

**In other CAD tools**, use the files in [`hook/`](hook/):

| File | What |
|---|---|
| `hook_profile.dxf` / `.svg` | 2D side profile, in mm. Wall face at X=0, slot bottom at Y=0, the wall toward -X. |
| `hook_10mm.step`, `hook_20mm.step` | Bare hook bodies, 10 or 20 mm wide. Union one onto the back of your part: the attach face is Y=0, Z 0..8, with 0.5 mm of overlap. |

**In build123d**, use the `slathook` package:

```python
from slathook import hooked_body, hook_part, on_side, NECK_TOP

p = hooked_body(width=24, body_d=14, z0=-30)   # hook + a block hanging below the slot
with p:
    ...                                       # keep modelling: holes, pockets, etc.
part = on_side(p.part)                        # print orientation: profile flat on the bed

part2 = my_body + hook_part(width=20)          # or fuse the bare hook onto any body
```

Rules for new accessories:

- **Nothing in front of the wall may rise above the bar top (`NECK_TOP`, 8 mm).** It would hit
  the slat above while you tilt the part in, so hang bodies below the slot.
- **Don't fill in the hook.** Solid wedge-shaped hooks won't go in: the face lip has to swing into
  the open space between the bar and the riser.
- For bodies taller than about 125 mm, add a second hook one slot down (`SLOT_PITCH`, 120.65 mm = 4 3/4")
  so the part can't rotate.
- If you change the hook shape, check it with the insertion simulator first:
  `uv run python -m slathook.tiltsim`. It does a 2D search of the tilt-in motion.
  [`slathook/history.py`](slathook/history.py) has every shape tried and what each fit test showed.

## Small-parts keepers (`keepers/`)

Parametric-bore keepers for the things that wander: cable ends, cards, labels. Every keeper
hangs from the standard hook (independent hanging — no new rail geometry to validate), and the
bore diameter is the primary parameter; the number of bores/slots per block is parametric too.

Two retention mechanisms, both extensions of the proven chamfered-bore language:

- **Bore keepers** (USB-C, Lightning, barrel jacks): the plug is pushed into a chamfered
  through-bore from the front and held by friction. The bore starts at the plug's nominal
  cross-section + 0.2 mm — but printed fits are empirical, so print
  [`keeper_fit_test.stl`](keepers/stl/keeper_fit_test.stl) first: it sweeps ±0.3 mm around
  each family's shipped bore (nominal + 0.2 mm; left to right: USB-C, Lightning, barrel,
  three bores each), so the middle bore of each family is exactly the shipped geometry and
  the winning bore reads back as an offset on the 0.2 mm fit for that family.
- **Slot keepers** (SD, microSD, labels/tags): the part stands in an open-top slot with 45°
  lead-in flares, held by slot friction and gravity, protruding far enough to grab.

**Print orientation, and what the coupon does and doesn't measure:** the hanging keepers
print bore-axis-horizontal (on their side), while the coupon prints bore-axis-up like a
sleeve. So the coupon measures ideal roundness, but the keepers' horizontal bores (up to
9.1 mm) can sag slightly at the top of the hole — if your slicer needs it, teardrop the
round tops when extruding, the same guidance `rack/rack_geom.py` gives for its horizontal
holes.

**Print the whole family at once:**
[`keepers_plate.3mf`](keepers/out/print/keepers_plate.3mf) packs 2× each hanging keeper plus
the fit coupon onto one MK4 bed (0.40 mm layers, light-duty config
`tools/prusa/cfg_keepers.ini`); delete the variants you don't need in PrusaSlicer before
slicing.

The loads are light — no FEA rating, unlike the shelf bracket. Rebuild everything with
`uv run python keepers/keeper_gen.py`; its `__main__` re-checks the *built* bore diameters
with mid-depth solid probes (not just the nominal arithmetic), chamfer/flare presence,
walls, and tilt-in for every hanging variant.

## Hand-tool rack (`rack/`)

A parametric socket/cradle rack for hex keys, driver bits, screwdriver shafts, wrenches and
pliers — configurable **in the browser** on the Pages site (`site/rack/`): pick the family and
which tools it carries, the layout (auto spacing, fixed pitch or total width) and the retention
(snap bores vs. open cradles), and it generates the face live and exports STL or a
ready-to-slice 3MF. It runs the same shared geometry the CLI generator uses —
[`rack/rack_geom.py`](rack/rack_geom.py), pure Python, no CAD kernel — in Pyodide. The
tool-size dataset ([`rack/sizes.json`](rack/sizes.json), with provenance per family) and the
module constants are precomputed offline into `site/rack/table.json` with
`uv run python rack/rack_table.py`; the site is assembled by `tools/build_site.py` and deployed
via GitHub Actions.

The browser preview and export are the extruded face only — the verified slathook bar
(`slathook.hook_part`, plus a second hook one slot down when the rack is taller than 125 mm) is
unioned on by the CLI generator [`rack/rack_gen.py`](rack/rack_gen.py), which extrudes the same
face profile and exports the STLs. Slot width/pitch/count/retention are parametric on its CLI:
`uv run python rack/rack_gen.py hex --count 4 --width 120`.

Two retention modes, decided per family in the dataset:

- **Snap sockets** (hex keys, bits, drivers): closed bores at tool size + 0.4 mm, chamfered at
  both ends. The hex bores also keep hex keys from rotating.
- **Open cradles** (wrenches, pliers): round-bottomed U pockets at tool size + 0.8 mm with
  flared mouths; the tool is pushed up from below and rests on the rounded seat (gravity +
  friction).

Retention is empirical, so [`rack_fit_coupon.stl`](rack/stl/rack_fit_coupon.stl) sweeps both
clearances around the shipped defaults — the middle socket/notch of each sweep is exactly the
geometry the racks ship at, and the winning coupon feature reads back as an offset on
`SOCKET_CLEARANCE` / `CRADLE_CLEARANCE`. Until the coupon decides, the sizes are nominal
defaults, not measurements of your tools.

**Print orientation:** the rack prints on its side (`slathook.on_side` — the face stands
vertical, the rack width becomes the print height; keep width ≤ 220 mm so it prints in one
piece, wider racks split into modular tiles). The hook band runs the full face width on
purpose: as a vertical fin it prints support-free, where a narrow centred band would leave the
hook's underside as a ~15 mm horizontal overhang at mid-print. The bore/cradle axes print
horizontally — same note as the keepers: teardrop the round tops when extruding if your
slicer needs it. Rebuild everything with `uv run python rack/rack_gen.py`; its `__main__`
self-checks probe the *built* solids (bores open and built-sized, chamfered entries, cradles
open with walls, hook band solid, nothing above `NECK_TOP` in front of the wall) and run the
tilt-in across the whole lip range before exporting.

## Shelf bracket study (`bracket/`)

A physics-driven search for the strongest shelf bracket per gram of plastic: a small 2D FEA
solver with one-sided wall contact, creep and buckling checks, topology optimization, truss
layout optimization and parameter searches over nine designs (architecture-inspired, optimized,
minimalist and organic). The bracket spans two slots: the hook in one, a rest tab in the next.

- Report: `bracket/report/bracket_study.html` (open in a browser)
- Print-ready winner: `bracket/out/print/hanging_arch_rest.3mf`, the hanging arch, 0.40 mm layers in PETG,
  about 45 g and 14.4 kg safe per bracket (simulated; load-test before trusting it)
- STLs for every design: `bracket/out/bracket_*.stl`

## Shelf generator (`bracket/shelf_gen.py`)

**In the browser:** https://nick-pape.github.io/slatwall-accessories/shelf/ (no install; 3D preview,
STL or ready-to-slice 3MF). It runs the same geometry code (`bracket/shelf_geom.py`) in Pyodide and
looks the design up in a capacity table (`site/shelf/table.json`) instead of solving: the FEA is a
2D profile x width, so safe load and mass scale exactly with width and one solve per depth covers
every width. Rebuild the table after changing the geometry or the FEA with
`uv run python bracket/shelf_table.py`; the site deploys from `site/` via GitHub Actions
(`tools/build_site.py`).

One-piece shelves printed standing (profile on the bed, width = print height), built from three
identical twin-wall ladders with joints only where they overlap. Give it a size; it picks the shape:

```sh
cd bracket
uv run python shelf_gen.py 152.4 101.6 --lip 1.5 --open    # 6" x 4" shelf with a chamfered lip
uv run python shelf_gen.py 215 230                          # the biggest that fits an MK4
```

- **Rating:** a water column over the deck (`--water-cm 20` default, about 2-liter bottles packed
  edge to edge), or a fixed `--load` in kg. Checked for creep, strength, buckling and tip sag.
- **Shapes it chooses between:** an L (deck + short ladder stub, stub length computed) for shallow
  shelves, a 45-degree triangle with its foot on the wall face, and a triangle into the next slot
  once a 45-degree diagonal would reach it. The lightest one that passes wins.
- `variants.py W D` puts the best L and best triangle, with and without the lip, on one plate.

## Layout

```
slathook/   the reusable hook package: hook.py (profile + helpers), tiltsim.py, history.py
hook/       generated hook files: DXF/SVG profile, STEP bodies, fit-test STL + 3MF
ptfe/       PTFE parts: ptfe_mount.py, stl/, print plate 3MF
keepers/    small-parts keepers: keeper_gen.py, stl/, out/print/ print plate 3MF
spool/      filament spool holder: spool_holder.py, stl/, print plate 3MF
rack/       hand-tool rack: shared geometry (rack_geom.py), tool dataset, rack_gen.py,
            stl/ (one rack per family + fit coupon), out/print/ plate 3MF, browser table
bracket/    shelf bracket study: FEA solver, optimizers, designs, report
tools/      make_3mf.py (packs STLs into a PrusaSlicer project), render.py, prusa/*.ini configs
docs/img/   README images
build.py    rebuilds everything
```

## Build

```sh
uv sync
uv run python build.py
```

## Disclaimer

This is an independent hobby project. It isn't affiliated with or endorsed by any slatwall
manufacturer, and it wasn't made from any manufacturer's drawings or files. "ProSlat" is a trademark
of its owner and is used here only to describe what these parts fit. The dimensions are my own
measurements. There is no warranty: test printed parts before hanging anything heavy or valuable on them.
