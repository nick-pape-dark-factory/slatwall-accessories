"""Render STL previews for the README (OpenGL via trimesh/pyglet; opens a window briefly).

    render.py OUT_DIR part.stl[@mounted] ...

`@mounted` turns a hooked part from its print orientation (on its side) back to how it hangs.
Without a GL stack (CI sandboxes etc.) it falls back to a shaded matplotlib render.
"""
import io, sys
from pathlib import Path
import numpy as np, trimesh

def render_gl(m):
    m.visual.face_colors = [240, 140, 50, 255]
    s = m.scene()
    s.set_camera(angles=(np.radians(55), 0, np.radians(35)), distance=m.scale * 1.25)
    return s.save_image(resolution=(360, 360), visible=True)

def render_mpl(m):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    light = np.array([0.4, -0.7, 0.6]); light /= np.linalg.norm(light)
    shade = 0.55 + 0.45 * np.clip(m.face_normals @ light, 0, 1)
    base = np.array([240, 140, 50]) / 255
    fig = plt.figure(figsize=(3.6, 3.6), dpi=100)
    ax = fig.add_subplot(111, projection="3d")
    pc = Poly3DCollection(m.vertices[m.faces], edgecolor="none")
    pc.set_facecolors(shade[:, None] * base[None, :])
    ax.add_collection3d(pc)
    b = m.bounds
    ax.set_box_aspect(b[1] - b[0])
    ax.set_xlim(b[0][0], b[1][0]); ax.set_ylim(b[0][1], b[1][1]); ax.set_zlim(b[0][2], b[1][2])
    ax.view_init(elev=35, azim=-55)
    ax.set_axis_off()
    fig.tight_layout(pad=0)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for arg in sys.argv[2:]:
    f, _, how = arg.partition("@")
    f = Path(f)
    m = trimesh.load(f)
    if how == "mounted":                     # undo slathook.on_side (rotate +90 about Y)
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(-90), [0, 1, 0]))
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(180), [0, 0, 1]))
    m.apply_translation(-m.bounds.mean(axis=0))
    try:
        png = render_gl(m)
    except Exception as e:
        print(f"{f.stem}: no GL ({e}); matplotlib fallback", file=sys.stderr)
        png = render_mpl(m)
    (out / f"{f.stem}.png").write_bytes(png)
    print("rendered", f.stem)
