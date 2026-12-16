"""Lights the logo plates. blender -b --python-exit-code 1 --python logo_render.py -- <job.json>

Each job: polys (closed outlines in output pixels, y down), holes by even-odd, size, depth, bevel, rivets [[x, y, r]], maps
(colour, and rough / metal / height in one image), samples, scale, out. Real geometry gives bevels, shadows and occlusion;
the maps from build_logo.py give paint, primer, rust and dents."""
import bpy, json, math, sys
import numpy as np
from mathutils import Vector

def render(job):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; w, h = job["size"]; U = .001
    m = bpy.data.materials.new("plate"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / (w * U), 1 / (h * U), 1); mp.inputs["Location"].default_value = (0, 1, 0); L(geo.outputs["Position"], mp.inputs["Vector"])
    def img(p, data):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.interpolation = "Cubic"; t.extension = "EXTEND"; L(mp.outputs[0], t.inputs[0])
        if data: t.image.colorspace_settings.name = "Non-Color"
        return t
    c = img(job["colour"], False); d = img(job["data"], True); s = nt.nodes.new("ShaderNodeSeparateColor"); L(d.outputs[0], s.inputs[0]); L(c.outputs[0], b.inputs["Base Color"]); L(s.outputs[0], b.inputs["Roughness"]); L(s.outputs[1], b.inputs["Metallic"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1; bp.inputs["Distance"].default_value = job.get("relief", 9) * U; L(s.outputs[2], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    for k, (polys, depth, bevel) in enumerate(job["plates"]):
        cu = bpy.data.curves.new(f"p{k}", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = depth * U / 2; cu.bevel_depth = bevel * U; cu.bevel_resolution = 3; cu.offset = -bevel * U
        for q in polys:
            sp = cu.splines.new("POLY"); sp.points.add(len(q) - 1); sp.use_cyclic_u = True; sp.points.foreach_set("co", np.array([[x * U, -y * U, 0, 1] for x, y in q], np.float32).ravel())
        o = bpy.data.objects.new(f"p{k}", cu); o.location.z = -depth * U / 2 - bevel * U; sc.collection.objects.link(o); cu.materials.append(m)
    for x, y, r in job["rivets"]:
        a = np.linspace(0, 1, 9); prof = [(r * 1.0 * math.sin(t * math.pi / 2), r * .52 * math.cos(t * math.pi / 2)) for t in a]; n = 28; v = [(p * math.cos(6.2832 * i / n), p * math.sin(6.2832 * i / n), z) for p, z in prof for i in range(n)]; f = [(i + j * n, i + (j + 1) * n, (i + 1) % n + (j + 1) * n, (i + 1) % n + j * n) for j in range(8) for i in range(n)]
        me = bpy.data.meshes.new("rivet"); me.from_pydata(v, [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.materials.append(m); o = bpy.data.objects.new("rivet", me); o.scale = (U, U, U); o.location = (x * U, -y * U, 0); sc.collection.objects.link(o)
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = max(w, h) * U; o = bpy.data.objects.new("c", cam); o.location = (w * U / 2, -h * U / 2, 5); sc.collection.objects.link(o); sc.camera = o
    def sun(d, e, col, ang):
        l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new("s", l); o.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    sun((.62, -.62, -.50), job.get("key", 5.2), (1, .87, .70), 1.6); sun((-.8, .35, -.35), .55, (.55, .68, .85), 20)
    wo = bpy.data.worlds.new("w"); sc.world = wo; wo.use_nodes = True; wn = wo.node_tree; bg = wn.nodes["Background"]; tc = wn.nodes.new("ShaderNodeTexCoord"); sep = wn.nodes.new("ShaderNodeSeparateXYZ"); r = wn.nodes.new("ShaderNodeValToRGB"); wn.links.new(tc.outputs["Generated"], sep.inputs[0]); wn.links.new(sep.outputs["Y"], r.inputs[0]); wn.links.new(r.outputs[0], bg.inputs[0])
    r.color_ramp.elements[0].color = (.05, .045, .04, 1); r.color_ramp.elements[1].color = (.46, .52, .58, 1); r.color_ramp.elements[0].position = .0; bg.inputs[1].default_value = job.get("sky", .75)
    sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
    for x in pr.devices: x.use = x.type == "METAL"
    cy = sc.cycles; cy.device = "GPU"; cy.samples = job["samples"]; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 4
    k = job["scale"]; sc.render.resolution_x, sc.render.resolution_y = int(w * k), int(h * k); sc.render.film_transparent = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = job.get("exposure", 0)
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = job["out"]; bpy.ops.render.render(write_still=True); print("lit", job["out"], flush=True)

for j in json.load(open(sys.argv[sys.argv.index("--") + 1])): render(j)
