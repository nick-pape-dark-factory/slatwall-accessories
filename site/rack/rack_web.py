"""Browser entry point (Pyodide): pick a tool family, layout and retention, return the rack face.

The geometry is rack/rack_geom.py -- the same code the CLI generator uses -- copied next to
this file at build time (tools/build_site.py). The tool-size dataset and the rack constants ride
along in table.json (precomputed offline by rack/rack_table.py), so the page needs nothing else
from the repo. Meshing / STL / 3MF happen in JavaScript (site/common/mesh.js).
"""
import json

import rack_geom as rg

_TABLE = None


def load_table(text):
    """Take the committed table.json and hand the page its starting hints: the family list
    (labels, measured dimension, default retention, provenance), the constants and each family's
    default layout."""
    global _TABLE
    _TABLE = json.loads(text)
    return {"constants": _TABLE["constants"], "defaults": _TABLE["defaults"],
            "families": [dict(name=name, label=f["label"], shape=f["shape"], measure=f["measure"],
                              retention=f["retention"], provenance=f["provenance"], n=len(f["tools"]))
                         for name, f in _TABLE["families"].items()]}


def _rings(face, tol=0.05):
    face = face.simplify(tol)
    return {"outer": [list(p) for p in face.exterior.coords[:-1]],
            "holes": [[list(p) for p in r.coords[:-1]] for r in face.interiors]}


def generate(family, picked, pitch=None, width=None, retention=None):
    """The rack face for one family's `picked` tools (indices into the dataset), laid out by
    auto spacing (both knobs None), a uniform `pitch`, or spread over a total `width`;
    `retention` overrides the family default ("snap" closes a bore, "cradle" cuts an open
    pocket). Returns JSON: {"ok": true, "profile": [...], "meta": {...}, "constants": {...}} or
    {"ok": false, "error": "..."} -- the errors are rack_geom's own messages, which say what to
    change (widen the rack, lower the count, ...)."""
    try:
        tools = rg.rack_tools(_TABLE, family)          # family shape + default retention resolved in
        tools = [tools[i] for i in picked]
        face, meta = rg.rack_profile(tools, width=width, pitch=pitch, retention=retention)
    except (KeyError, IndexError, TypeError, ValueError) as e:
        return json.dumps({"ok": False, "error": str(e)})
    meta = {k: meta[k] for k in ("n", "width", "height", "depth", "names", "sizes", "shapes",
                                 "retentions", "second_hook")}
    meta["area"] = float(face.area)
    return json.dumps({"ok": True, "profile": [_rings(face)], "meta": meta,
                       "constants": _TABLE["constants"]})