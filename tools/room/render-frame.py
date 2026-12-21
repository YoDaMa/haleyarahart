#!/usr/bin/env python3
"""Path-traces a picture frame for the Gallery view, hanging in the room.

The frame is modelled from a height map (frames.py), hung on the gallery
wall of the same room that render-room.py draws, under the same lights, and
looked at square-on, so it comes out lit and coloured to match the wall the
page lays it on. Only the frame is kept: the picture has a clear background.

    python3 tools/room/render-frame.py gilt out.png [--samples 200] [--res 4]
    python3 tools/room/render-frame.py wood out.png

export-room.py then cuts the picture down to what the stylesheet uses.
"""
import argparse
import importlib.util
import math
import os
import sys

import bpy
import numpy as np
from scipy.ndimage import binary_dilation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frames                                                        # noqa: E402

spec = importlib.util.spec_from_file_location('room', os.path.join(HERE, 'render-room.py'))
room = importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)

HANG = 1.45             # height of the frame's centre on the wall, where the middle spotlight points


def mesh_from_heights(name, z, ring, res, side, attrs=None, uv=None):
    """A surface standing off the wall by z (mm) wherever `ring` is set, with
    a wall of its own round the edges. One point per sample."""
    n = z.shape[0]
    full = binary_dilation(ring, iterations=1)
    zz = np.where(ring, z, 0.0)
    idx = np.full(z.shape, -1, np.int64)
    idx[full] = np.arange(full.sum())
    c = (np.arange(n) + 0.5) / res - side / 2
    X, Y = np.meshgrid(c, c)
    co = np.stack([X[full] / 1000, -zz[full] / 1000, HANG - Y[full] / 1000], 1)
    a, b, cc, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    ok = (a >= 0) & (b >= 0) & (cc >= 0) & (d >= 0)
    quads = np.stack([a[ok], b[ok], cc[ok], d[ok]], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(quads.size); me.loops.foreach_set('vertex_index', quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set('loop_start', np.arange(0, quads.size, 4))
    try:
        me.polygons.foreach_set('loop_total', np.full(len(quads), 4))
    except Exception:
        pass
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(quads), bool))
    for key, arr in (attrs or {}).items():
        at = me.attributes.new(key, 'FLOAT', 'POINT')
        at.data.foreach_set('value', arr[full].astype(np.float32))
    if uv is not None:
        layer = me.uv_layers.new(name='UVMap')
        per_vert = np.stack([uv[0][full], uv[1][full]], 1)
        layer.data.foreach_set('uv', per_vert[quads.ravel()].ravel())
    ob = bpy.data.objects.new(name, me)
    room.scene.collection.objects.link(ob)
    print(f'{name}: {len(co):,} points, {len(quads):,} faces')
    return ob


def attribute(nt, name):
    n = nt.nodes.new('ShaderNodeAttribute'); n.attribute_name = name; n.attribute_type = 'GEOMETRY'
    return n.outputs['Fac']


def mix_colour(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
    for sock, val in ((n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(val, tuple):
            sock.default_value = (*val, 1)
        else:
            nt.links.new(val, sock)
    if isinstance(fac, float):
        n.inputs[0].default_value = fac
    else:
        nt.links.new(fac, n.inputs[0])
    return n.outputs[2]


def math_node(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for sock, val in ((n.inputs[0], a), (n.inputs[1], b)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            sock.default_value = val
        else:
            nt.links.new(val, sock)
    return n.outputs[0]


def gilding():
    """Old water gilding: gold leaf, bright where it was burnished, toned
    down elsewhere; rubbed through to the red clay under it on the high
    points, and a century of dust and wax settled in the hollows."""
    m, nt, b = room.principled('gilding')
    dirt, wear, burnish, tone = (attribute(nt, k) for k in ('dirt', 'wear', 'burnish', 'tone'))
    gold = mix_colour(nt, tone, (0.37, 0.24, 0.042), (0.66, 0.47, 0.105))
    col = mix_colour(nt, wear, gold, (0.20, 0.045, 0.022))               # bole
    col = mix_colour(nt, dirt, col, (0.030, 0.022, 0.014))
    nt.links.new(col, b.inputs['Base Color'])
    clean = math_node(nt, 'SUBTRACT', 1.0, dirt)
    leaf = math_node(nt, 'SUBTRACT', 1.0, math_node(nt, 'MULTIPLY', wear, 0.92))
    nt.links.new(math_node(nt, 'MULTIPLY', clean, leaf), b.inputs['Metallic'])
    # sheen: mirror-bright in the burnished hollow, softer on the matt ornament, dull where dirty or worn
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 420; nz.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    base = nt.nodes.new('ShaderNodeMapRange'); base.inputs['To Min'].default_value = 0.30; base.inputs['To Max'].default_value = 0.15
    nt.links.new(burnish, base.inputs['Value'])
    r = math_node(nt, 'ADD', base.outputs['Result'], math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.12))
    dull = math_node(nt, 'MAXIMUM', dirt, wear)
    r = math_node(nt, 'ADD', r, math_node(nt, 'MULTIPLY', dull, 0.4))
    nt.links.new(r, b.inputs['Roughness'])
    # the leaf lies on gesso laid by brush: never quite flat
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.0004
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 260; n2.inputs['Detail'].default_value = 5
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    nt.links.new(n2.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def timber(value=0.5, saturation=0.96):
    """The floor's oak photographs again, the grain running along each
    length of moulding, under a darker oil."""
    m, nt, b = room.principled('timber')
    uv = nt.nodes.new('ShaderNodeUVMap')

    def img(key, data=False):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(os.path.join(room.TEX, room.WOOD[key]))
        if data:
            n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(uv.outputs['UV'], n.inputs['Vector'])
        return n
    col, rgh, nor = img('colour'), img('rough', True), img('normal', True)
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Hue'].default_value = 0.49; hsv.inputs['Saturation'].default_value = saturation; hsv.inputs['Value'].default_value = value
    nt.links.new(col.outputs['Color'], hsv.inputs['Color'])
    nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.3; rr.inputs['To Max'].default_value = 0.55
    nt.links.new(rgh.outputs['Color'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
    nt.links.new(nor.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kind', choices=['gilt', 'wood'])
    ap.add_argument('out')
    ap.add_argument('--samples', type=int, default=200)
    ap.add_argument('--res', type=float, default=None, help='points of the model per mm (gilt 4, wood 5)')
    ap.add_argument('--px', type=int, default=None, help='picture size; by default one pixel per point')
    ap.add_argument('--tex', default=room.TEX)
    ap.add_argument('--exposure', type=float, default=room.EXPOSURE)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None)
    room.TEX = args.tex
    scene = room.start()
    room.build()
    for ob in scene.objects:                 # the room lights the frame, but stays out of the picture
        if ob.type == 'MESH':
            ob.visible_camera = False

    if args.kind == 'gilt':
        g = frames.gilt(args.res or 4.0)
        side = frames.SIDE
        ob = mesh_from_heights('frame', g['z'], g['ring'], g['res'], side,
                               attrs={k: g[k] for k in ('dirt', 'wear', 'burnish', 'tone')})
        ob.data.materials.append(gilding())
    else:
        g = frames.wood(args.res or 5.0)
        side = frames.WOOD_SIDE
        t = room.WOOD['size'] * 1000
        # each length of moulding is its own piece of wood
        off = np.array([0.13, 0.41, 0.67, 0.89])[g['rail']]
        ob = mesh_from_heights('frame', g['z'], g['ring'], g['res'], side,
                               uv=(g['d'] / t + off, g['grain'] / t + off * 3.1))
        ob.data.materials.append(timber())

    cam = bpy.data.cameras.new('front'); cam.type = 'ORTHO'; cam.ortho_scale = side / 1000
    co = bpy.data.objects.new('front', cam)
    co.location = (0, -1.0, HANG); co.rotation_euler = (math.radians(90), 0, 0)
    scene.collection.objects.link(co); scene.camera = co
    px = args.px or g['z'].shape[0]
    scene.render.resolution_x = scene.render.resolution_y = px
    scene.render.resolution_percentage = 100
    room.cycles(args.samples, args.exposure)
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = os.path.abspath(args.out)
    bpy.ops.render.render(write_still=True)
    print('wrote', args.out)


if __name__ == '__main__':
    main()
