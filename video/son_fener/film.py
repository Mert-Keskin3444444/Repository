"""SON FENER - procedural short film. Usage:
   python3 film.py part I N      -> render frames f with f % N == I
   python3 film.py still f1 f2.. -> render given frames to stills/
"""
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *

W, H = int(os.environ.get('FW', 540)), int(os.environ.get('FH', 960))
SAMPLES = int(os.environ.get('SAMPLES', 14))
OUT = os.environ.get('OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frames'))
rnd = random.Random(7)
V = lambda *a: np.array(a, dtype=float)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def seg(t, a, b): return clamp((t - a) / (b - a))
def ss(f): f = clamp(f); return f * f * (3 - 2 * f)
def lerp(a, b, f): return a + (b - a) * f

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = S.collection
MAT = {}

def mat(name, color, emit=0.0, ecolor=None, rough=0.7, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Emission Color'].default_value = (*(ecolor or color), 1)
    b.inputs['Emission Strength'].default_value = emit
    MAT[name] = m; m['b'] = 0
    return m
def bsdf(name): return MAT[name].node_tree.nodes['Principled BSDF']
def set_emit(name, s, color=None):
    b = bsdf(name); b.inputs['Emission Strength'].default_value = s
    if color is not None: b.inputs['Emission Color'].default_value = (*color, 1)

mat('rock', (0.16, 0.13, 0.12), rough=0.95); mat('grass', (0.12, 0.3, 0.1), rough=0.9)
mat('white', (0.85, 0.83, 0.78)); mat('red', (0.65, 0.07, 0.05)); mat('dark', (0.02, 0.02, 0.025))
mat('body', (0.9, 0.42, 0.08), rough=0.45); mat('grey', (0.35, 0.37, 0.4), rough=0.4)
mat('visor', (0.01, 0.012, 0.02), rough=0.15)
mat('eye', (0.2, 0.9, 1.0), emit=8); mat('lamp', (1.0, 0.8, 0.4), emit=20)
mat('cloud', (0.9, 0.92, 0.97), rough=1.0); mat('puff', (0.95, 0.95, 0.98), rough=1.0)
mat('basket', (0.3, 0.17, 0.07), rough=0.9); mat('env', (1.0, 0.5, 0.15), emit=1.5); mat('rope', (0.2, 0.15, 0.1))
_nt = MAT['env'].node_tree; _b = _nt.nodes['Principled BSDF']
_tc = _nt.nodes.new('ShaderNodeTexCoord'); _sx = _nt.nodes.new('ShaderNodeSeparateXYZ')
_at = _nt.nodes.new('ShaderNodeMath'); _at.operation = 'ARCTAN2'
_ml = _nt.nodes.new('ShaderNodeMath'); _ml.operation = 'MULTIPLY'; _ml.inputs[1].default_value = 5 / (2 * math.pi)
_fr = _nt.nodes.new('ShaderNodeMath'); _fr.operation = 'FRACT'
_gt = _nt.nodes.new('ShaderNodeMath'); _gt.operation = 'GREATER_THAN'; _gt.inputs[1].default_value = 0.5
ENVMIX = _nt.nodes.new('ShaderNodeMixRGB')
_nt.links.new(_tc.outputs['Object'], _sx.inputs[0]); _nt.links.new(_sx.outputs['Y'], _at.inputs[0]); _nt.links.new(_sx.outputs['X'], _at.inputs[1])
_nt.links.new(_at.outputs[0], _ml.inputs[0]); _nt.links.new(_ml.outputs[0], _fr.inputs[0]); _nt.links.new(_fr.outputs[0], _gt.inputs[0])
_nt.links.new(_gt.outputs[0], ENVMIX.inputs[0]); _nt.links.new(ENVMIX.outputs[0], _b.inputs['Base Color']); _nt.links.new(ENVMIX.outputs[0], _b.inputs['Emission Color'])
mat('star', (1.0, 0.6, 0.1), emit=3)
mat('cry1', (0.1, 0.8, 0.9), emit=2, rough=0.2); mat('cry2', (0.55, 0.25, 1.0), emit=2, rough=0.2); mat('cry3', (1.0, 0.3, 0.7), emit=2, rough=0.2)
mat('fly', (0.7, 1.0, 0.6), emit=10); mat('rain', (0.6, 0.7, 0.9), emit=0.5); mat('trav', (1.0, 0.65, 0.3), emit=6)
mat('trunk', (0.2, 0.12, 0.06)); mat('leaf', (0.08, 0.28, 0.12), rough=0.9); mat('stone', (0.42, 0.4, 0.37), rough=0.9)
mat('bolt', (0.8, 0.85, 1.0), emit=60); mat('farl', (1.0, 0.85, 0.5), emit=25)

# beam material: transparent + emission, fading along length
bm_ = bpy.data.materials.new('beam'); bm_.use_nodes = True
nt = bm_.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -20; mr.inputs[2].default_value = 20
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 0.3; mu.name = 'L'
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
fc = nt.nodes.new('ShaderNodeMath'); fc.operation = 'SUBTRACT'; fc.inputs[0].default_value = 1.0
fp = nt.nodes.new('ShaderNodeMath'); fp.operation = 'POWER'; fp.inputs[1].default_value = 2.5
mf = nt.nodes.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'
nt.links.new(lw.outputs['Facing'], fc.inputs[1]); nt.links.new(fc.outputs[0], fp.inputs[0])
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
em.inputs[0].default_value = (1, 0.85, 0.5, 1); em.inputs[1].default_value = 3.0
mx = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(tc.outputs['Object'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], mr.inputs[0])
nt.links.new(mr.outputs[0], pw.inputs[0]); nt.links.new(pw.outputs[0], mu.inputs[0])
nt.links.new(mu.outputs[0], mf.inputs[0]); nt.links.new(fp.outputs[0], mf.inputs[1]); nt.links.new(mf.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs[0]); MAT['beam'] = bm_
BEAM_L = mu

def obj(name, me, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), m=None, parent=None, smooth=True):
    if me is not None and not isinstance(me, bpy.types.Mesh):
        bmx = me; me = bpy.data.meshes.new(name); bmx.to_mesh(me); bmx.free()
        for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); COL.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3
    if m and me is not None: me.materials.append(MAT[m]) if len(me.materials) == 0 else None
    if parent: o.parent = parent
    return o
def sphere(r=1, seg_=20):
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=seg_, v_segments=seg_ // 2, radius=r); return b
def ico(r=1, sub=2):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=r); return b
def cone(r1, r2, d, n=16):
    b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=n, radius1=r1, radius2=r2, depth=d); return b
def cube(sx_, sy, sz):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co.x *= sx_; v.co.y *= sy; v.co.z *= sz
    return b
def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    return obj(name, None, loc, parent=parent, rot=rot)
def light(name, kind, energy, color=(1, 1, 1), loc=(0, 0, 0), parent=None, radius=0.2):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
    if kind == 'POINT': l.shadow_soft_size = radius
    o = bpy.data.objects.new(name, l); COL.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

def island(name, c, r, depth, trees=0, seed=1):
    rr = random.Random(seed)
    b = ico(1, 3)
    for v in b.verts:
        x, y, z = v.co
        if z > 0: v.co = (x * r, y * r, -0.12)
        else:
            k = 1 - 0.55 * (-z)
            j = 1 + rr.uniform(-0.12, 0.12)
            v.co = (x * r * k * j, y * r * k * j, z * depth * (1 + rr.uniform(-0.15, 0.15)))
    obj(name, b, c, m='rock', smooth=False)
    obj(name + 'g', cone(r * 0.97, r * 1.0, 0.3, 18), (c[0], c[1], c[2] - 0.15), m='grass', smooth=False)
    for i in range(trees):
        a = rr.uniform(0, 6.28); d = rr.uniform(0.2, 0.8) * r; h = rr.uniform(1.6, 3.6)
        p = (c[0] + d * math.cos(a), c[1] + d * math.sin(a), c[2])
        obj('tr', cone(0.12, 0.09, h * 0.4, 6), (p[0], p[1], p[2] + h * 0.2), m='trunk', smooth=False)
        obj('lf', cone(h * 0.33, 0, h * 0.6, 7), (p[0], p[1], p[2] + h * 0.6), m='leaf', smooth=False)
        obj('lf', cone(h * 0.24, 0, h * 0.45, 7), (p[0], p[1], p[2] + h * 0.9), m='leaf', smooth=False)

# --- home island + lighthouse
island('home', (0, 0, 0), 7.2, 8, seed=3)
LH = V(-2.5, 0, 0); LAMP = V(-2.5, 0, 9.0)
obj('tower', cone(1.5, 1.0, 8, 20), (-2.5, 0, 4), m='white')
obj('band1', cone(1.36, 1.24, 1.0, 20), (-2.5, 0, 2.6), m='red', scale=(1.02, 1.02, 1))
obj('band2', cone(1.14, 1.02, 1.0, 20), (-2.5, 0, 6.2), m='red', scale=(1.03, 1.03, 1))
obj('gallery', cone(1.6, 1.6, 0.18, 20), (-2.5, 0, 8.05), m='dark')
for i in range(6):
    a = i * math.pi / 3
    obj('post', cone(0.04, 0.04, 1.7, 6), (-2.5 + 0.85 * math.cos(a), 0.85 * math.sin(a), 9.0), m='dark')
    obj('rail', cone(0.03, 0.03, 0.6, 6), (-2.5 + 1.5 * math.cos(a + 0.5), 1.5 * math.sin(a + 0.5), 8.4), m='dark')
obj('roof', cone(1.25, 0.0, 1.3, 12), (-2.5, 0, 10.5), m='red', smooth=False)
obj('door', cube(0.1, 0.7, 1.4), (-0.98, 0, 0.7), m='dark')
obj('win', cube(0.1, 0.35, 0.5), (-1.25, 0, 4.6), m='lamp')
LAMPO = obj('lampo', sphere(0.5), tuple(LAMP), m='lamp')
LAMPL = light('lampl', 'POINT', 3000, (1, 0.8, 0.45), tuple(LAMP + V(0, 0, 0.0)), radius=0.5)
LROT = empty('lrot', tuple(LAMP))
for sgn in (1, -1):
    bo = obj('beam', cone(5.5, 0.35, 40, 24), (sgn * 20.4, 0, 0), rot=(0, -sgn * math.pi / 2, 0), m='beam', parent=LROT)
    bo.visible_shadow = False; bo.visible_diffuse = False; bo.visible_glossy = False
BEAMME = bo.data
# decor
for p in [(3.5, 4.5), (-4.5, 3.8), (-4.8, -3.2)]:
    obj('tr', cone(0.12, 0.09, 1.0, 6), (p[0], p[1], 0.5), m='trunk', smooth=False)
    obj('lf', cone(0.9, 0, 1.6, 7), (p[0], p[1], 1.6), m='leaf', smooth=False)
    obj('lf', cone(0.65, 0, 1.2, 7), (p[0], p[1], 2.4), m='leaf', smooth=False)
for p in [(1.5, -5.6, 0.35), (2.2, -5.9, 0.25), (-0.5, 5.8, 0.4)]:
    obj('st', ico(p[2], 1), (p[0], p[1], p[2] * 0.6), m='stone', smooth=False)

# --- other islands
island('i1', (68, 10, -1.0), 5.5, 6, trees=9, seed=11)
island('i2', (105, -10, -0.5), 5.0, 6, trees=2, seed=12)
island('i3', (32, -26, -2), 4, 5, trees=5, seed=13)
island('i4', (128, 20, 1), 4.5, 6, trees=6, seed=14)
island('i5', (92, 30, 3), 3.5, 5, trees=4, seed=15)
island('i6', (48, 34, 6), 3, 4, trees=3, seed=16)
# ruined arch on i2
for sx_ in (-1.4, 1.4):
    for k in range(4):
        obj('ar', cube(0.9, 0.9, 0.95), (105 + sx_, -10, -0.5 + 0.5 + k), m='stone', smooth=False, rot=(0, 0, rnd.uniform(-0.15, 0.15)))
for k in range(-2, 3):
    obj('ar', cube(0.85, 0.9, 0.7), (105 + k * 0.75, -10, 3.3 + 0.9 * math.cos(k * 0.55)), m='stone', smooth=False, rot=(0, -k * 0.3, 0))
obj('ar', cube(0.9, 0.9, 0.9), (107.9, -9.0, 0.0), m='stone', smooth=False, rot=(0.3, 0.2, 0.5))

# --- crystal island
C = V(160, 0, 0)
island('ci', tuple(C), 9, 9, seed=21)
MAT['grass2'] = mat('grass2', (0.05, 0.1, 0.14), rough=0.8)
bpy.data.objects['cig'].data.materials[0] = MAT['grass2']
CAGE = []
for i in range(7):
    a = i * 2 * math.pi / 7 + 0.2
    pv = empty('cagep', (C[0] + 0.95 * math.cos(a), C[1] + 0.95 * math.sin(a), 0), rot=(0, -0.33, a))
    h = 3.0 + 0.5 * math.sin(i * 2.1)
    obj('cage', cone(0.32, 0.0, h, 5), (0, 0, h / 2), m=('cry1', 'cry2')[i % 2], parent=pv, smooth=False)
    CAGE.append((pv, a))
for i in range(46):
    a = rnd.uniform(0, 6.28); d = rnd.uniform(2.2, 8.3)
    x, y = d * math.cos(a), d * math.sin(a)
    # keep the robot's path corridor (south-west) clear
    if -6.5 < x < 3.2 and -5.8 < y < 0.5: continue
    if x < -4 and abs(y + 2) < 3: continue
    h = rnd.uniform(0.7, 4.2) * (1.2 if d > 5 else 0.8)
    obj('cr', cone(h * 0.13 + 0.08, 0, h, 5), (C[0] + x, C[1] + y, h * 0.42), m='cry%d' % rnd.randint(1, 3),
        rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 3)), smooth=False)
CRYL = [light('cl%d' % i, 'POINT', 600, c, (C[0] + p[0], C[1] + p[1], 2.5), radius=1.0) for i, (p, c) in enumerate(
    [((-4, -4), (0.2, 0.8, 1.0)), ((4, 3), (0.6, 0.3, 1.0)), ((0, 5), (1.0, 0.3, 0.7)), ((1, -5), (0.3, 0.7, 1.0))])]
FLY = []
for i in range(34):
    o = obj('fly', ico(0.045, 1), m='fly')
    FLY.append((o, rnd.uniform(1.5, 9), rnd.uniform(0.1, 0.5) * rnd.choice((-1, 1)), rnd.uniform(0, 6.28), rnd.uniform(0.5, 4), rnd.uniform(0.5, 2)))

# --- robot (faces +X, origin at feet)
R = empty('R')
RB = empty('RB', parent=R)
obj('rbody', sphere(1), (0, 0, 0.85), scale=(0.42, 0.45, 0.5), m='body', parent=RB)
obj('rbelt', cone(0.44, 0.44, 0.08, 20), (0, 0, 0.72), m='grey', parent=RB)
obj('rbelly', sphere(0.09, 12), (0.39, 0, 0.95), scale=(0.4, 1, 1), m='eye', parent=RB)
obj('rneck', cone(0.12, 0.12, 0.2, 10), (0, 0, 1.36), m='grey', parent=RB)
HEAD = empty('RH', (0, 0, 1.42), parent=RB)
obj('rhead', sphere(1), (0, 0, 0.3), scale=(0.36, 0.38, 0.32), m='body', parent=HEAD)
obj('rvisor', sphere(1), (0.12, 0, 0.3), scale=(0.29, 0.31, 0.2), m='visor', parent=HEAD)
for sy in (-0.13, 0.13):
    obj('reye', sphere(0.075, 12), (0.385, sy, 0.31), scale=(0.5, 1, 1.25), m='eye', parent=HEAD)
obj('rant', cone(0.015, 0.015, 0.35, 6), (-0.05, 0, 0.75), m='grey', parent=HEAD)
obj('rbulb', sphere(0.06, 10), (-0.05, 0, 0.95), m='eye', parent=HEAD)
EYEL = light('eyel', 'POINT', 25, (0.3, 0.9, 1.0), (0.75, 0, 0.3), parent=HEAD, radius=0.15)
ARM = {}; LEG = {}
for nm, sy in (('L', 0.5), ('R', -0.5)):
    p = empty('sh' + nm, (0, sy, 1.12), parent=RB)
    obj('arm', cone(0.07, 0.06, 0.5, 8), (0, 0, -0.25), m='grey', parent=p)
    obj('hand', sphere(0.11, 12), (0, 0, -0.55), m='body', parent=p)
    ARM[nm] = p
    q = empty('hip' + nm, (0, sy * 0.42, 0.48), parent=RB)
    obj('leg', cone(0.08, 0.07, 0.4, 8), (0, 0, -0.2), m='grey', parent=q)
    obj('foot', sphere(1, 12), (0.06, 0, -0.42), scale=(0.17, 0.11, 0.07), m='body', parent=q)
    LEG[nm] = q

# --- balloon (origin = basket floor)
B = empty('B')
obj('bask', cube(1.15, 1.15, 0.7), (0, 0, 0.35), m='basket', parent=B, smooth=False)
obj('brim', cube(1.25, 1.25, 0.08), (0, 0, 0.72), m='rope', parent=B, smooth=False)
ENVP = empty('envp', (0, 0, 2.3), parent=B)
ENV = obj('env', sphere(1, 24), (0, 0, 1.9), scale=(1.75, 1.75, 2.0), m='env', parent=ENVP)
obj('envring', cone(0.5, 0.75, 0.25, 16), (0, 0, 0.05), m='rope', parent=ENVP)
for sx_ in (-1, 1):
    for sy in (-1, 1):
        obj('rp', cone(0.015, 0.015, 1.7, 5), (sx_ * 0.52, sy * 0.52, 1.5), rot=(sy * 0.07, -sx_ * 0.07, 0), m='rope', parent=B)
ENVL = light('envl', 'POINT', 400, (1, 0.55, 0.2), (0, 0, 2.6), parent=B, radius=0.6)
BP = V(4.6, -2.6, 0.0); LP = V(153.3, -2.2, 0.0)

# --- star
ST = empty('ST')
b = ico(0.15, 2)
for v in b.verts:
    if sum(1 for e in v.link_edges) == 5: v.co *= 3.4
obj('starm', b, m='star', parent=ST, smooth=False)
STL = light('stl', 'POINT', 300, (1, 0.85, 0.45), parent=ST, radius=0.3)
TRAIL = [obj('trl', ico(0.07, 1), m='star') for i in range(8)]

# --- travellers, far lighthouses
TRAV = []
for i in range(20):
    o = obj('trav', sphere(1.1, 10), m='trav')
    w_ = rnd.uniform(0.008, 0.02) * rnd.choice((-1, 1)); ph_ = rnd.uniform(0, 6.28)
    if i < 9: ph_ = math.radians(-25 + rnd.uniform(-20, 20)) - w_ * 50
    TRAV.append((o, rnd.uniform(28, 85), ph_, w_, rnd.uniform(3, 24), rnd.uniform(0, 6.28)))
FAR = []
for i in range(8):
    a = math.radians(20 + i * 22 + rnd.uniform(-6, 6)); d = rnd.uniform(150, 240)
    p = empty('farp', (d * math.cos(a), d * math.sin(a), 0))
    obj('fart', cone(2.2, 1.5, 18, 10), (0, 0, 2), m='white', parent=p)
    lo = obj('farl', sphere(2.2, 10), (0, 0, 12.5), m='farl', parent=p)
    r_ = empty('farr', (0, 0, 12.5), parent=p)
    for sgn in (1, -1):
        bo = obj('farb', BEAMME, (sgn * 20.4 * 2.2, 0, 0), rot=(0, -sgn * math.pi / 2, 0), scale=2.2, parent=r_)
        bo.visible_shadow = False; bo.visible_diffuse = False; bo.visible_glossy = False
    FAR.append((p, r_, rnd.uniform(0, 6.28), lo))
FAR_ORDER = [3, 5, 1, 6, 2, 4, 0, 7]

# --- clouds
NG, CELL = 150, 2.6
gx, gy = np.meshgrid((np.arange(NG) - NG / 2) * CELL, (np.arange(NG) - NG / 2) * CELL, indexing='ij')
faces = [(i * NG + j, (i + 1) * NG + j, (i + 1) * NG + j + 1, i * NG + j + 1) for i in range(NG - 1) for j in range(NG - 1)]
seame = bpy.data.meshes.new('sea'); seame.from_pydata(np.stack([gx.ravel(), gy.ravel(), np.zeros(NG * NG)], 1).tolist(), [], faces)
for p in seame.polygons: p.use_smooth = True
seame.materials.append(MAT['cloud'])
SEA = bpy.data.objects.new('sea', seame); COL.objects.link(SEA)
obj('floor', cube(6000, 6000, 0.1), (0, 0, -8.6), m='cloud')
def sea_z(x, y, ct, rough):
    z = 1.3 * np.sin(0.07 * x + 0.35 * ct) * np.cos(0.06 * y - 0.2 * ct)
    z += 0.8 * np.sin(0.16 * x + 0.12 * y + 0.6 * ct) + 0.55 * np.sin(0.33 * x - 0.29 * y + 0.9 * ct)
    z += 0.3 * np.sin(0.7 * x + 0.5 * ct) * np.sin(0.63 * y + 0.4 * ct)
    return -6.2 + z * rough
puffme = bpy.data.meshes.new('puff'); bb = ico(1, 2); bb.to_mesh(puffme); bb.free()
for p in puffme.polygons: p.use_smooth = True
puffme.materials.append(MAT['puff'])
PUFFS = []
rnd = random.Random(1234)
for i in range(42):
    x = rnd.uniform(-90, 270); y = rnd.choice((-1, 1)) * rnd.uniform(14, 90); z = rnd.uniform(-5, 4) + (rnd.uniform(0, 16) if i % 3 == 0 else 0)
    s = rnd.uniform(2.5, 6)
    for k in range(6):
        PUFFS.append(obj('pf', puffme, (x + rnd.uniform(-1.6, 1.6) * s, y + rnd.uniform(-0.8, 0.8) * s, z + rnd.uniform(-0.2, 0.35) * s),
            scale=(s * rnd.uniform(0.6, 1.1), s * rnd.uniform(0.5, 0.9), s * rnd.uniform(0.35, 0.6))))
rnd = random.Random(99)

# --- rain, bolt
NR = 700
rbase = np.array([[rnd.uniform(-11, 11), rnd.uniform(-11, 11), rnd.uniform(0, 20)] for i in range(NR)])
rme = bpy.data.meshes.new('rain'); rme.from_pydata([(0, 0, 0)] * (NR * 4), [], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(NR)])
rme.materials.append(MAT['rain'])
RAIN = bpy.data.objects.new('rain', rme); COL.objects.link(RAIN); RAIN.visible_shadow = False; RAIN.visible_diffuse = False
cu = bpy.data.curves.new('bolt', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.09; cu.bevel_resolution = 1
sp = cu.splines.new('POLY'); pts = []
p0 = V(3, -4, 60); p1 = V(-2.5, 0, 11.1)
for i in range(15):
    f = i / 14; p = lerp(p0, p1, f)
    if 0 < i < 14: p = p + V(rnd.uniform(-2.2, 2.2), rnd.uniform(-1, 1), 0)
    pts.append(p)
sp.points.add(len(pts) - 1)
for q, p in zip(sp.points, pts): q.co = (*p, 1)
cu.materials.append(MAT['bolt'])
BOLT = bpy.data.objects.new('bolt', cu); COL.objects.link(BOLT); BOLT.visible_shadow = False

# --- lights, world, camera
SUN = light('sun', 'SUN', 2, loc=(0, 0, 50)); SUN.data.angle = 0.12
FLASH = light('flash', 'SUN', 0, (0.75, 0.8, 1.0), loc=(0, 0, 60)); FLASH.rotation_euler = (0.5, 0.2, 0.3)
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True
nt = wd.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -0.03; mr.inputs[2].default_value = 0.55
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.6
mix = nt.nodes.new('ShaderNodeMixRGB')
vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 70
lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.055
gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.04
m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 1.0
sep = nt.nodes.new('ShaderNodeSeparateXYZ')
m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'
add = nt.nodes.new('ShaderNodeMixRGB'); add.blend_type = 'ADD'; add.inputs[0].default_value = 1
bg = nt.nodes.new('ShaderNodeBackground'); wo = nt.nodes.new('ShaderNodeOutputWorld')
L_ = nt.links.new
L_(tc.outputs['Generated'], sx.inputs[0]); L_(sx.outputs['Z'], mr.inputs[0]); L_(mr.outputs[0], pw.inputs[0]); L_(pw.outputs[0], mix.inputs[0])
L_(tc.outputs['Generated'], vor.inputs['Vector']); L_(vor.outputs['Distance'], lt.inputs[0]); L_(sx.outputs['Z'], gt.inputs[0])
L_(lt.outputs[0], m1.inputs[0]); L_(gt.outputs[0], m1.inputs[1]); L_(m1.outputs[0], m2.inputs[0])
L_(vor.outputs['Color'], sep.inputs[0]); L_(m2.outputs[0], m3.inputs[0]); L_(sep.outputs[0], m3.inputs[1])
L_(mix.outputs[0], add.inputs[1]); L_(m3.outputs[0], add.inputs[2]); L_(add.outputs[0], bg.inputs[0]); L_(bg.outputs[0], wo.inputs[0])
W_MIX, W_STAR, W_BG = mix, m2, bg
wd.cycles.sampling_method = 'MANUAL'; wd.cycles.sample_map_resolution = 128
WLAST = [None]
cam = bpy.data.cameras.new('cam'); CAM = bpy.data.objects.new('cam', cam); COL.objects.link(CAM); S.camera = CAM
cam.clip_end = 5000; cam.clip_start = 0.1

S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = SAMPLES
S.cycles.use_denoising = True; S.cycles.use_adaptive_sampling = False
NB = int(os.environ.get('BOUNCE', 0))
S.cycles.max_bounces = NB; S.cycles.diffuse_bounces = NB; S.cycles.glossy_bounces = NB; S.cycles.transmission_bounces = 0
if os.environ.get('ADAPT'):
    S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = float(os.environ['ADAPT']); S.cycles.adaptive_min_samples = 4
S.cycles.use_denoising = os.environ.get('DN', '1') == '1'
try: S.cycles.denoising_prefilter = 'FAST'; S.cycles.denoising_quality = 'FAST'
except Exception as e: print('dn', e)
for m_ in bpy.data.materials: m_.cycles.emission_sampling = 'NONE'
S.cycles.transparent_max_bounces = 6; S.cycles.caustics_reflective = False; S.cycles.caustics_refractive = False
S.cycles.sample_clamp_indirect = 4; S.cycles.sample_clamp_direct = 30
S.render.use_persistent_data = True
S.render.resolution_x = W; S.render.resolution_y = H; S.render.resolution_percentage = 100
S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('THREADS', 1))
S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 93
try: S.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('look', e)

# ------------------------------------------------------------------ sky presets
SKY = dict(
    night=dict(zen=V(0.004, 0.008, 0.035), hor=V(0.03, 0.06, 0.17), sun=2.2, sunc=V(0.5, 0.65, 1.0), elev=50, az=-30, stars=6.0),
    storm=dict(zen=V(0.004, 0.005, 0.009), hor=V(0.02, 0.024, 0.035), sun=0.5, sunc=V(0.5, 0.6, 0.8), elev=60, az=-30, stars=0.0),
    dawn=dict(zen=V(0.05, 0.1, 0.32), hor=V(1.0, 0.42, 0.2), sun=3.0, sunc=V(1.0, 0.62, 0.4), elev=14, az=105, stars=0.5),
    day=dict(zen=V(0.1, 0.3, 0.85), hor=V(0.65, 0.82, 1.0), sun=4.5, sunc=V(1.0, 0.95, 0.88), elev=50, az=60, stars=0.0),
    dusk=dict(zen=V(0.05, 0.04, 0.22), hor=V(0.95, 0.3, 0.3), sun=2.4, sunc=V(1.0, 0.5, 0.45), elev=12, az=-95, stars=1.0),
)
def sky(a, b=None, f=0.0):
    A = SKY[a]
    if b is None: return dict(A)
    Bq = SKY[b]; return {k: lerp(A[k], Bq[k], f) for k in A}

# ------------------------------------------------------------------ shots
def orbit(c, r, h, a): return V(c[0] + r * math.cos(a), c[1] + r * math.sin(a), h)
def hop(t, a, b, p0, p1, h=0.6):
    f = seg(t, a, b); p = lerp(p0, p1, ss(f)); p[2] += h * math.sin(math.pi * f); return p
def face(p0, p1): return math.atan2(p1[1] - p0[1], p1[0] - p0[0])
def bez(p0, p1, p2, f): return (1 - f) ** 2 * p0 + 2 * f * (1 - f) * p1 + f * f * p2
CRUISE = 5.5
def bob(T): return V(0, 0.25 * math.sin(T * 0.5), 0.35 * math.sin(T * 0.8))
def ride(st, bp, heading=0.0):
    st['rob'].update(pos=bp + V(0, 0, 0.12), head=heading, ride=True)

def s1(T, t, u, st):
    st['cam'] = (lerp(V(55, -70, 22), V(36, -46, 13), ss(u)), V(-1, 0, 5.5), 32)
    st['rob'].update(pos=V(3, 1, 0), head=-1.0); st['fade'] = seg(t, 0.2, 3)
def s2(T, t, u, st):
    a = math.radians(lerp(-62, -15, u)); st['cam'] = (orbit((0, 0), 23, 5.5, a), V(-1, 0, 4.6), 32)
    ra = 2.2 - 0.12 * t; st['rob'].update(pos=V(5.2 * math.cos(ra), 5.2 * math.sin(ra), 0), head=ra - math.pi / 2, walk=t * 5.5)
def s3(T, t, u, st):
    rp = V(1.2, -2.2, 0)
    wv = ss(seg(t, 7.2, 8)) * (1 - ss(seg(t, 12, 13)))
    st['rob'].update(pos=rp, head=face(rp, LH), tilt=-0.5 * ss(seg(t, 0.5, 2.5)), aR=wv * (-2.7 + 0.35 * math.sin(7 * t)))
    if t < 6.5: st['cam'] = (lerp(V(5.3, -6.2, 1.0), V(4.6, -5.4, 1.25), ss(u * 2)), V(0.3, -1.6, 2.6), 30)
    else: st['cam'] = (lerp(V(-0.9, -0.2, 3.3), V(-0.7, -0.3, 3.0), seg(t, 6.5, 14)), rp + V(0, 0, 1.45), 34)
def s4(T, t, u, st):
    rp = V(5.6, -2.6, 0); wv = ss(seg(t, 6, 7)) * (1 - ss(seg(t, 11, 12)))
    st['rob'].update(pos=rp, head=-0.45, tilt=-0.25, aL=wv * (-2.7 + 0.35 * math.sin(7 * t)))
    st['cam'] = (lerp(V(1.2, 0.2, 2.3), V(0.6, 0.6, 2.8), u), V(30, -14, 7.5), 30)
def s5(T, t, u, st):
    st['rob'].update(pos=V(6.5, 0, 0), head=0.0, sit=1, yaw=0.3 * math.sin(t * 0.5), tilt=-0.15)
    st['cam'] = (lerp(V(15, -9, 2.6), V(19, -12, 5), ss(u)), V(1.5, 0, 4.8), 30)
def s6(T, t, u, st):
    st['sky'] = sky('night', 'storm', ss(seg(t, 1, 11))); st['rough'] = lerp(1, 2.0, ss(u)); st['trav'] = 1 - ss(seg(t, 3, 12))
    st['rob'].update(pos=V(6.5 - 1.2 * ss(seg(t, 3.5, 6)), 0, 0), head=0.0 + 2.6 * ss(seg(t, 3.5, 6)), sit=1 - ss(seg(t, 2, 3.5)), yaw=0.7 * math.sin(1.6 * t) * seg(t, 5, 7), tilt=-0.3,
                     walk=(t * 6 if 3.5 < t < 6 else None))
    st['cam'] = (lerp(V(10.5, -3.5, 0.9), V(10, -4.5, 1.1), u), V(5.6, 0, 1.9), 30)
    st['rain'] = ss(seg(t, 11, 15)) * 0.5
def s7(T, t, u, st):
    st['sky'] = sky('storm'); st['rough'] = 2.3; st['trav'] = 0; st['rain'] = lerp(0.5, 1, ss(seg(t, 0, 4)))
    st['cam'] = (lerp(V(5.5, -7.5, 0.7), V(4.2, -6.2, 0.8), u), V(-2.3, 0, 6.6), 22)
    fl = 1.0 if t < 7 else (0.35 + 0.65 * (math.sin(31 * t) * math.sin(7.7 * t) > -0.2))
    st['L'] = fl; rp = V(2.2, -2.8, 0)
    st['rob'].update(pos=rp, head=face(rp, LH), tilt=-0.6, aL=-0.4, aR=-0.4)
def s8(T, t, u, st):
    st['sky'] = sky('storm'); st['rough'] = 2.5; st['trav'] = 0; st['rain'] = 1
    st['cam'] = (lerp(V(3.5, -6.5, 10.2), V(2.6, -5.6, 10.4), u), LAMP + V(0, 0, 0.5), 45)
    if t < 3: Lq = 0.35 + 0.65 * (math.sin(31 * t) * math.sin(7.7 * t) > -0.2)
    elif t < 3.35: Lq = 3.0; st['bolt'] = True
    else: Lq = max(0, 1.2 * math.exp(-(t - 3.35) * 1.6) * (0.5 + 0.5 * math.sin(40 * t))) if t < 6 else 0
    st['L'] = Lq; st['lamp_rot'] = 0.9 * (T - max(0, t - 3)) ; rp = V(2.2, -2.8, 0)
    st['rob'].update(pos=rp, head=face(rp, LH), tilt=-0.6)
def s9(T, t, u, st):
    st['sky'] = sky('storm'); st['rough'] = 2.3; st['trav'] = 0; st['rain'] = lerp(1, 0.5, u); st['L'] = 0
    f = ss(seg(t, 0.5, 4.5)); rp = lerp(V(5, -3.4, 0), V(0.6, -1.9, 0), f)
    st['rob'].update(pos=rp, head=face(rp, LH + V(0, 0.8, 0)), walk=(t * 10 if 0.5 < t < 4.5 else None), tilt=-0.65 * ss(seg(t, 4.5, 6)) + 0.9 * ss(seg(t, 10, 12.5)),
                     aL=0.0, aR=-1.3 * ss(seg(t, 6, 7)) * (1 - ss(seg(t, 9, 10))))
    st['cam'] = (lerp(V(-2.8, -5.0, 0.7), V(-2.4, -4.6, 0.9), ss(u)), lerp(V(2.5, -2.6, 1.5), V(0.6, -1.9, 1.7), f), 30)
def s10(T, t, u, st):
    st['sky'] = sky('storm', 'night', ss(seg(t, 2, 14))); st['rough'] = lerp(2.3, 1.2, u); st['rain'] = 0.5 * (1 - ss(seg(t, 0, 5))); st['L'] = 0
    st['trav'] = 0.9 * ss(seg(t, 1, 4)) * (1 - ss(seg(t, 8, 14))); st['trav_r'] = 0.55 + 1.8 * u
    st['cam'] = (lerp(V(40, -50, 15), V(48, -60, 20), u), V(0, 0, 5), 32)
    st['rob'].update(pos=V(0.6, -1.9, 0), head=2.6, tilt=0.5, sit=1)
    st['fade'] = 1 - ss(seg(t, 13.2, 15))
def s11(T, t, u, st):
    st['sky'] = sky('night', 'dawn', 0.28); st['L'] = 0; st['trav'] = 0; st['fade'] = seg(t, 0, 1.5)
    rp = V(6.0, 1.0, 0); hp = abs(math.sin((t - 12) * 5.5)) * 0.35 if 12 < t < 14.9 else 0
    st['rob'].update(pos=rp + V(0, 0, hp), head=0.1, tilt=-0.4 * ss(seg(t, 4, 5)) * (1 - ss(seg(t, 8, 9.5))) + 0.35 * (1 - ss(seg(t, 2.5, 4))),
                     aR=-1.6 * ss(seg(t, 9, 10)) * (1 - ss(seg(t, 11.3, 12))), aL=-2.6 * ss(seg(t, 12, 12.4)) * (1 - ss(seg(t, 14.5, 15))))
    st['cam'] = (lerp(V(3.0, -0.5, 1.5), V(2.6, -0.3, 1.7), u), V(40, 8, 10.5), 27)
    f = seg(t, 4, 8.2)
    if 0 < f:
        def sp_(ff): return bez(V(100, 60, 85), V(150, 20, 45), V(160, 0, 2), clamp(ff))
        g = 1 if f < 1 else max(0.25, math.exp(-(t - 8.2) * 0.8))
        st['star'] = dict(pos=sp_(f), glow=1.5 * g, scale=7 * (1 if f < 1 else 0.5 + 0.5 * g), trail=[sp_(f - 0.035 * (k + 1)) for k in range(8)] if f < 1 else None, tscale=6)
def s12(T, t, u, st):
    st['sky'] = sky('night', 'dawn', lerp(0.28, 0.7, u)); st['L'] = 0; st['trav'] = 0
    st['balloon'] = dict(pos=BP, glow=ss(seg(t, 2, 9)), inflate=0.12 + 0.88 * ss(seg(t, 2, 10)))
    p0 = V(6.0, 1.0, 0); p1 = BP + V(0.2, 1.6, 0)
    if t < 6: rp = lerp(p0, p1, ss(seg(t, 0.5, 5))); hd = face(p0, p1); wk = t * 6 if 0.5 < t < 5 else None
    else: rp = p1; hd = face(p1, BP); wk = None
    if t >= 11: rp = hop(t, 11, 12, p1, BP + V(0, 0, 0.12), 1.0); hd = lerp(face(p1, BP), 0, ss(seg(t, 12, 13.5)))
    st['rob'].update(pos=rp, head=hd, walk=wk, tilt=-0.35 * ss(seg(t, 6, 7)) * (1 - seg(t, 10.5, 11)), ride=t > 11.9,
                     aL=-2.4 * ss(seg(t, 13.5, 14.2)) * (1 - ss(seg(t, 16, 17))), aR=-2.4 * ss(seg(t, 13.5, 14.2)) * (1 - ss(seg(t, 16, 17))))
    st['cam'] = (lerp(V(11.5, -9.5, 1.3), V(10.5, -8.5, 2.2), ss(u)), V(4.6, -2.4, 2.6), 30)
def s13(T, t, u, st):
    st['sky'] = sky('night', 'dawn', lerp(0.7, 1, u)); st['L'] = 0; st['trav'] = 0
    f = ss(seg(t, 0.5, 18)); bp = BP + V(13 * f * f, 2.6 * f, 9 * f) + bob(T) * f
    st['balloon'] = dict(pos=bp, glow=1, inflate=1); ride(st, bp); st['rob'].update(yaw=0.5 * math.sin(t * 0.8), aR=-2.6 * seg(t, 2, 3) * (1 - seg(t, 6, 7)) + 0.3 * math.sin(7 * t) * (2 < t < 7))
    st['cam'] = (V(9.5, -10.5, 1.0), bp + V(0, 0, 2.4), lerp(28, 34, u))
def s14(T, t, u, st):
    st['sky'] = sky('dawn', 'day', ss(seg(t, 3, 21)))
    bp = V(lerp(14, 54, u), 0, CRUISE) + bob(T); st['balloon'] = dict(pos=bp, glow=0.8, inflate=1); ride(st, bp)
    st['cam'] = (V(bp[0] + 7 - 6 * u, -30 + 5 * u, 10 - 2 * u), V(bp[0] + 1.5, 0, 6.3), 30); st['L'] = 0; st['trav'] = 0
def s15(T, t, u, st):
    st['sky'] = sky('day'); bp = V(lerp(54, 76, u), 0, CRUISE) + bob(T); st['balloon'] = dict(pos=bp, glow=0.8, inflate=1); ride(st, bp)
    st['rob'].update(yaw=0.9 * math.sin(t * 0.6) + 0.6 * ss(seg(t, 8, 10)), tilt=-0.1 + 0.25 * ss(seg(t, 8, 10)) * (1 - ss(seg(t, 15, 17))),
                     aL=-2.5 * ss(seg(t, 10, 11)) * (1 - ss(seg(t, 14, 15))) + 0.3 * math.sin(7 * t) * (10 < t < 15))
    st['cam'] = (bp + V(3.4 - 1.0 * u, -3.4, 1.9), bp + V(0, 0.3, 1.9), 38); st['L'] = 0; st['trav'] = 0
def s16(T, t, u, st):
    st['sky'] = sky('day', 'dusk', ss(seg(t, 4, 25))); bp = V(lerp(84, 124, u), 0, CRUISE) + bob(T)
    st['balloon'] = dict(pos=bp, glow=1, inflate=1); ride(st, bp); st['L'] = 0; st['trav'] = 0
    if t < 12.5: st['cam'] = (V(105.3, -17.5, 0.9), lerp(V(105, -10, 3.4), bp + V(0, 0, 2), 0.75), 26)
    else: st['cam'] = (bp + V(8.5 - 0.12 * (t - 12.5), -4.2, -1.2), bp + V(0, 0, 2.3), 34)
def s17(T, t, u, st):
    st['sky'] = sky('dusk', 'night', ss(seg(t, 0, 10))); bp = V(lerp(118, 140, u), -2.2 * u, CRUISE) + bob(T)
    st['balloon'] = dict(pos=bp, glow=1, inflate=1); ride(st, bp); st['L'] = 0; st['trav'] = 0
    st['cam'] = (bp + V(-8.5, -3.2 + 1.5 * u, 3.4), V(160, 0, 4.5), 38)
    st['star'] = dict(pos=C + V(0, 0, 1.5), glow=0.2, scale=1)
def trapped(T): return dict(pos=C + V(0, 0, 1.45 + 0.05 * math.sin(T * 2)), glow=0.16 + 0.07 * math.sin(T * 3.1) * math.sin(T * 0.9), scale=1)
def s18(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['star'] = trapped(T)
    f = ss(seg(t, 0, 9)); bp = lerp(V(140, -2.2, CRUISE), LP, f) + bob(T) * (1 - f)
    st['balloon'] = dict(pos=bp, glow=1 - 0.5 * ss(seg(t, 9, 12)), inflate=1); p1 = V(155.0, -1.6, 0)
    if t < 10.5: ride(st, bp)
    else: st['rob'].update(pos=hop(t, 10.5, 11.6, LP + V(0, 0, 0.12), p1, 1.0), head=0.3, yaw=0.6 * math.sin((t - 11.6) * 1.4) * (t > 11.6), tilt=-0.3 * seg(t, 12, 13))
    a = math.radians(lerp(205, 245, u)); st['cam'] = (orbit(C, 25, 6.5 - 2 * u, a), V(157.5, -0.5, 2.6), 30)
def s19(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['star'] = trapped(T); st['balloon'] = dict(pos=LP, glow=0.5, inflate=1)
    f = ss(seg(t, 0.5, 17)); p0, p1, p2 = V(155.0, -1.6, 0), V(156.3, -4.2, 0), V(158.0, -1.6, 0)
    rp = bez(p0, p1, p2, f); d = bez(p0, p1, p2, min(1, f + 0.02)) - bez(p0, p1, p2, max(0, f - 0.02))
    mv = 0.5 < t < 17
    st['rob'].update(pos=rp, head=math.atan2(d[1], d[0]) if mv else face(p2, C), walk=t * 4.5 if mv else None, yaw=0.8 * math.sin(t * 0.9) * (1 - seg(t, 15, 17)), tilt=-0.25)
    st['cam'] = (rp + V(-2.6 + 2.2 * u, -5.2, 1.0), rp + V(0.6, 0, 1.6), 30)
def s20(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['star'] = trapped(T); st['balloon'] = dict(pos=LP, glow=0.5, inflate=1)
    rp = V(158.0, -1.6, 0); st['rob'].update(pos=rp, head=face(rp, C), tilt=-0.1 + 0.2 * math.sin(t * 0.7), yaw=0.25 * math.sin(t * 1.3), aR=-1.2 * ss(seg(t, 9, 11)) * (1 - ss(seg(t, 14, 16))))
    st['cam'] = (lerp(V(160.9, -6.6, 1.1), V(160.4, -5.6, 1.3), ss(u)), V(159.0, -0.8, 1.5), lerp(27, 30, u))
def s21(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['star'] = trapped(T); st['balloon'] = dict(pos=LP, glow=0.5, inflate=1)
    p0 = V(158.0, -1.6, 0); p1 = V(158.75, -1.05, 0); hd = face(p0, C); f = ss(seg(t, 0.5, 2))
    push = ss(seg(t, 2, 3)) * (1 - ss(seg(t, 10.5, 11.5))); rock = 0.09 * math.sin(t * 5) * push
    back = ss(seg(t, 11.5, 13.5)); rp = lerp(lerp(p0, p1, f), p0 + V(-0.5, -0.3, 0), back) + V(math.cos(hd), math.sin(hd), 0) * rock
    st['rob'].update(pos=rp, head=hd, aL=-1.45 * push, aR=-1.45 * push, lean=0.22 * push + rock, walk=(t * 6 if (0.5 < t < 2 or 11.5 < t < 13.5) else None),
                     sit=ss(seg(t, 14, 15.5)), tilt=0.15 * push + 0.55 * ss(seg(t, 15, 17)))
    st['cage_shake'] = 0.03 * math.sin(t * 5) * push
    st['cam'] = (lerp(V(160.8, -5.8, 2.1), V(160.3, -5.2, 1.4), ss(u)), lerp(V(159.0, -0.9, 1.3), V(158.3, -1.4, 1.1), back), 32)
def hand_pos(rp, hd): return rp + V(0.62 * math.cos(hd) + 0.5 * math.sin(hd), 0.62 * math.sin(hd) - 0.5 * math.cos(hd), 1.2)
def s22(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['balloon'] = dict(pos=LP, glow=0.5, inflate=1)
    p0 = V(157.5, -1.9, 0); p1 = V(158.8, -1.0, 0); hd = face(p0, C); f = ss(seg(t, 1.5, 3.5))
    rp = lerp(p0, p1, f); give = ss(seg(t, 5, 15)); reach = ss(seg(t, 3.5, 5)) * (1 - ss(seg(t, 16.5, 18)))
    st['rob'].update(pos=rp, head=hd, sit=1 - ss(seg(t, 0, 1.5)), walk=(t * 6 if 1.5 < t < 3.5 else None), aR=-1.55 * reach, tilt=0.55 * (1 - ss(seg(t, 0, 2))) - 0.1,
                     eye=lerp(1, 0.28, give) * (1 + 0.12 * math.sin(t * 9) * (5 < t < 15)))
    sp_ = C + V(0, 0, 1.45 + 0.9 * ss(seg(t, 14, 20)))
    tr = None
    if 5 < t < 15.5:
        hp = hand_pos(rp, hd); tr = [lerp(hp, sp_, (t * 0.55 + k / 8) % 1) + V(0, 0, 0.12 * math.sin(k * 2.4 + t * 3)) for k in range(8)]
    st['star'] = dict(pos=sp_, glow=lerp(0.16, 1.25, give) + 0.08 * math.sin(t * 6), scale=lerp(0.85, 1.15, give), trail=tr, tscale=0.8, spin=t * (0.5 + 3 * give))
    st['cry_glow'] = 1 + 1.6 * give * (0.75 + 0.25 * math.sin(t * 4)); st['cry'] = ss(seg(t, 11, 18))
    a = math.radians(lerp(-62, -32, u)); st['cam'] = (orbit(V(159.0, -0.8), 4.7 + 0.5 * u, 1.4 + 0.5 * u, a), V(159.1, -0.7, 1.6 + 0.5 * ss(seg(t, 14, 20))), 36)
def circ(c, T, r=1.5, w=2.2, h=1.6): return c + V(r * math.cos(w * T), r * math.sin(w * T), h + 0.4 * math.sin(1.7 * T))
def s23(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['balloon'] = dict(pos=LP, glow=0.5, inflate=1); st['cry'] = 1; st['cry_glow'] = 2.2
    rp = V(158.8, -1.0, 0) + V(-1.6, -0.9, 0) * ss(seg(t, 1, 3)); f = ss(seg(t, 0.5, 4))
    def sp_(tt): return lerp(C + V(0, 0, 2.35 + 3 * ss(seg(tt - START['s23'], 0, 2))), circ(rp, tt), ss(seg(tt - START['s23'], 1.5, 5)))
    st['star'] = dict(pos=sp_(T), glow=1.3, scale=1.15, trail=[sp_(T - 0.07 * (k + 1)) for k in range(8)], tscale=1, spin=T * 4)
    sp = sp_(T); hd = face(rp, C)
    st['rob'].update(pos=rp + V(0, 0, 0.3 * abs(math.sin(t * 5)) * (9 < t < 13)), head=hd, eye=0.28, yaw=clamp(((face(rp, sp) - hd + math.pi) % (2 * math.pi)) - math.pi, -1.2, 1.2) * seg(t, 3, 5),
                     tilt=-0.3, aL=-2.6 * ss(seg(t, 8.5, 9.5)), aR=-2.6 * ss(seg(t, 8.5, 9.5)), walk=(t * 6 if 1 < t < 3 else None))
    st['cam'] = (lerp(V(152.5, -9.5, 1.6), V(150.5, -12, 3.0), ss(u)), V(158.3, -0.8, 2.6), 28)
def home_path(x): return V(x, -2.2 * seg(x, 120, 153), CRUISE)
def s24(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['cry'] = 1; st['cry_glow'] = 2.2
    f = ss(seg(t, 1, 18)); bp = lerp(LP, V(144, -2.2, CRUISE), f) + bob(T) * f
    st['balloon'] = dict(pos=bp, glow=0.9, inflate=1); ride(st, bp, math.pi); st['rob'].update(eye=0.28, yaw=0.5 * math.sin(t * 0.9))
    def sp_(tt): return circ(bp + V(0, 0, 0.6), tt, 2.6, 1.6, 1.8)
    st['star'] = dict(pos=sp_(T), glow=1.3, scale=1.15, trail=[sp_(T - 0.07 * (k + 1)) for k in range(8)], tscale=1, spin=T * 4)
    st['cam'] = (V(139.5, -9.5, 2.2), bp + V(1.5, 0.5, 2.6), 28)
def lead(bp, T): return bp + V(-4.5 + 0.8 * math.sin(T * 0.9), 1.2 * math.sin(T * 1.3), 2.2 + 0.9 * math.sin(T * 1.7))
def s25(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0; st['cry'] = 1; st['cry_glow'] = 2.2
    def bp_(tt): return V(lerp(144, 100, (tt - START['s25']) / 22), 0, CRUISE) + bob(tt)
    bp = bp_(T); st['balloon'] = dict(pos=bp, glow=0.9, inflate=1); ride(st, bp, math.pi); st['rob'].update(eye=0.26, yaw=0.3 * math.sin(t))
    st['star'] = dict(pos=lead(bp, T), glow=1.3, scale=1.15, trail=[lead(bp_(T - 0.09 * (k + 1)), T - 0.09 * (k + 1)) for k in range(8)], tscale=1, spin=T * 4)
    st['cam'] = (V(bp[0] - 9 + 5 * u, -26 + 6 * u, 9 - 2 * u), bp + V(-2.5, 0, 1.6), 32)
def shake(T, k=1): return V(0.3 * math.sin(T * 2.3), 0.6 * math.sin(T * 3.1), 0.5 * math.sin(T * 4.3)) * k
def s26(T, t, u, st):
    f = ss(seg(t, 0, 6)); st['sky'] = sky('night', 'storm', f); st['L'] = 0; st['trav'] = 0; st['rain'] = ss(seg(t, 2, 7)); st['rough'] = 1 + 1.5 * f
    def bp_(tt): return V(lerp(100, 82, (tt - START['s26']) / 18), 0, CRUISE) + shake(tt, f)
    bp = bp_(T); st['balloon'] = dict(pos=bp, glow=0.9, inflate=1, sway=0.16 * math.sin(T * 2.6) * f); ride(st, bp, math.pi)
    st['rob'].update(eye=0.24 * (1 - 0.5 * (math.sin(t * 13) > 0.6) * seg(t, 8, 18)), yaw=0.8 * math.sin(t * 2), tilt=-0.2)
    st['star'] = dict(pos=lead(bp, T), glow=1.3, scale=1.15, trail=[lead(bp_(T - 0.09 * (k + 1)), T - 0.09 * (k + 1)) for k in range(8)], tscale=1, spin=T * 4)
    st['cam'] = (V(bp[0] - 7.5 + 0.1 * t, -7.5, CRUISE + 0.5), V(bp[0] - 0.5, 0, CRUISE + 2.6), 28)
def s27(T, t, u, st):
    st['sky'] = sky('storm'); st['L'] = 0; st['trav'] = 0; st['rain'] = 1; st['rough'] = 2.5
    sink = ss(seg(t, 7, 16)); bp = V(82 - 0.4 * t, 0, CRUISE - 6.8 * sink) + shake(T, 1 - 0.5 * sink)
    dim = ss(seg(t, 5.5, 11)); st['balloon'] = dict(pos=bp, glow=lerp(0.9, 0.08, dim), inflate=1 - 0.1 * dim, sway=0.14 * math.sin(T * 2.6)); ride(st, bp, math.pi)
    e = 0.24 * (1 - seg(t, 2, 7.5)) * (0.4 + 0.6 * (math.sin(t * 17) * math.sin(t * 5.1) > -0.3)) if t < 7.5 else 0
    st['rob'].update(eye=e, tilt=0.75 * ss(seg(t, 6.5, 9)), yaw=0.5 * math.sin(t * 2) * (1 - seg(t, 4, 7)), lean=-0.12 * ss(seg(t, 7, 9)))
    def sp_(tt): return circ(bp + V(0, 0, 0.2), tt, 2.4, 3.2, 1.8)
    st['star'] = dict(pos=sp_(T), glow=1.3, scale=1.15, trail=[sp_(T - 0.06 * (k + 1)) for k in range(8)], tscale=1, spin=T * 5)
    st['cam'] = (bp + V(-3.3, -2.7, 1.9) - shake(T, 0.8), V(bp[0], 0, bp[2] + 1.7), 36)
def s28(T, t, u, st):
    st['L'] = 0; st['trav'] = 0; st['rain'] = 1 - 0.6 * ss(seg(t, 12, 18)); st['rough'] = 2.5; st['sky'] = sky('storm', 'night', 0.5 * ss(seg(t, 11, 18)))
    rise = ss(seg(t, 5.5, 18)); bp = V(75.6 - 0.5 * t, 0, CRUISE - 6.8 + 17 * rise) + shake(T, 0.5)
    g = lerp(0.08, 2.6, ss(seg(t, 4.6, 6.5))); st['balloon'] = dict(pos=bp, glow=g, inflate=0.9 + 0.1 * ss(seg(t, 4.6, 6.5)), sway=0.1 * math.sin(T * 2.6), gold=ss(seg(t, 4.6, 6.5))); ride(st, bp, math.pi)
    st['rob'].update(eye=0, tilt=0.75, lean=-0.12)
    env = bp + V(0, 0, 4.2)
    if t < 5:
        def sp_(tt): return lerp(circ(bp + V(0, 0, 0.2), tt, 2.4, 3.2, 1.8), env, ss(seg(tt - START['s28'], 2.5, 4.8)))
        st['star'] = dict(pos=sp_(T), glow=1.5, scale=1.15 * (1 - ss(seg(t, 4.4, 5))), trail=[sp_(T - 0.06 * (k + 1)) for k in range(8)], tscale=1, spin=T * 5)
    st['cam'] = (V(bp[0] - 9, -13, -3.0 + 6 * rise), bp + V(0, 0, 2.6), 28)
def s29(T, t, u, st):
    st['sky'] = sky('storm', 'night', 0.5 + 0.5 * ss(seg(t, 0, 5))); st['rain'] = 0.4 * (1 - ss(seg(t, 0, 3))); st['rough'] = lerp(2.5, 1.2, ss(u)); st['L'] = 0; st['trav'] = 0
    bp = V(lerp(62, 13, ss(u) * 0.6 + u * 0.4), -1.5 * u, lerp(11.5, 9.5, u)) + bob(T)
    st['balloon'] = dict(pos=bp, glow=2.6, inflate=1, gold=1); ride(st, bp, math.pi); st['rob'].update(eye=0, tilt=0.75, lean=-0.12)
    st['cam'] = (bp + V(9.5, -3.5 + 1.5 * u, 3.2), V(-2.5, 0, 6.5), 38)
TOP = V(2.7, -1.7, 5.2)
def s30(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 0; st['trav'] = 0
    f = ss(seg(t, 0, 8)); bp = lerp(V(13, -1.5, 9.5), TOP, f) + bob(T) * 0.5
    out_ = ss(seg(t, 9, 10.5)); st['balloon'] = dict(pos=bp, glow=lerp(2.6, 0.6, out_), inflate=1, gold=1 - out_); ride(st, bp, math.pi); st['rob'].update(eye=0, tilt=0.75, lean=-0.12)
    if t > 9:
        env = bp + V(0, 0, 4.2)
        def sp_(tt):
            q = tt - START['s30']; return bez(env, env + V(-2.5, -2.2, 2.3), LAMP, ss(seg(q, 9.5, 15.5)))
        st['star'] = dict(pos=sp_(T), glow=1.5, scale=1.15 * ss(seg(t, 9, 10)), trail=[sp_(T - 0.08 * (k + 1)) for k in range(8)], tscale=1, spin=T * 4)
    st['cam'] = (lerp(V(8.5, -12, 8.6), V(6.5, -10, 9.6), ss(u)), V(-0.8, 0, 9.3), 34)
def ignite(q):  # q seconds since s31 start
    if q < 2: return 0.0
    if q < 3: return 3.2 * ss(q - 2)
    return 1.3 + 1.9 * math.exp(-(q - 3) * 1.2)
def s31(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = ignite(t); st['lamp_rot'] = 0.9 * max(0, t - 2.4) + 1.0; st['trav'] = 0
    bp = lerp(TOP, BP, ss(seg(t, 4, 15))) + bob(T) * 0.4 * (1 - seg(t, 11, 15)); st['balloon'] = dict(pos=bp, glow=0.5, inflate=1); ride(st, bp, math.pi + 2.2 * ss(seg(t, 4, 15)))
    st['rob'].update(eye=0, tilt=0.75, lean=-0.12)
    if t < 2.6: st['star'] = dict(pos=LAMP, glow=1.5 + 0.5 * t, scale=1.15 + 0.2 * t, spin=T * (4 + 6 * t))
    if t < 4: st['cam'] = (lerp(V(5.5, -9, 9.8), V(4.6, -8, 9.9), t / 4), V(-1.6, 0, 9.2), 40)
    else: st['cam'] = (lerp(V(30, -38, 9), V(40, -50, 14), ss(seg(t, 4, 17))), V(-1, 0, 6.2), 30)
def s32(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 1.3; st['lamp_rot'] = 0.9 * (t + 14.6) + 1.0; st['trav'] = 0.5 * u
    st['balloon'] = dict(pos=BP, glow=0.5, inflate=1)
    wake = ss(seg(t, 3.5, 6)); e = wake * (0.5 + 0.5 * (math.sin(t * 19) > -0.4)) if t < 6 else 1.0
    p1 = V(2.2, 0.2, 0); hd0 = math.pi + 2.2
    if t < 9.5: st['rob'].update(pos=BP + V(0, 0, 0.12), head=hd0, ride=True, eye=e, tilt=0.75 * (1 - ss(seg(t, 5.5, 7.5))) - 0.5 * ss(seg(t, 7, 8.5)), lean=-0.12 * (1 - wake), yaw=0.8 * math.sin((t - 6) * 1.6) * seg(t, 6, 7))
    else:
        rp = hop(t, 9.5, 10.6, BP + V(0, 0, 0.12), p1, 1.0); wv = ss(seg(t, 11.5, 12.2))
        st['rob'].update(pos=rp, head=lerp(hd0, face(p1, LH), ss(seg(t, 9.5, 11))), eye=1, tilt=-0.55 * ss(seg(t, 10.5, 11.5)), aR=wv * (-2.7 + 0.35 * math.sin(7 * t)), aL=wv * (-2.7 - 0.35 * math.sin(7 * t)))
    if t < 9.5: st['cam'] = (lerp(V(9.4, -7.0, 1.2), V(9.9, -6.6, 1.5), u), V(4.6, -2.0, 1.9), 32)
    else: st['cam'] = (lerp(V(6.0, 1.7, 0.8), V(6.4, 1.9, 0.9), seg(t, 9.5, 15)), lerp(V(1.5, 0, 2.0), V(-0.3, 0, 4.6), ss(seg(t, 10.5, 13.5))), 26)
def s33(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 1.3; st['lamp_rot'] = 0.9 * (t + 29.6) + 1.0
    st['trav'] = 0.5 + 0.5 * ss(u); st['trav_r'] = lerp(2.2, 1, ss(seg(t, 0, 14))); st['far'] = seg(t, 3, 15)
    st['rob'].update(pos=V(6.5, 0, 0), head=0.0, sit=ss(seg(t, 2, 4)), tilt=-0.2)
    st['cam'] = (lerp(V(26, -34, 9), V(50, -66, 30), ss(u)), lerp(V(0, 0, 6), V(0, 20, 10), ss(u)), 30)
def s34(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 1.3; st['lamp_rot'] = 0.9 * (t + 47.6) + 1.0; st['far'] = 1
    st['rob'].update(pos=V(6.5, 0, 0), head=0.0, sit=1, yaw=0.3 * math.sin(t * 0.5), tilt=-0.2)
    st['cam'] = (lerp(V(15, -9, 2.6), V(18, -11, 4.5), ss(u)), V(1.5, 0, 4.8), 30)
def s35(T, t, u, st):
    st['sky'] = sky('night'); st['L'] = 1.3; st['lamp_rot'] = 0.9 * (t + 59.6) + 1.0; st['far'] = 1
    st['rob'].update(pos=V(6.5, 0, 0), head=0.0, sit=1, tilt=-0.2)
    st['cam'] = (lerp(V(18, -11, 4.5), V(19, -11.6, 5.2), u), lerp(V(1.5, 0, 4.8), V(1.5, 0, 34), ss(seg(t, 0, 8))), 30)
    st['fade'] = 1 - ss(seg(t, 6.5, 9.8))
FN = dict(s1=s1, s2=s2, s3=s3, s4=s4, s5=s5, s6=s6, s7=s7, s8=s8, s9=s9, s10=s10, s11=s11, s12=s12, s13=s13, s14=s14, s15=s15, s16=s16, s17=s17,
          s18=s18, s19=s19, s20=s20, s21=s21, s22=s22, s23=s23, s24=s24, s25=s25, s26=s26, s27=s27, s28=s28, s29=s29, s30=s30, s31=s31, s32=s32, s33=s33, s34=s34, s35=s35)

# ------------------------------------------------------------------ apply
def state(T):
    for n, d in SHOTS:
        if T < START[n] + d - 1e-6: break
    t = T - START[n]
    st = dict(cam=None, rob=dict(pos=V(3, 0, 0), head=0.0, walk=None, sit=0.0, tilt=0.0, yaw=0.0, aL=0.0, aR=0.0, eye=1.0, lean=0.0, ride=False),
              L=1.0, lamp_rot=T * 0.9, sky=sky('night'), balloon=None, star=None, cry=0.0, cry_glow=1.0, rain=0.0, rough=1.0,
              trav=1.0, trav_r=1.0, far=0.0, fade=1.0, bolt=False, cage_shake=0.0)
    FN[n](T, t, t / d, st)
    return st

def cull_puffs():
    cams = np.array([state(f / FPS)['cam'][0] for f in range(0, NFRAMES, 3)])
    n = 0
    for o in PUFFS:
        d = (cams - np.array(o.location)) / (np.array(o.scale) * 1.6 + 1.0)
        if (np.sum(d * d, 1) < 1).any(): o.location.z = -500; n += 1
    print('culled puffs', n, flush=True)

def apply(frame):
    T = frame / FPS
    st = state(T)
    cp, ct_, lens = st['cam']
    CAM.location = tuple(cp); d = Vector(tuple(ct_ - cp)); CAM.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    # sky / sun
    sk = st['sky']; fl = flash(T) if st['rain'] > 0.05 else 0.0
    key = (tuple(np.round(sk['hor'], 4)), tuple(np.round(sk['zen'], 4)), round(float(sk['stars']), 3), round(fl, 3))
    if key != WLAST[0]:
        WLAST[0] = key
        W_MIX.inputs[1].default_value = (*sk['hor'], 1); W_MIX.inputs[2].default_value = (*sk['zen'], 1)
        W_STAR.inputs[1].default_value = sk['stars']; W_BG.inputs[1].default_value = 1.0 + 14 * fl
    SUN.data.energy = sk['sun']; SUN.data.color = tuple(sk['sunc'])
    SUN.rotation_euler = (math.radians(90 - sk['elev']), 0, math.radians(sk['az']))
    FLASH.data.energy = 9 * fl
    BOLT.hide_render = not st['bolt']
    S.view_settings.exposure = math.log2(max(st['fade'], 1e-4)) if st['fade'] < 0.999 else 0.0
    # sea
    cx = round(ct_[0] / CELL) * CELL; cy = round(ct_[1] / CELL) * CELL
    X = gx.ravel() + cx; Y = gy.ravel() + cy
    co = np.stack([X, Y, sea_z(X, Y, T * 0.45, st['rough'])], 1).astype(np.float32)
    seame.vertices.foreach_set('co', co.ravel()); seame.update()
    # lamp
    Lq = st['L']; set_emit('lamp', 2 + 28 * Lq if Lq > 0.01 else 0.15); LAMPL.data.energy = 3500 * Lq
    BEAM_L.inputs[1].default_value = 0.55 * min(Lq, 1.6); LROT.rotation_euler = (0, 0, st['lamp_rot'])
    # robot
    rb = st['rob']; p = rb['pos']
    R.location = (p[0], p[1], p[2] - 0.38 * rb['sit']); R.rotation_euler = (0, 0, rb['head']); RB.rotation_euler = (0, rb['lean'], 0)
    HEAD.rotation_euler = (0, rb['tilt'], rb['yaw'])
    sw = 0.0; bobz = 0.0
    if rb['walk'] is not None: sw = 0.65 * math.sin(rb['walk']); bobz = 0.05 * abs(math.cos(rb['walk']))
    RB.location = (0, 0, bobz)
    LEG['L'].rotation_euler = (0, sw - 1.5 * rb['sit'], 0); LEG['R'].rotation_euler = (0, -sw - 1.5 * rb['sit'], 0)
    ARM['L'].rotation_euler = (0.12, rb['aL'] - sw * 0.7, 0); ARM['R'].rotation_euler = (-0.12, rb['aR'] + sw * 0.7, 0)
    for k in ('L', 'R'):
        s_ = 0.0 if rb['ride'] else 1.0; LEG[k].scale = (s_, s_, s_)
    e = rb['eye']; set_emit('eye', 0.05 + 9 * e); EYEL.data.energy = 30 * e
    # balloon
    bl = st['balloon']
    if bl is None: B.location = (0, 0, -500)
    else:
        B.location = tuple(bl['pos']); B.rotation_euler = (bl.get('sway', 0.0), 0, 0)
        i = bl['inflate']; ENVP.scale = (0.25 + 0.75 * i, 0.25 + 0.75 * i, i)
        gd = bl.get('gold', 0.0); col = lerp(V(0.95, 0.22, 0.05), V(1.0, 0.7, 0.2), gd)
        colb = lerp(V(1.0, 0.85, 0.6), V(1.0, 0.95, 0.75), gd)
        ENVMIX.inputs[1].default_value = (*col, 1); ENVMIX.inputs[2].default_value = (*colb, 1)
        set_emit('env', 0.06 + 0.5 * bl['glow']); ENVL.data.energy = 350 * bl['glow']; ENVL.data.color = tuple(col)
    # star
    sr = st['star']
    if sr is None:
        ST.location = (0, 0, -500); STL.data.energy = 0
        for o in TRAIL: o.location = (0, 0, -500)
    else:
        ST.location = tuple(sr['pos']); sc = sr['scale']; ST.scale = (sc, sc, sc); sp_ = sr.get('spin', T * 1.5); ST.rotation_euler = (sp_ * 0.7, sp_ * 0.4, sp_)
        set_emit('star', 0.3 + 2.3 * sr['glow']); STL.data.energy = 420 * sr['glow'] * sc
        tr = sr.get('trail'); ts = sr.get('tscale', 1)
        for k, o in enumerate(TRAIL):
            if tr is None: o.location = (0, 0, -500)
            else:
                o.location = tuple(tr[k]); q = ts * (1 - k / 9); o.scale = (q, q, q)
    # crystals
    cg = st['cry_glow']
    for n in ('cry1', 'cry2', 'cry3'): set_emit(n, 1.6 * cg)
    for l in CRYL: l.data.energy = 500 * cg
    op = st['cry']
    for i, (pv, a) in enumerate(CAGE):
        pv.rotation_euler = (0, lerp(-0.33, 0.75, op) + st['cage_shake'] * (1 if i % 2 else -0.6), a)
    for (o, r_, w_, ph, h_, hv) in FLY:
        o.location = (C[0] + r_ * math.cos(w_ * T + ph), C[1] + r_ * math.sin(w_ * T + ph), h_ + 0.6 * math.sin(hv * T + ph))
    # travellers
    tv = st['trav']; set_emit('trav', 7 * tv)
    for (o, r_, ph, w_, h_, hp_) in TRAV:
        if tv < 0.01: o.location = (0, 0, -500)
        else:
            rr = r_ * st['trav_r']; o.location = (rr * math.cos(ph + w_ * T), rr * math.sin(ph + w_ * T), h_ + 1.5 * math.sin(0.3 * T + hp_) + 8 * (st['trav_r'] - 1))
    fr = st['far']
    for k, i in enumerate(FAR_ORDER):
        pv, r_, ph, lo = FAR[i]; on = ss(clamp((fr * 8 - k) * 2.5)) if fr > 0 else 0
        pv.location.z = 0 if fr > 0 else -500
        r_.scale = (on, on, on); r_.rotation_euler = (0, 0, ph + T * 0.7)
        lo.scale = (max(on, 0.001),) * 3
    # rain
    rn = st['rain']
    if rn < 0.02: RAIN.hide_render = True
    else:
        RAIN.hide_render = False; set_emit('rain', 0.9 * rn)
        mid = cp + (ct_ - cp) / max(1e-6, np.linalg.norm(ct_ - cp)) * 8
        z = (rbase[:, 2] - 15 * T) % 20; x = rbase[:, 0] + 0.22 * z; y = rbase[:, 1]
        base = np.stack([x + mid[0] - 2, y + mid[1], z + mid[2] - 9], 1)
        base[np.linalg.norm(base - cp, axis=1) < 4.5, 2] = -500
        fw = (ct_ - cp); right = np.array([fw[1], -fw[0], 0.0]); right /= max(1e-6, np.linalg.norm(right)); right *= 0.009
        up = np.array([0.2, 0, 0.9]) * (0.75 * rn + 0.2)
        vv = np.empty((NR, 4, 3), dtype=np.float32)
        vv[:, 0] = base - right; vv[:, 1] = base + right; vv[:, 2] = base + right + up; vv[:, 3] = base - right + up
        rme.vertices.foreach_set('co', vv.ravel()); rme.update()

def render(frame, path):
    apply(frame)
    tmp = path + '.tmp.jpg'
    S.render.filepath = tmp; bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)

if __name__ == '__main__':
    if '--' in sys.argv: sys.argv = [sys.argv[0]] + sys.argv[sys.argv.index('--') + 1:]
    if os.environ.get('GPU'):
        pr = bpy.context.preferences.addons['cycles'].preferences
        for dt in ('OPTIX', 'CUDA'):
            try:
                pr.compute_device_type = dt; pr.get_devices()
                if any(d.type == dt for d in pr.devices): break
            except Exception as e: print('dev', dt, e)
        for d in pr.devices: d.use = d.type != 'CPU'
        print('DEVICES', pr.compute_device_type, [(d.name, d.use) for d in pr.devices], flush=True)
        S.cycles.device = 'GPU'; S.render.threads_mode = 'AUTO'
        try: S.cycles.denoiser = 'OPTIX'
        except Exception as e: print('den', e)
    cull_puffs()
    mode = sys.argv[1]
    if mode == 'still':
        os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stills'), exist_ok=True)
        import time
        for f in sys.argv[2:]:
            t0 = time.time(); render(int(float(f) * FPS), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stills', 't%s.jpg' % f)); print('TIME', f, round(time.time() - t0, 2), flush=True)
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); os.makedirs(OUT, exist_ok=True)
        lo = int(os.environ.get('LO', 0)); hi = int(os.environ.get('HI', NFRAMES))
        for f in range(lo, hi):
            if f % n != i: continue
            path = os.path.join(OUT, '%05d.jpg' % f)
            if os.path.exists(path): continue
            render(f, path)
            if f % 60 == i: print('done', f, flush=True)
