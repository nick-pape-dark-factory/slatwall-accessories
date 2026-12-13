"""Rebuild everything:  uv run python build.py

  hook/   reusable hook: profile (DXF/SVG), STEP bodies, fit-test STL + 3MF
  ptfe/   PTFE parts: STLs + print plate 3MF
  spool/  filament spool holder: STLs + print plate 3MF
  keepers/ small-parts keepers: STLs + print plate 3MF
  rack/   hand-tool rack: STLs + print plate 3MF
  docs/   README preview images
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable


def run(*args):
    print("+", " ".join(map(str, args)), flush=True)
    subprocess.run([PY, *map(str, args)], cwd=ROOT, check=True)


run("-m", "slathook")
run("ptfe/ptfe_mount.py")
p = "ptfe/stl/"
run("tools/make_3mf.py", "ptfe/slatwall_ptfe_plate.3mf", "tools/prusa/cfg.ini",
    p + "sleeve_2.stl:4", p + "sleeve_3.stl:2", p + "sleeve_4.stl:2", p + "sleeve_5.stl:4",
    p + "swivel_base.stl:4", p + "swivel_guide_5.stl:4")
run("tools/make_3mf.py", "hook/hook_fit_test.3mf", "tools/prusa/cfg_fit.ini", "hook/fit_test.stl:1")
run("spool/spool_holder.py")
run("tools/make_3mf.py", "spool/out/print/spool_plate.3mf", "tools/prusa/cfg_spool.ini",
    "spool/stl/spool_bracket.stl:1", "spool/stl/spool_axle.stl:1")
k = "keepers/stl/"
run("keepers/keeper_gen.py")
run("tools/make_3mf.py", "keepers/out/print/keepers_plate.3mf", "tools/prusa/cfg_keepers.ini",
    *(f"{k}keeper_{n}.stl:2" for n in ("usbc", "lightning", "barrel", "sd", "microsd", "label")),
    f"{k}keeper_fit_test.stl:1")
r = "rack/stl/"
run("rack/rack_gen.py")
run("tools/make_3mf.py", "rack/out/print/rack_plate.3mf", "tools/prusa/cfg_rack.ini",
    *(f"{r}rack_{n}.stl:1" for n in ("hex", "bits", "driver", "wrench", "pliers")),
    f"{r}rack_fit_coupon.stl:1")
run("tools/render.py", "docs/img", "hook/fit_test.stl@mounted", p + "swivel_base.stl@mounted",
    p + "swivel_guide_5.stl", *(f"{p}sleeve_{n}.stl" for n in (2, 3, 4, 5)),
    "spool/stl/spool_bracket.stl@mounted", "spool/stl/spool_axle.stl",
    *(f"{k}keeper_{n}.stl@mounted" for n in ("usbc", "lightning", "barrel", "sd", "microsd", "label")),
    f"{k}keeper_fit_test.stl",
    *(f"{r}rack_{n}.stl@mounted" for n in ("hex", "bits", "driver", "wrench", "pliers")),
    f"{r}rack_fit_coupon.stl")
