import bpy, math, base64, os, tempfile

# Blender 1 unit = 10 mm. Clears the open scene.
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, color, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


silver = mat("silver", (0.55, 0.55, 0.55), 1, 0.22)
black = mat("black", (0.006, 0.006, 0.006), 0, 0.35)
white = mat("white", (0.75, 0.75, 0.75), 0, 0.5)

def mesh(name, verts, faces, m, bevel=0.02):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 3, "ANGLE"
    return o

def ring(r, R, z, h, m, N=180):
    v = []
    for rad, zz in ((r, z), (R, z), (R, z+h), (r, z+h)):
        v += [(rad*math.cos(2*math.pi*i/N), rad*math.sin(2*math.pi*i/N), zz) for i in range(N)]
    f = [(k*N+i, (k+1)%4*N+i, (k+1)%4*N+(i+1)%N, k*N+(i+1)%N) for k in range(4) for i in range(N)]
    return mesh("ring", v, f, m)

def prism(pts, z, h, m):
    n = len(pts)
    v = [(x, y, z) for x, y in pts] + [(x, y, z+h) for x, y in pts]
    f = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    f += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    return mesh("prism", v, f, m)

def bar(a, b, w, z, h, m):
    dx, dy = b[0]-a[0], b[1]-a[1]
    l = math.hypot(dx, dy)
    ox, oy = -dy/l*w/2, dx/l*w/2
    return prism([(a[0]-ox, a[1]-oy), (b[0]-ox, b[1]-oy), (b[0]+ox, b[1]+oy), (a[0]+ox, a[1]+oy)], z, h, m)

def text(body, size, x, y, z, m):
    c = bpy.data.curves.new(body, "FONT")
    c.body, c.size = body, size
    c.align_x, c.align_y = "CENTER", "CENTER"
    c.extrude, c.offset = 0.08, size*0.018
    c.materials.append(m)
    o = bpy.data.objects.new(body, c)
    o.location = (x, y, z)
    sc.collection.objects.link(o)

def plate(x, y, w, h, label, size):
    for width, height, z, t, m in ((w, h, 0.2, 0.25, black), (w-0.16, h-0.16, 0.4, 0.1, white)):
        a, b = width/2, height/2
        prism([(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)], z, t, m)
    text(label, size, x, y, 0.56, black)

clear = mat("clear", (0.95, 0.95, 0.95), 0, 0.06)
b = clear.node_tree.nodes["Principled BSDF"]
b.inputs["IOR"].default_value = 1.52
b.inputs["Transmission Weight" if "Transmission Weight" in b.inputs else "Transmission"].default_value = 1.0
tray = mat("tray", (0.012, 0.012, 0.012), 0, 0.28)
ink = mat("ink", (0.004, 0.004, 0.004), 0, 0.5)

# brushed look on the silver
tan = silver.node_tree.nodes.new("ShaderNodeTangent")
tan.direction_type, tan.axis = "RADIAL", "Z"
sb = silver.node_tree.nodes["Principled BSDF"]
silver.node_tree.links.new(tan.outputs[0], sb.inputs["Tangent"])
sb.inputs["Anisotropic"].default_value = 0.8

def box(cx, cy, z, w, h, t, m, bevel=0.04):
    a, b = w/2, h/2
    return mesh("box", *solid([(cx-a, cy-b), (cx+a, cy-b), (cx+a, cy+b), (cx-a, cy+b)], z, t), m, bevel)

def solid(pts, z, h):
    n = len(pts)
    v = [(x, y, z) for x, y in pts] + [(x, y, z+h) for x, y in pts]
    f = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    f += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    return v, f

# DISC, 1.2 mm thick
T = 0.12
P = T + 0.002  # print height
ring(1.75, 5.85, 0, T, silver)
ring(5.85, 6.0, 0, T, clear)
ring(0.75, 1.75, 0, T, clear)
ring(2.25, 2.29, P, 0.001, ink)

def flat(pts):
    mesh("print", *solid(pts, P, 0.002), ink, 0)

def line(a, b, w=0.06):
    dx, dy = b[0]-a[0], b[1]-a[1]
    l = math.hypot(dx, dy)
    ox, oy = -dy/l*w/2, dx/l*w/2
    flat([(a[0]-ox, a[1]-oy), (b[0]-ox, b[1]-oy), (b[0]+ox, b[1]+oy), (a[0]+ox, a[1]+oy)])

def printed(body, size, x, y):
    c = bpy.data.curves.new(body, "FONT")
    c.body, c.size = body, size
    c.align_x, c.align_y = "CENTER", "CENTER"
    c.offset = size*0.018
    c.materials.append(ink)
    o = bpy.data.objects.new(body, c)
    o.location = (x, y, P + 0.003)
    sc.collection.objects.link(o)

def frame(x, y, w, h):
    a, b = w/2, h/2
    c = [(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)]
    for i in range(4):
        line(c[i], c[(i+1)%4], 0.08)

sx, sy = 2.7, 2.5
flat([(sx+0.25*math.cos(i*math.pi/24), sy+0.25*math.sin(i*math.pi/24)) for i in range(48)])
for i in range(8):
    a = i*math.pi/4
    line((sx, sy), (sx+1.4*math.cos(a), sy+1.4*math.sin(a)))
for i in range(6):
    x = -1.8 + i*0.55
    end = (x, -math.sqrt(5.75**2 - x*x))
    for k in range(200):
        t = 1 - k/200
        q = (sx+(end[0]-sx)*t, sy+(end[1]-sy)*t)
        if math.hypot(*q) < 2.45:
            break
    # stop above the address box
    u = min(1, (q[1] + 3.8)/(q[1] - end[1])) if q[1] > -3.8 else 0
    if u > 0:
        line(q, (q[0]+(end[0]-q[0])*u, q[1]+(end[1]-q[1])*u))

printed("CGIT", 1.6, -1.9, 3.3)
printed("1/1", 0.8, -4.0, 0)
frame(-4.0, 0, 2.0, 1.1)
printed("git.kmarciniak.pl", 0.6, 0, -4.35)
frame(0, -4.35, 6.4, 0.95)

# JEWEL CASE: tray under the disc
box(-0.2, 0, -0.45, 13.8, 12.5, 0.2, tray)
box(-6.55, 0, -0.25, 0.9, 12.5, 0.35, tray)
for i in range(40):  # spine ribs
    box(-6.55, -5.85 + i*0.3, 0.1, 0.7, 0.1, 0.06, tray, 0.02)
for y in (-6.17, 6.17):
    box(0.3, y, -0.25, 12.8, 0.16, 0.3, tray)
box(6.62, 0, -0.25, 0.16, 12.5, 0.3, tray)
ring(6.08, 6.18, -0.25, 0.14, tray)  # disc well
ring(0, 0.45, -0.25, 0.25, tray)
for i in range(8):  # hub teeth
    a0 = i*math.pi/4 + 0.08
    pts = [(rad*math.cos(a0+d), rad*math.sin(a0+d)) for rad, d in ((0.45, 0), (0.73, 0), (0.73, 0.6), (0.45, 0.6))]
    mesh("tooth", *solid(pts, -0.25, 0.45), tray, 0.05)

# open clear lid on the left
lx = -14.3
box(lx, 0, -0.45, 14.0, 12.5, 0.1, clear)
for y in (-6.18, 6.18):
    box(lx, y, -0.35, 14.0, 0.14, 0.45, clear)
box(lx-6.93, 0, -0.35, 0.14, 12.22, 0.45, clear)
for y in (-4.2, 4.2):  # booklet tabs
    for x in (lx-4, lx+4):
        box(x, y*1.4, -0.35, 1.2, 0.22, 0.2, clear)
for y in (-5.6, 5.6):  # hinges
    box(-7.2, y, -0.45, 0.5, 1.0, 0.4, clear, 0.12)

box(-7, 0, -0.75, 90, 80, 0.28, mat("floor", (0.02, 0.02, 0.02), 0, 0.55), 0)

cam = bpy.data.cameras.new("cam")
cam.lens = 80
co = bpy.data.objects.new("cam", cam)
co.location = (-7, -36, 62)
co.rotation_euler = (math.atan2(36, 62), 0, 0)
sc.collection.objects.link(co)
sc.camera = co

def area(loc, rot, energy, size):
    l = bpy.data.lights.new("area", "AREA")
    l.energy, l.size = energy, size
    o = bpy.data.objects.new("area", l)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(o)

area((-18, 6, 14), (-22, -35, 0), 3000, 8)
area((11, 9, 9), (-45, 48, 0), 1200, 3)

w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.2, 0.2, 1)
sc.world = w
sc.render.engine = "CYCLES"
sc.cycles.samples = 256
sc.render.resolution_x, sc.render.resolution_y = 1920, 1200
sc.view_settings.view_transform = "Standard"
