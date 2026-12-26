import bpy, math, os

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

clear = mat("clear", (0.95, 0.95, 0.95), 0, 0.06)
b = clear.node_tree.nodes["Principled BSDF"]
b.inputs["IOR"].default_value = 1.52
b.inputs["Transmission Weight" if "Transmission Weight" in b.inputs else "Transmission"].default_value = 1.0
ink = mat("ink", (0.004, 0.004, 0.004), 0, 0.5)

# brushed look on the silver
tan = silver.node_tree.nodes.new("ShaderNodeTangent")
tan.direction_type, tan.axis = "RADIAL", "Z"
sb = silver.node_tree.nodes["Principled BSDF"]
silver.node_tree.links.new(tan.outputs[0], sb.inputs["Tangent"])
sb.inputs["Anisotropic"].default_value = 0.8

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

# SPIN: only the disc objects exist at this point
disc = list(sc.collection.objects)
spin = bpy.data.objects.new("spin", None)
sc.collection.objects.link(spin)
for o in disc:
    o.parent = spin

sc.frame_start, sc.frame_end = 1, 60  # 3 s at 20 fps
sc.render.fps = 20
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
for frame_no, angle in ((1, 0), (61, 2*math.pi)):
    spin.rotation_euler.y = angle  # full flip, shows both sides
    spin.keyframe_insert("rotation_euler", index=1, frame=frame_no)
sc.frame_set(1)

cam = bpy.data.cameras.new("cam")
cam.lens = 80
co = bpy.data.objects.new("cam", cam)
co.location = (0, 0, 40)
co.rotation_euler = (0, 0, 0)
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
sc.cycles.samples = 64
sc.render.resolution_x, sc.render.resolution_y = 600, 600
sc.view_settings.view_transform = "Standard"

# GIF: Ctrl+F12 writes PNG frames to the disc_gif folder in your home directory
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(os.path.expanduser("~"), "disc_gif", "frame_")
