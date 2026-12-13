"""Offline table for the browser rack configurator (site/rack): dataset + constants + defaults.

The page runs the live geometry -- rack/rack_geom.py, the same module the CLI generator uses --
in Pyodide, so no rack has to be solved ahead of time. What the page cannot get on its own is
the tool-size dataset (rack/sizes.json lives outside the site tree) and the rack_geom constants
it should display, so this script precomputes both into site/rack/table.json, plus the default
layout of every family for the page's starting hints. Regenerate it after changing sizes.json
or rack_geom.py.

`__main__` re-checks the table against a fresh rack_profile run and drives site/rack/rack_web.py
through every family and the parametric knobs -- the same calls the page makes -- so a broken
dataset or a broken web entry point fails here, not in the browser.

    uv run python rack/rack_table.py            # writes ../site/rack/table.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import rack_geom as rg                                        # noqa: E402

OUT = HERE.parent / "site" / "rack" / "table.json"
ABOUT = ("Hand-tool rack dataset and constants for the browser configurator, precomputed offline "
         "by rack/rack_table.py from rack/sizes.json and rack/rack_geom.py. Sizes are nominal "
         "defaults, not measurements of any one user's tools -- retention is empirical: print the "
         "fit coupon (piece B2) before trusting them.")

# the constants the page shows or needs to lay controls out around; read live from the module
CONSTANTS = {name: getattr(rg, name) for name in (
    "TOP", "MAX_WIDTH", "MAX_HEIGHT", "EDGE", "WEB", "DEPTH", "CORNER_R", "SOCKET_DROP",
    "SOCKET_CLEARANCE", "CRADLE_CLEARANCE", "CRADLE_SEAT", "CRADLE_LEN", "FLARE", "FLARE_H",
    "TALL", "SLOT_PITCH", "SLOT_OPEN")}


def build_table(sizes=None):
    """The table as committed: dataset verbatim, constants, and each family's default layout."""
    sizes = sizes or rg.load_sizes()
    defaults = {}
    for name in sizes["families"]:
        _, meta = rg.rack_profile(rg.rack_tools(sizes, name))
        defaults[name] = {"n": meta["n"], "width": round(meta["width"], 1),
                          "height": round(meta["height"], 1), "second_hook": meta["second_hook"]}
    return {"about": ABOUT, "units": sizes["units"],
            "constants": {k.lower(): v for k, v in CONSTANTS.items()},
            "families": sizes["families"], "defaults": defaults}


if __name__ == "__main__":
    table = build_table()
    text = json.dumps(table, indent=1) + "\n"
    assert json.loads(text) == table, "table does not round-trip through JSON"

    # dataset carried verbatim, constants read live from the module
    sizes = rg.load_sizes()
    assert table["families"] == sizes["families"], "families in the table != rack/sizes.json"
    assert table["constants"]["depth"] == rg.DEPTH and table["constants"]["slot_pitch"] == rg.SLOT_PITCH
    assert table["units"] == sizes["units"] == "mm"

    # defaults agree with a fresh rack_profile run, and stay inside the print limits
    for name, fam in sizes["families"].items():
        row = table["defaults"][name]
        _, meta = rg.rack_profile(rg.rack_tools(sizes, name))
        assert (row["n"], round(meta["width"], 1), round(meta["height"], 1)) == \
            (row["n"], row["width"], row["height"]), f"{name}: stale default layout"
        assert row["width"] <= rg.MAX_WIDTH and row["height"] <= rg.MAX_HEIGHT, f"{name}: over the bed"

    # drive the browser entry point the way the page does: every family, every knob
    sys.path.insert(0, str(HERE.parent / "site" / "rack"))
    import rack_web                                             # noqa: E402
    hints = rack_web.load_table(text)
    assert [f["name"] for f in hints["families"]] == list(sizes["families"]), "family list mismatch"
    for name, fam in sizes["families"].items():
        picked = list(range(len(fam["tools"])))
        r = json.loads(rack_web.generate(name, picked))
        assert r["ok"], f"{name}: default generate failed: {r.get('error')}"
        assert len(r["profile"]) == 1 and r["profile"][0]["outer"] and r["meta"]["n"] == len(picked)
        assert round(r["meta"]["width"], 1) == table["defaults"][name]["width"], f"{name}: width drift"
        # retention override (every family also builds as open cradles) + uniform pitch + width,
        # and the guards the page must surface as messages
        assert json.loads(rack_web.generate(name, picked, retention="cradle"))["ok"], \
            f"{name}: cradle override failed"
        assert json.loads(rack_web.generate(name, picked[:1], pitch=25.0))["ok"], f"{name}: pitch failed"
        bad = json.loads(rack_web.generate(name, picked, width=rg.MAX_WIDTH + 30))
        assert not bad["ok"] and bad["error"], f"{name}: over-width rack was accepted"
        bad = json.loads(rack_web.generate(name, []))
        assert not bad["ok"], f"{name}: empty selection was accepted"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {OUT} ({len(text) / 1024:.0f} kB): {len(sizes['families'])} families, "
          f"{sum(len(f['tools']) for f in sizes['families'].values())} tools, "
          f"{len(CONSTANTS)} constants -- table + rack_web self-checks passed")