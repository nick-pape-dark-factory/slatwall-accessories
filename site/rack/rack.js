import { extrude, stl, threemf, download } from "../common/mesh.js";
import { Viewer } from "../common/viewer.js";

const $ = (id) => document.getElementById(id);
const status = (t) => { $("status").textContent = t || ""; $("status").hidden = !t; };
const inch = (mm) => `${(mm / 25.4).toFixed(2)}″`;

// PETG ~1.27 g/cm3; the face is a plain extrusion, so mass ~ area x depth (solid, no infill discount)
const PETG = 1.27e-3;
const viewer = new Viewer($("view"));
let py, ini, T = null, table = null, family = null, current = null;
let layoutMode = "auto", retentionMode = "auto";

// ---- family buttons, built once the table is loaded ----
function selectFamily(name) {
  family = name;
  for (const b of $("fam").children) b.classList.toggle("on", b.dataset.name === name);
  const fam = T.families[name];
  $("fam-note").textContent = `Slots sized by ${fam.measure.toLowerCase()}. Default retention: ` +
    (fam.retention === "snap" ? "snap bores." : "open cradles.");
  $("fam-prov").textContent = fam.provenance;
  $("tools").innerHTML = "";
  fam.tools.forEach((t, i) => {
    const label = document.createElement("label");
    label.style.cssText = "display:flex;gap:6px;align-items:center;font-weight:400;margin:2px 0";
    const box = document.createElement("input");
    box.type = "checkbox"; box.value = i; box.checked = true;
    box.addEventListener("change", schedule);
    label.append(box, document.createTextNode(`${t.name}  (${t.size} mm)`));
    $("tools").appendChild(label);
  });
  // prefill the width control with this family's default layout
  const w = Math.round(table.defaults[name].width);
  for (const k of ["width", "width-r"]) $(k).value = Math.min(+$("width").max, Math.max(+$("width").min, w));
  schedule();
}

// ---- inputs: each slider mirrors a number box; modes are segmented buttons ----
for (const k of ["pitch", "width"]) {
  $(k + "-r").addEventListener("input", () => { $(k).value = $(k + "-r").value; schedule(); });
  $(k).addEventListener("input", () => { $(k + "-r").value = $(k).value; schedule(); });
}
const setLayout = (m) => {
  layoutMode = m;
  for (const [id, on] of [["l-auto", "auto"], ["l-pitch", "pitch"], ["l-width", "width"]])
    $(id).classList.toggle("on", m === on);
  $("f-pitch").hidden = m !== "pitch"; $("f-width").hidden = m !== "width";
  schedule();
};
const setRetention = (m) => {
  retentionMode = m;
  for (const [id, on] of [["r-auto", "auto"], ["r-snap", "snap"], ["r-cradle", "cradle"]])
    $(id).classList.toggle("on", m === on);
  schedule();
};
$("l-auto").onclick = () => setLayout("auto"); $("l-pitch").onclick = () => setLayout("pitch");
$("l-width").onclick = () => setLayout("width");
$("r-auto").onclick = () => setRetention("auto"); $("r-snap").onclick = () => setRetention("snap");
$("r-cradle").onclick = () => setRetention("cradle");
const setView = (m) => { $("v-mount").classList.toggle("on", m === "mounted"); $("v-print").classList.toggle("on", m === "printed"); viewer.setMode(m); };
$("v-mount").onclick = () => setView("mounted"); $("v-print").onclick = () => setView("printed");

const num = (k, lo, hi) => Math.min(hi, Math.max(lo, parseFloat($(k).value) || lo));
function params() {
  const picked = [...$("tools").querySelectorAll("input:checked")].map((c) => +c.value).sort((a, b) => a - b);
  $("count-in").textContent = `${picked.length} of ${T.families[family].tools.length} checked`;
  $("width-in").textContent = layoutMode === "width" ? inch(num("width", 40, 220)) : "";
  return {
    picked,
    pitch: layoutMode === "pitch" ? num("pitch", 8, 60) : null,
    width: layoutMode === "width" ? num("width", 40, 220) : null,
    retention: retentionMode === "auto" ? null : retentionMode,
  };
}

let timer;
function schedule() {
  if (!family) return;
  clearTimeout(timer); timer = setTimeout(run, 120);
}

function stat(v, label) { return `<div class="stat"><b>${v}</b><span>${label}</span></div>`; }

function run() {
  if (!py || !family) return;
  const p = params();
  const t0 = performance.now();
  const r = JSON.parse(py.globals.get("generate")(family, p.picked, p.pitch, p.width, p.retention));
  if (!r.ok) {
    current = null; $("dl-stl").disabled = $("dl-3mf").disabled = true;
    $("stats").innerHTML = `<p class="bad">${r.error}.</p>`;
    return;
  }
  const c = r.constants, m = r.meta;
  // print/mounted frame: X = out from the wall (the extrusion), Y = up, Z = along the wall.
  // (u, v, w) -> (w, v, -u) is a 90-degree turn about Y, so the winding stays right-handed.
  const tris = extrude(r.profile, 0, c.depth, (u, v, w) => [w, v, -u]);
  current = { r, p, tris };
  viewer.show(tris, { wall: { pitch: c.slot_pitch, open: c.slot_open, lip: 4.3 }, keepView: !!run.shown });
  run.shown = true;
  status("");
  const nSnap = m.retentions.filter((x) => x === "snap").length;
  $("stats").innerHTML = [
    stat(`${Math.round(m.width)} × ${Math.round(m.height)} mm`, "face, along-wall × tall"),
    stat(`${m.n}`, `tools (${nSnap ? `${nSnap} sockets` : ""}${nSnap && m.n > nSnap ? ", " : ""}${m.n > nSnap ? `${m.n - nSnap} cradles` : ""})`),
    stat(`≈ ${Math.round(m.area * c.depth * PETG)} g`, "PETG (solid, estimate)"),
    stat(m.second_hook ? "2 hooks" : "1 hook", m.second_hook ? "taller than 125 mm — second hook a slot down" : "hangs from one slot"),
  ].join("");
  $("dl-stl").disabled = $("dl-3mf").disabled = false;
  console.debug(`generated in ${(performance.now() - t0).toFixed(0)} ms`);
}

const fname = () => {
  const m = current.r.meta;
  const ret = current.p.retention ? `_${current.p.retention}` : "";
  return `slatwall_rack_${family}_${m.n}t_${Math.round(m.width)}x${Math.round(m.height)}${ret}`;
};
$("dl-stl").onclick = () => current && download(stl(current.tris, fname()), fname() + ".stl");
$("dl-3mf").onclick = () => current && download(
  threemf([{ name: "rack face", tris: current.tris }], ini, fname()), fname() + ".3mf");

async function boot() {
  try {
    py = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/" });
    status("Loading geometry libraries…");
    await py.loadPackage(["numpy", "shapely"]);
    const files = { "slathook/__init__.py": "../py/slathook/__init__.py", "slathook/profile.py": "../py/slathook/profile.py",
                    "rack_geom.py": "../py/rack_geom.py", "rack_web.py": "rack_web.py" };
    py.FS.mkdirTree("/app/slathook");
    const [tbl, cfg] = await Promise.all([fetch("table.json").then((r) => r.text()), fetch("../common/printer.ini").then((r) => r.text()),
      ...Object.entries(files).map(async ([dst, src]) => py.FS.writeFile("/app/" + dst, await (await fetch(src)).text()))]);
    ini = cfg;
    T = JSON.parse(tbl);
    py.runPython("import sys; sys.path.insert(0, '/app')\nfrom rack_web import load_table, generate");
    table = py.globals.get("load_table")(tbl).toJs({ dict_converter: Object.fromEntries });
    for (const f of table.families) {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = f.label; b.dataset.name = f.name;
      b.onclick = () => selectFamily(f.name);
      $("fam").appendChild(b);
    }
    for (const k of ["width", "width-r"]) $(k).max = Math.min(220, table.constants.max_width);
    selectFamily(table.families[0].name);
    status("Generating…");
    run();
  } catch (e) {
    console.error(e); status("Couldn't start the configurator: " + e.message);
  }
}
boot();