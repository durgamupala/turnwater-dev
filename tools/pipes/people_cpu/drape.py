"""Cloth simulation on CPU: a loose garment falls onto the posed body and settles.

Real hide clothes hang from the shoulders and the waist and bridge every hollow;
they do not show the body underneath. This runs Blender's cloth solver for a few
dozen frames against the body as a collider and keeps the settled shape.
"""
import bpy
import numpy as np

LEATHER = {"mass": 0.45, "tension": 45.0, "compression": 45.0, "shear": 25.0, "bending": 6.0, "air": 2.0}
SOFT_HIDE = {"mass": 0.35, "tension": 25.0, "compression": 25.0, "shear": 15.0, "bending": 2.5, "air": 2.0}


def ensure_collider(body_ob):
    if not any(m.type == "COLLISION" for m in body_ob.modifiers):
        body_ob.modifiers.new("collide", "COLLISION")
    c = body_ob.collision
    c.thickness_outer = 0.004
    c.thickness_inner = 0.02
    c.cloth_friction = 8.0
    c.damping = 0.5


def settle(ob, body_ob, pin_w, frames=36, material=LEATHER, shrink=0.0):
    """pin_w: per-vertex pin weight (0..1), same order as ob's vertices. Returns settled coords."""
    ensure_collider(body_ob)
    vg = ob.vertex_groups.new(name="pin")
    for i, w in enumerate(pin_w):
        if w > 0:
            vg.add([i], float(w), "REPLACE")
    mod = ob.modifiers.new("cloth", "CLOTH")
    s = mod.settings
    s.quality = 8
    s.mass = material["mass"]
    s.tension_stiffness = material["tension"]
    s.compression_stiffness = material["compression"]
    s.shear_stiffness = material["shear"]
    s.bending_stiffness = material["bending"]
    s.air_damping = material["air"]
    s.vertex_group_mass = "pin"
    s.pin_stiffness = 1.0
    s.shrink_min = shrink
    cs = mod.collision_settings
    cs.collision_quality = 4
    cs.distance_min = 0.004
    cs.use_self_collision = False
    pc = mod.point_cache
    pc.frame_start = 1
    pc.frame_end = frames
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3)
    ob.modifiers.remove(mod)
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()
    sc.frame_set(1)
    return co
