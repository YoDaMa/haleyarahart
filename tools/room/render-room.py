#!/usr/bin/env python3
"""Path-traces the room behind the viewer's Gallery view.

A real room, built to scale in Blender and rendered with Cycles: a white
plaster wall with a moulded skirting board, an oak floor laid in chevrons
(point de Hongrie), gallery spotlights on a ceiling track, a skylight and a
window to one side with low sun through it. The page hangs the painting, its frame and its label on
the rendered wall.

    pip install bpy pillow
    python3 tools/room/render-room.py wide  out.png [--samples 256] [--scale 1]
    python3 tools/room/render-room.py tall  out.png

"wide" is the picture for landscape screens, "tall" the one for phones. The
numbers the stylesheet needs (where the floor meets the wall, how tall the
skirting board is) are printed at the end and belong in .room in style.css.

Wood: any seamless oak photo texture set works (colour, roughness, normal),
named in WOOD below. The ones used are listed in tools/room/README.md.
"""
import argparse
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'textures')        # where the wood photos are (see fetch-textures.sh)
EXPOSURE = -1.95
scene = None

# ---------------------------------------------------------------- the room
# metres; the gallery wall is the plane y = 0, the room runs back to y = -DEPTH
WIDTH, DEPTH, HEIGHT = 12.0, 7.5, 3.6
PLANK = 0.09            # plank width
BAND = 0.44             # width of one band of chevron
SKIRT = 0.15            # skirting board height

# what the camera frames, measured on the gallery wall
LAYOUTS = {
    #        picture px      wall height seen   floor share of the picture
    'wide': dict(px=(3840, 1440), frame_h=3.3, floor=0.25),
    'tall': dict(px=(1440, 1800), frame_h=3.3, floor=0.18),
}
EYE, STAND = 1.25, 3.7  # camera height, and its distance from the wall



def start():
    """An empty scene. render-frame.py builds the same room to light the frames."""
    global scene
    random.seed(4)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    return scene


def build():
    floor(); shell(); skirting(); lights()


def obj_from_bmesh(name, bm, smooth=False):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    return ob


def quad(bm, a, b, c, d):
    return bm.faces.new([bm.verts.new(a), bm.verts.new(b), bm.verts.new(c), bm.verts.new(d)])


# -- materials

def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes['Principled BSDF']


def plaster(name, colour, rough=0.9, bump=0.012):
    m, nt, b = principled(name)
    b.inputs['Base Color'].default_value = (*colour, 1)
    b.inputs['Roughness'].default_value = rough
    # the faint stipple a paint roller leaves, and slow unevenness in the plaster
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 900; n1.inputs['Detail'].default_value = 3
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 1.6; n2.inputs['Detail'].default_value = 2
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'ADD'
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.6
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump * 8; bp.inputs['Distance'].default_value = 0.0015
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    nt.links.new(n2.outputs['Fac'], mul.inputs[0])
    nt.links.new(n1.outputs['Fac'], mix.inputs[0])
    nt.links.new(mul.outputs[0], mix.inputs[1])
    nt.links.new(mix.outputs[0], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# Poly Haven's Oak Veneer 01 (CC0): a sheet 1.83 m square, the grain running up it
WOOD = {'colour': 'wood_diff.jpg', 'rough': 'wood_rough.jpg', 'normal': 'wood_nor_gl.jpg', 'size': 1.83}


def oak():
    """Each plank shows its own stretch of the wood photo (its UVs are set in
    floor()), in its own tone, with rounded edges."""
    m, nt, b = principled('oak')
    attr = nt.nodes.new('ShaderNodeAttribute'); attr.attribute_name = 'tone'; attr.attribute_type = 'GEOMETRY'
    have = all(os.path.exists(os.path.join(TEX, WOOD[k])) for k in ('colour', 'rough', 'normal'))
    uv = nt.nodes.new('ShaderNodeUVMap')
    if have:
        def img(key, data=False):
            n = nt.nodes.new('ShaderNodeTexImage')
            n.image = bpy.data.images.load(os.path.join(TEX, WOOD[key]))
            if data:
                n.image.colorspace_settings.name = 'Non-Color'
            nt.links.new(uv.outputs['UV'], n.inputs['Vector'])
            return n
        col, rgh, nor = img('colour'), img('rough', True), img('normal', True)
        colour_out, rough_out = col.outputs['Color'], rgh.outputs['Color']
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.55
        nt.links.new(nor.outputs['Color'], nm.inputs['Color'])
        normal_out = nm.outputs['Normal']
    else:
        # no photo textures to hand: a stand-in grain, so the scene can still be checked
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 28, 1)
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 8
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (0.50, 0.33, 0.17, 1); ramp.color_ramp.elements[1].color = (0.74, 0.55, 0.34, 1)
        nt.links.new(uv.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
        colour_out, rough_out, normal_out = ramp.outputs['Color'], None, None
    # plank to plank: lighter and darker, a little warmer and cooler
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = 1.0
    val = nt.nodes.new('ShaderNodeMapRange'); val.inputs['To Min'].default_value = 0.86; val.inputs['To Max'].default_value = 1.24
    hue = nt.nodes.new('ShaderNodeMapRange'); hue.inputs['To Min'].default_value = 0.497; hue.inputs['To Max'].default_value = 0.515
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(attr.outputs['Vector'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['X'], val.inputs['Value']); nt.links.new(sep.outputs['Y'], hue.inputs['Value'])
    nt.links.new(val.outputs['Result'], hsv.inputs['Value']); nt.links.new(hue.outputs['Result'], hsv.inputs['Hue'])
    nt.links.new(colour_out, hsv.inputs['Color'])
    nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    # a matt oiled finish
    if rough_out:
        rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.24; rr.inputs['To Max'].default_value = 0.52
        nt.links.new(rough_out, rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = 0.45
    bev = nt.nodes.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = 0.001
    if normal_out:
        nt.links.new(normal_out, bev.inputs['Normal'])
    nt.links.new(bev.outputs['Normal'], b.inputs['Normal'])
    return m


# -- geometry

def floor():
    """Chevron parquet: bands running away from the visitor, each a stack of
    planks cut at 45 degrees, mirrored from band to band. Every plank is its
    own thin board with a hair of a gap around it."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    tone = bm.faces.layers.float_vector.new('tone')
    pitch = PLANK * math.sqrt(2)            # a plank's length along the band
    length = BAND * math.sqrt(2)            # its true length
    gap, thick, t = 0.0009, 0.004, WOOD['size']
    nb = int(WIDTH / BAND) + 2
    for i in range(-nb // 2, nb // 2 + 1):
        x0 = i * BAND                       # a join on the room's centre line
        s = 1 if i % 2 == 0 else -1
        y = -DEPTH - BAND
        while y < BAND:
            ya, yb = (y, y + BAND) if s > 0 else (y + BAND, y)      # left and right ends
            z = random.uniform(-0.00012, 0.00012)
            # corners, shrunk by the gap
            c = [Vector((x0 + gap, ya + gap, z)), Vector((x0 + BAND - gap, yb + gap, z)),
                 Vector((x0 + BAND - gap, yb + pitch - gap, z)), Vector((x0 + gap, ya + pitch - gap, z))]
            top = [bm.verts.new(v) for v in c]
            bot = [bm.verts.new(v - Vector((0, 0, thick))) for v in c]
            f = bm.faces.new(top)
            sides = [bm.faces.new([top[(j + 1) % 4], top[j], bot[j], bot[(j + 1) % 4]]) for j in range(4)]
            # this plank's own stretch of wood: grain along its length
            u0, v0 = random.uniform(0, 1), random.uniform(0, 1)
            flip = random.choice((1, -1))
            uvs = [(0, 0), (length, 0), (length + s * PLANK, PLANK), (s * PLANK, PLANK)]     # (along, across)
            for loop, (a, b) in zip(f.loops, uvs):
                loop[uvl].uv = (u0 + b / t, v0 + flip * a / t)
            tn = Vector((random.random(), random.random(), random.random()))
            for face in [f] + sides:
                face[tone] = tn
            y += pitch
    bm.normal_update()
    ob = obj_from_bmesh('floor', bm)
    ob.data.materials.append(oak())
    # under the boards, so the gaps between them read dark
    bm = bmesh.new()
    quad(bm, (-WIDTH, -DEPTH - 1, -0.003), (WIDTH, -DEPTH - 1, -0.003), (WIDTH, 1, -0.003), (-WIDTH, 1, -0.003))
    sub = obj_from_bmesh('subfloor', bm)
    m, nt, b = principled('subfloor'); b.inputs['Base Color'].default_value = (0.03, 0.02, 0.015, 1)
    sub.data.materials.append(m)


def shell():
    w, d, h = WIDTH / 2, DEPTH, HEIGHT
    bm = bmesh.new()
    quad(bm, (-w, 0, 0), (w, 0, 0), (w, 0, h), (-w, 0, h))              # the gallery wall
    quad(bm, (w, -d, 0), (-w, -d, 0), (-w, -d, h), (w, -d, h))          # the wall behind the visitor
    quad(bm, (w, 0, 0), (w, -d, 0), (w, -d, h), (w, 0, h))              # right
    quad(bm, (-w, 0, h), (w, 0, h), (w, -d, h), (-w, -d, h))            # ceiling
    # left wall, with a tall window (WIN) in it
    y0, y1, z0, z1 = WIN
    quad(bm, (-w, -d, 0), (-w, y0, 0), (-w, y0, h), (-w, -d, h))
    quad(bm, (-w, y1, 0), (-w, 0, 0), (-w, 0, h), (-w, y1, h))
    quad(bm, (-w, y0, 0), (-w, y1, 0), (-w, y1, z0), (-w, y0, z0))
    quad(bm, (-w, y0, z1), (-w, y1, z1), (-w, y1, h), (-w, y0, h))
    # glazing bars: a French window's small panes, for the shadows they throw
    def bar(ya, yb, za, zb, t=0.04):
        x = -w - 0.02
        quad(bm, (x, ya, za), (x, yb, za), (x, yb, zb), (x, ya, zb))
        quad(bm, (x - t, yb, za), (x - t, ya, za), (x - t, ya, zb), (x - t, yb, zb))
    for k in range(1, 4):
        yy = y0 + (y1 - y0) * k / 4
        bar(yy - 0.02, yy + 0.02, z0, z1)
    for k in range(1, 4):
        zz = z0 + (z1 - z0) * k / 4
        bar(y0, y1, zz - 0.02, zz + 0.02)
    bm.normal_update()
    ob = obj_from_bmesh('walls', bm)
    ob.data.materials.append(plaster('wall', (0.86, 0.855, 0.84)))


def skirting():
    """A tall Parisian skirting board: a flat face, then a small step, a
    hollow and a rounded bead at the top. Drawn as a profile (depth from the
    wall, height) and run the length of the wall."""
    prof = [(0.000, 0.0), (0.019, 0.0), (0.019, 0.098), (0.0175, 0.1005), (0.0175, 0.104)]
    for a in range(0, 91, 15):          # hollow
        r = math.radians(a)
        prof.append((0.0175 - 0.0075 * math.sin(r), 0.104 + 0.014 * (1 - math.cos(r))))
    prof += [(0.010, 0.120)]
    for a in range(0, 181, 20):         # bead
        r = math.radians(a)
        prof.append((0.0045 + 0.00275 * (1 + math.cos(r)), 0.126 + 0.012 * a / 180))
    prof += [(0.004, 0.1405), (0.004, SKIRT - 0.004), (0.0015, SKIRT), (0.0, SKIRT)]
    bm = bmesh.new()
    w = WIDTH / 2
    left = [bm.verts.new((-w, -dy, z)) for dy, z in prof]
    right = [bm.verts.new((w, -dy, z)) for dy, z in prof]
    for j in range(len(prof) - 1):
        bm.faces.new([left[j], left[j + 1], right[j + 1], right[j]])
    bm.normal_update()
    ob = obj_from_bmesh('skirting', bm)
    m = plaster('woodwork', (0.87, 0.865, 0.85), rough=0.45, bump=0.0)      # satin paint
    ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = False


# -- light

def area(name, loc, size, power, colour=(1, 1, 1), rot=(0, 0, 0)):
    l = bpy.data.lights.new(name, 'AREA')
    l.shape = 'RECTANGLE'; l.size, l.size_y = size
    l.energy = power; l.color = colour
    ob = bpy.data.objects.new(name, l); ob.location = loc; ob.rotation_euler = rot
    scene.collection.objects.link(ob)
    return ob


def spot(name, loc, target, power, colour, angle=58, blend=0.75, radius=0.035):
    l = bpy.data.lights.new(name, 'SPOT')
    l.energy = power; l.color = colour
    l.spot_size = math.radians(angle); l.spot_blend = blend; l.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, l); ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(ob)
    return ob


WIN = (-4.6, -1.5, 0.35, 3.1)       # the window in the left wall: y from, y to, sill, head

WARM = (1.0, 0.91, 0.80)            # the spotlights, about 3800 K
SKY = (0.86, 0.92, 1.0)


def lights():
    # daylight from above: a long skylight down the middle of the room
    area('skylight', (0, -3.6, HEIGHT - 0.02), (8.0, 2.6), 1000, (1.0, 0.99, 0.97))
    # a track of spots, washing the wall; the middle one is on the painting
    for x, p in ((0, 900), (-2.4, 520), (2.4, 520), (-4.8, 460), (4.8, 460)):
        spot('spot', (x, -1.45, HEIGHT - 0.25), (x, 0, 1.45), p, WARM)
    # the window: sky, and low sun that lies across the boards
    y0, y1, z0, z1 = WIN
    area('window', (-WIDTH / 2 - 0.05, (y0 + y1) / 2, (z0 + z1) / 2), (y1 - y0, z1 - z0), 900, SKY,
         rot=(0, math.radians(-90), 0)).data.size_y = z1 - z0
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 70; sun.color = (1.0, 0.9, 0.76); sun.angle = math.radians(1.6)
    ob = bpy.data.objects.new('sun', sun)
    ob.rotation_euler = (Vector((0, 0, 0)) - Vector((-1.0, -0.15, 0.6))).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(ob)
    scene.world = bpy.data.worlds.new('w'); scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.7, 1.0, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0


def camera(layout, scale=1.0):
    L = LAYOUTS[layout]
    px, py = L['px']
    frame_h = L['frame_h']
    frame_w = frame_h * px / py
    centre = frame_h * (0.5 - L['floor'])           # height on the wall at the picture's middle
    cam = bpy.data.cameras.new('cam')
    cam.sensor_fit = 'HORIZONTAL' if px >= py else 'VERTICAL'
    cam.sensor_width = cam.sensor_height = 36
    big = max(frame_w, frame_h)
    cam.lens = 36 * STAND / big
    cam.shift_y = (centre - EYE) / big              # a shift lens: the wall stays square to the picture
    cam.clip_start = 0.05
    ob = bpy.data.objects.new('cam', cam)
    ob.location = (0, -STAND, EYE); ob.rotation_euler = (math.radians(90), 0, 0)
    scene.collection.objects.link(ob); scene.camera = ob
    scene.render.resolution_x, scene.render.resolution_y = px, py
    scene.render.resolution_percentage = round(100 * scale)
    print(f'[{layout}] floor meets wall at {L["floor"]:.4f} of the height from the bottom; '
          f'skirting board {SKIRT / frame_h:.4f} of the height; picture {px}x{py}, {px / py:.4f}:1')


def cycles(samples, exposure=EXPOSURE):
    """How every picture of this room is traced and developed, so the frames
    match the wall they are laid on."""
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
    c.max_bounces = 10; c.diffuse_bounces = 6; c.glossy_bounces = 4
    c.caustics_reflective = False; c.caustics_refractive = False
    c.sample_clamp_indirect = 8
    c.use_denoising = True
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
    except Exception as e:
        print('no OIDN:', e)
    scene.render.threads_mode = 'AUTO'
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_depth = '16'


def main():
    global TEX
    ap = argparse.ArgumentParser()
    ap.add_argument('layout', choices=['wide', 'tall'])
    ap.add_argument('out')
    ap.add_argument('--samples', type=int, default=256)
    ap.add_argument('--scale', type=float, default=1.0, help='fraction of full size, for previews')
    ap.add_argument('--tex', default=TEX)
    ap.add_argument('--save-blend', default=None)
    ap.add_argument('--exposure', type=float, default=EXPOSURE)
    ap.add_argument('--plan', action='store_true', help='look straight down at the floor instead, to check the parquet')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None)
    TEX = args.tex
    start(); build(); camera(args.layout, args.scale)
    if args.plan:
        cam = bpy.data.cameras.new('plan'); cam.type = 'ORTHO'; cam.ortho_scale = 2.4
        ob = bpy.data.objects.new('plan', cam); ob.location = (0, -1.3, 2.5)
        scene.collection.objects.link(ob); scene.camera = ob
        scene.render.resolution_x = scene.render.resolution_y = 1200; scene.render.resolution_percentage = 100
    cycles(args.samples, args.exposure)
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = os.path.abspath(args.out)
    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
    bpy.ops.render.render(write_still=True)
    print('wrote', args.out)


if __name__ == '__main__':
    main()
