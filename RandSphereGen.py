"""Generate random non-overlapping ellipsoids in a box, record the volume
fraction, cut the box with a thin slab and render the cross-section.

Run headless (tested on Blender 5.3):
    blender -b -P RandSphereGen.py -- --out pics --domain 2 --scale 0.1 1 --runs 50
"""
import argparse
import os
import sys
from random import uniform

import bmesh
import bpy
from mathutils import Vector

SPHERES = "Spheres"
SLAB = "SectionSlab"
RESOLUTION = 512


def get_collection(name):
    coll = bpy.data.collections.get(name)
    if not coll:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def remove_object(name):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob)


class RandomSpheres:

    def __init__(self, domain=1, scale=(1, 1), count=200, only_spheres=False):
        self.domain = domain
        self.scale = scale
        self.count = count
        self.only_spheres = only_spheres
        self.spheres = []

        # clear spheres from a previous run
        self.collection = get_collection(SPHERES)
        for ob in list(self.collection.objects):
            bpy.data.objects.remove(ob)

        # unit UV sphere mesh, shared by every ellipsoid
        mesh = bpy.data.meshes.get("UnitSphere")
        if not mesh:
            mesh = bpy.data.meshes.new("UnitSphere")
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1)
            bm.to_mesh(mesh)
            bm.free()
        self.mesh = mesh

        # wireframe box showing the domain (viewport only)
        box = bpy.data.objects.get("BoundBOX")
        if not box:
            box_mesh = bpy.data.meshes.new("BoundBOX")
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=2)
            bm.to_mesh(box_mesh)
            bm.free()
            box = bpy.data.objects.new("BoundBOX", box_mesh)
            box.display_type = 'WIRE'
            box.hide_select = True
            box.hide_render = True
            bpy.context.scene.collection.objects.link(box)
        box.scale = domain * Vector((1, 1, 1))

    def random_sphere(self, sphere):
        if self.only_spheres:
            scale = uniform(*self.scale) * Vector((1, 1, 1))
        else:
            scale = Vector([uniform(*self.scale) for _ in "xyz"])
        scale = Vector([min(s, self.domain) for s in scale])
        dom = self.domain - max(scale)
        sphere.scale = scale
        sphere.location = Vector([uniform(-dom, dom) for _ in "xyz"])

    def populate(self):
        self.spheres = []
        for i in range(self.count):
            sphere = bpy.data.objects.new("Sphere", self.mesh)
            self.random_sphere(sphere)
            self.spheres.append(sphere)

    def within_touch(self, s1, s2):
        # bounding spheres overlap? return the vector that moves s1 clear of s2
        r1, r2 = max(s1.scale), max(s2.scale)
        d = s2.location - s1.location
        if d.length <= 0.0001:  # same position
            return Vector((r1, r1, r1))
        if d.length < r1 + r2:
            d.length = r1 + r2 - d.length
            return -d
        return Vector()

    def checkbounds(self, sphere, fix):
        loc = sphere.location + fix
        lim = self.domain - max(sphere.scale)
        return Vector([min(max(v, -lim), lim) for v in loc])

    def adjust(self, tries_per_sphere=250):
        tries = 0
        r_count = 0
        pending = self.spheres[::-1]
        arranged = [pending.pop()] if pending else []
        sphere = pending.pop() if pending else None

        while sphere and tries < tries_per_sphere * self.count:
            tries += 1
            fix = Vector()
            for other in arranged:
                fix += self.within_touch(sphere, other)
            if fix.length == 0:
                arranged.append(sphere)
                r_count = 0
                sphere = pending.pop() if pending else None
            elif fix.length < 0.0001 or r_count > tries_per_sphere / 2:
                r_count = 0
                self.random_sphere(sphere)
            else:
                sphere.location = self.checkbounds(sphere, fix)
                r_count += 1

        # spheres that never found a free spot are dropped
        unplaced = ([sphere] if sphere else []) + pending
        for s in unplaced:
            bpy.data.objects.remove(s)
        for s in arranged:
            self.collection.objects.link(s)
        self.spheres = arranged

    def volume_fraction(self):
        # mesh volume (not 4/3*pi*abc) so it matches the rendered geometry
        bm = bmesh.new()
        bm.from_mesh(self.mesh)
        unit_vol = bm.calc_volume()
        bm.free()
        vol = sum(unit_vol * s.scale.x * s.scale.y * s.scale.z for s in self.spheres)
        return vol / (2 * self.domain) ** 3


def setup_render(domain):
    scene = bpy.context.scene
    # anything already in the scene (e.g. the default cube) would occlude the slab
    for ob in scene.objects:
        ob.hide_render = True
    cam = bpy.data.objects.get("SectionCam")
    if not cam:
        cam = bpy.data.objects.new("SectionCam", bpy.data.cameras.new("SectionCam"))
        scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2 * domain  # box fills the frame exactly
    cam.data.clip_end = 10 * domain
    cam.location = (0, 0, 5 * domain)
    cam.rotation_euler = (0, 0, 0)
    scene.camera = cam

    # flat white slab on a black background: black pixels = particle sections
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'FLAT'
    scene.display.shading.color_type = 'SINGLE'
    scene.display.shading.single_color = (1, 1, 1)
    scene.view_settings.view_transform = 'Standard'
    if not scene.world:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0, 0, 0)
    scene.render.resolution_x = scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'


def make_section(domain, spheres_collection, z):
    """Thin slab at height z with the spheres boolean-subtracted from it."""
    remove_object(SLAB)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    mesh = bpy.data.meshes.new(SLAB)
    bm.to_mesh(mesh)
    bm.free()
    slab = bpy.data.objects.new(SLAB, mesh)
    slab.location = (0, 0, z)
    slab.scale = (2 * domain, 2 * domain, domain * 1e-3)
    bpy.context.scene.collection.objects.link(slab)

    mod = slab.modifiers.new(name="cut", type='BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.operand_type = 'COLLECTION'
    mod.collection = spheres_collection

    # bake the boolean so the spheres can be hidden from the render
    depsgraph = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(slab.evaluated_get(depsgraph))
    slab.modifiers.clear()
    slab.data = baked
    bpy.data.meshes.remove(mesh)
    spheres_collection.hide_render = True
    return slab


def run(out, domain, scale, runs, count, only_spheres):
    os.makedirs(out, exist_ok=True)
    setup_render(domain)
    volfrac = []
    for i in range(runs):
        rs = RandomSpheres(domain, scale, count, only_spheres)
        rs.populate()
        rs.adjust()
        rs.collection.hide_render = False
        # uniform section height: area fraction == volume fraction only in expectation over the box
        make_section(domain, rs.collection, uniform(-domain, domain))
        volfrac.append(rs.volume_fraction())
        bpy.context.scene.render.filepath = os.path.join(out, "img%d.png" % i)
        bpy.ops.render.render(write_still=True)
        print("%d/%d  spheres=%d  vf=%.4f" % (i + 1, runs, len(rs.spheres), volfrac[-1]))

    with open(os.path.join(out, "volfrac"), "w") as f:
        f.writelines("%r\n" % v for v in volfrac)
    print("Operation complete.")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="blender -b -P RandSphereGen.py --")
    p.add_argument("--out", default="pics", help="output folder for images and volfrac")
    p.add_argument("--domain", type=float, default=2, help="half-width of the box")
    p.add_argument("--scale", type=float, nargs=2, default=[0.1, 1], help="min/max semi-axis")
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--count", type=int, default=200, help="ellipsoids to try to place")
    p.add_argument("--only-spheres", action="store_true")
    a = p.parse_args(argv)
    run(a.out, a.domain, a.scale, a.runs, a.count, a.only_spheres)
