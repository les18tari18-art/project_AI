# -*- coding: utf-8 -*-
"""SEJARAH RUMOH ACEH — Blender 2D animation project generator

Run this file from Blender's Scripting workspace (Blender 3.6+).
It creates a 10-minute, 2D cut-out/vector-style animation using flat meshes,
curves and text. The generated scene is editable and set up for MP4 rendering.

This is an original educational visualisation, not a claim to reproduce one
specific historical house. Architectural details are based on the sources
listed in the accompanying README.
"""
import bpy
import math
import os
from mathutils import Vector

# -----------------------------------------------------------------------------
# PROJECT SETTINGS
# -----------------------------------------------------------------------------
FPS = 24
DURATION_SECONDS = 600
TOTAL_FRAMES = FPS * DURATION_SECONDS
SEGMENT_SECONDS = 60
SEGMENT_FRAMES = FPS * SEGMENT_SECONDS
WIDTH, HEIGHT = 1920, 1080

# Output folders are created beside this script when possible.
try:
    PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    PROJECT_DIR = os.path.expanduser("~/Rumoh_Aceh_Blender_Project")
os.makedirs(PROJECT_DIR, exist_ok=True)
RENDER_DIR = os.path.join(PROJECT_DIR, "render")
os.makedirs(RENDER_DIR, exist_ok=True)

# -----------------------------------------------------------------------------
# RESET AND SCENE SETUP
# -----------------------------------------------------------------------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    # Remove unused data so rerunning the script stays tidy.
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES
scene.render.fps = FPS
scene.render.fps_base = 1.0
scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except Exception:
    scene.render.engine = 'BLENDER_EEVEE'
scene.world.color = (0.08, 0.12, 0.18)
scene.view_settings.view_transform = 'Standard'
try:
    scene.view_settings.look = 'Medium High Contrast'
except Exception:
    pass
scene.render.image_settings.color_mode = 'RGB'

# Camera: straight-on orthographic view for a 2D illustration look.
bpy.ops.object.camera_add(location=(0, 0, 30))
cam = bpy.context.object
cam.name = "CAMERA_2D_MASTER"
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 18.4
scene.camera = cam

# A soft area light is retained for optional dimensional shading; emission
# materials keep the artwork looking like clean 2D illustration.
bpy.ops.object.light_add(type='AREA', location=(0, 0, 18))
light = bpy.context.object
light.name = "SOFT_FRONT_LIGHT"
light.data.energy = 450
light.data.shape = 'DISK'
light.data.size = 15

# -----------------------------------------------------------------------------
# MATERIALS AND SHAPE HELPERS
# -----------------------------------------------------------------------------
_material_cache = {}

def material(name, color):
    key = (name, tuple(color))
    if key in _material_cache:
        return _material_cache[key]
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*color, 1.0)
    emission.inputs['Strength'].default_value = 1.0
    mat.node_tree.links.new(emission.outputs['Emission'], out.inputs['Surface'])
    _material_cache[key] = mat
    return mat

INK = material('Ink - deep indigo', (0.075, 0.105, 0.16))
CREAM = material('Warm cream', (0.98, 0.91, 0.75))
WHITE = material('Soft white', (1.0, 0.98, 0.91))
WOOD = material('Timber - honey', (0.55, 0.29, 0.13))
WOOD_LIGHT = material('Timber - light', (0.76, 0.48, 0.24))
WOOD_DARK = material('Timber - dark', (0.25, 0.13, 0.09))
ROOF = material('Rumbia roof', (0.32, 0.22, 0.14))
RED = material('Aceh red', (0.70, 0.12, 0.12))
GOLD = material('Aceh gold', (0.96, 0.67, 0.18))
GREEN = material('Leaf green', (0.19, 0.40, 0.25))
GREEN_LIGHT = material('Leaf light', (0.37, 0.58, 0.31))
SKY = material('Day sky', (0.45, 0.72, 0.86))
SKY_DUSK = material('Dusk sky', (0.22, 0.32, 0.48))
SEA = material('Water blue', (0.17, 0.48, 0.65))
BROWN = material('Earth', (0.39, 0.28, 0.20))
GREY = material('Stone grey', (0.42, 0.46, 0.47))


def add_visibility(obj, chapter):
    """Show an object only during a 60-second chapter."""
    start = 1 + chapter * SEGMENT_FRAMES
    end = (chapter + 1) * SEGMENT_FRAMES
    obj.hide_render = True
    obj.keyframe_insert(data_path='hide_render', frame=1)
    if start > 1:
        obj.hide_render = True
        obj.keyframe_insert(data_path='hide_render', frame=start - 1)
    obj.hide_render = False
    obj.keyframe_insert(data_path='hide_render', frame=start)
    obj.hide_render = False
    obj.keyframe_insert(data_path='hide_render', frame=end)
    obj.hide_render = True
    obj.keyframe_insert(data_path='hide_render', frame=end + 1)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'
    return obj


def polygon(name, points, z, mat, chapter):
    mesh = bpy.data.meshes.new(name + '_mesh')
    verts = [(x, y, z) for x, y in points]
    mesh.from_pydata(verts, [], [list(range(len(verts)))])
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return add_visibility(obj, chapter)


def rect(name, x, y, w, h, z, mat, chapter):
    return polygon(name, [(x-w/2, y-h/2), (x+w/2, y-h/2), (x+w/2, y+h/2), (x-w/2, y+h/2)], z, mat, chapter)


def circle(name, x, y, rx, ry, z, mat, chapter, segments=32):
    pts = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        pts.append((x + math.cos(a)*rx, y + math.sin(a)*ry))
    return polygon(name, pts, z, mat, chapter)


def line(name, points, z, mat, chapter, thickness=0.035):
    curve = bpy.data.curves.new(name + '_curve', type='CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 1
    curve.bevel_depth = thickness
    curve.bevel_resolution = 2
    spline = curve.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p, (x, y) in zip(spline.points, points):
        p.co = (x, y, z, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return add_visibility(obj, chapter)


def label(name, body, x, y, size, mat, chapter, align='LEFT'):
    curve = bpy.data.curves.new(name + '_font', type='FONT')
    curve.body = body
    curve.size = size
    curve.align_x = align
    curve.align_y = 'CENTER'
    curve.space_line = 1.15
    curve.extrude = 0
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y, 7)
    obj.data.materials.append(mat)
    return add_visibility(obj, chapter)


def animate_x(obj, start, end, x0, x1):
    obj.location.x = x0
    obj.keyframe_insert(data_path='location', index=0, frame=start)
    obj.location.x = x1
    obj.keyframe_insert(data_path='location', index=0, frame=end)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'

# -----------------------------------------------------------------------------
# REUSABLE ART ELEMENTS
# -----------------------------------------------------------------------------
def add_sky(ch, dusk=False, rain=False):
    sky_mat = SKY_DUSK if dusk else SKY
    rect(f'C{ch}_sky', 0, 0, 18.6, 10.6, -10, sky_mat, ch)
    if not dusk:
        circle(f'C{ch}_sun', 6.7, 3.55, 0.62, 0.62, -8, GOLD, ch)
    else:
        circle(f'C{ch}_sunset', 6.7, 3.1, 0.74, 0.74, -8, RED, ch)
    # Clouds built from overlapping simple circles.
    for i, (cx, cy) in enumerate([(-6.2, 3.1), (-1.1, 3.7), (4.0, 2.8)]):
        cloudmat = material(f'Cloud white {ch} {i}', (0.89, 0.94, 0.91))
        c1 = circle(f'C{ch}_cloud{i}a', cx, cy, 0.75, 0.28, -7, cloudmat, ch)
        circle(f'C{ch}_cloud{i}b', cx+0.42, cy+0.12, 0.50, 0.32, -7, cloudmat, ch)
        circle(f'C{ch}_cloud{i}c', cx-0.38, cy+0.08, 0.40, 0.26, -7, cloudmat, ch)
        if i == 0:
            animate_x(c1, 1 + ch*SEGMENT_FRAMES, (ch+1)*SEGMENT_FRAMES, cx-0.3, cx+0.35)
    # distant layered hills and foreground
    polygon(f'C{ch}_hill_back', [(-9.3,-2.8),(-9.3,-1.6),(-6.2,-1.0),(-3.2,-1.8),(0,-1.2),(3.2,-1.9),(6.0,-1.1),(9.3,-1.8),(9.3,-5.3),(-9.3,-5.3)], -6, GREEN_LIGHT, ch)
    rect(f'C{ch}_ground', 0, -4.25, 18.6, 1.65, -5, GREEN if not rain else BROWN, ch)
    # Decorative trees along both edges.
    for side in (-1, 1):
        tx = side * 7.7
        rect(f'C{ch}_tree_trunk_{side}', tx, -1.9, 0.27, 2.0, -3.8, WOOD_DARK, ch)
        circle(f'C{ch}_tree_leaf_{side}a', tx, -0.8, 0.95, 0.8, -3.7, GREEN, ch)
        circle(f'C{ch}_tree_leaf_{side}b', tx-0.5, -1.1, 0.65, 0.55, -3.6, GREEN_LIGHT, ch)
        circle(f'C{ch}_tree_leaf_{side}c', tx+0.48, -1.08, 0.62, 0.57, -3.6, GREEN, ch)
    if rain:
        for i in range(17):
            x = -8.7 + i*1.05
            line(f'C{ch}_rain_{i}', [(x,2.8),(x-0.35,1.9)], -2, SEA, ch, 0.018)


def add_house(ch, x=0.0, scale=1.0, detailed=True):
    """Front elevation of a stylised Rumoh Aceh stilt house."""
    def X(v): return x + v*scale
    def Y(v): return v*scale
    # Main stilts and undercroft
    for i, px in enumerate([-3.45,-2.3,-1.15,0,1.15,2.3,3.45]):
        rect(f'C{ch}_pillar{i}', X(px), Y(-1.83), 0.19*scale, 3.0*scale, 0.5, WOOD_DARK, ch)
        if detailed:
            line(f'C{ch}_pillargrain{i}', [(X(px-0.04),Y(-2.8)),(X(px-0.04),Y(-0.65))], 0.65, WOOD_LIGHT, ch, 0.012*scale)
    rect(f'C{ch}_floorbeam', X(0), Y(-0.25), 8.1*scale, 0.30*scale, 1.0, WOOD_DARK, ch)
    rect(f'C{ch}_floor', X(0), Y(-0.05), 8.15*scale, 0.22*scale, 1.1, WOOD_LIGHT, ch)
    # Body
    rect(f'C{ch}_body', X(0), Y(0.88), 7.7*scale, 1.95*scale, 1.2, WOOD, ch)
    rect(f'C{ch}_frontpanel', X(0), Y(1.0), 7.35*scale, 1.55*scale, 1.3, WOOD_LIGHT, ch)
    # Roof silhouette: broad, high gable.
    polygon(f'C{ch}_roof', [(X(-4.5),Y(1.8)),(X(0),Y(4.0)),(X(4.5),Y(1.8))], 1.6, ROOF, ch)
    line(f'C{ch}_roofedge', [(X(-4.6),Y(1.78)),(X(0),Y(4.05)),(X(4.6),Y(1.78))], 1.8, WOOD_DARK, ch, 0.07*scale)
    # Decorative gable panel and fascia
    polygon(f'C{ch}_gablepanel', [(X(-1.45),Y(2.35)),(X(0),Y(3.15)),(X(1.45),Y(2.35))], 2.0, WOOD_DARK, ch)
    line(f'C{ch}_gablegold', [(X(-1.18),Y(2.42)),(X(0),Y(3.02)),(X(1.18),Y(2.42))], 2.1, GOLD, ch, 0.055*scale)
    rect(f'C{ch}_fascia', X(0), Y(1.85), 8.0*scale, 0.16*scale, 2.2, RED, ch)
    # Door and windows
    rect(f'C{ch}_door', X(0), Y(0.92), 0.98*scale, 1.62*scale, 2.5, WOOD_DARK, ch)
    rect(f'C{ch}_doorinset', X(0), Y(0.93), 0.70*scale, 1.35*scale, 2.6, WOOD, ch)
    for side in (-1,1):
        rect(f'C{ch}_window_{side}', X(side*2.25), Y(1.05), 1.18*scale, 0.88*scale, 2.5, WOOD_DARK, ch)
        rect(f'C{ch}_windowlight_{side}', X(side*2.25), Y(1.05), 0.94*scale, 0.63*scale, 2.6, CREAM, ch)
        for k in range(4):
            rect(f'C{ch}_windowbar_{side}_{k}', X(side*2.25 + (k-1.5)*0.22), Y(1.05), 0.055*scale, 0.65*scale, 2.7, RED, ch)
    # Repeated geometric ornament along the upper wall.
    for i in range(13):
        px = X(-3.35 + i*0.56)
        circle(f'C{ch}_ornament_{i}', px, Y(1.82), 0.085*scale, 0.085*scale, 2.9, GOLD if i%2==0 else RED, ch, 12)
    # Stairs on the right
    for i in range(7):
        yy = Y(-1.35 + i*0.22)
        xx = X(3.65 + i*0.20)
        line(f'C{ch}_stair_{i}', [(xx,yy),(xx+0.68*scale,yy)], 2.0, RED if i%2==0 else WOOD_LIGHT, ch, 0.06*scale)
    line(f'C{ch}_stairrail', [(X(3.70),Y(-1.20)),(X(5.05),Y(0.12))], 2.1, WOOD_DARK, ch, 0.055*scale)
    # Textured rumbia roof strokes
    if detailed:
        for i in range(9):
            t = (i+1)/10
            xx = X(-4.0 + t*8.0)
            yy = Y(1.95 + (1-abs(0.5-t)*2)*1.75)
            line(f'C{ch}_roofline{i}', [(xx-0.22*scale,yy-0.10*scale),(xx+0.22*scale,yy+0.05*scale)], 1.9, WOOD_LIGHT, ch, 0.018*scale)
    return None


def add_person(ch, x, y, outfit=RED, scale=1.0, label_text=None):
    """Simple cut-out 2D person. Animated as one parent object."""
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(x,y,3.6))
    root = bpy.context.object
    root.name = f'C{ch}_person_root'
    add_visibility(root, ch)
    parts=[]
    def child_rect(n, xx, yy, w, h, z, mat):
        ob=rect(n,xx,yy,w,h,z,mat,ch); parts.append(ob); return ob
    def child_circle(n, xx, yy, rx, ry, z, mat):
        ob=circle(n,xx,yy,rx,ry,z,mat,ch,24); parts.append(ob); return ob
    # Everything is authored in local coordinates, then parented.
    skin=material(f'SkinC{ch}', (0.73,0.46,0.31))
    pants=material(f'ClothC{ch}', (0.12,0.20,0.30))
    child_circle(f'C{ch}_head',0,1.45,0.29*scale,0.34*scale,4.2,skin)
    child_circle(f'C{ch}_hair',-0.02,1.64,0.31*scale,0.18*scale,4.3,INK)
    child_rect(f'C{ch}_body',0,0.75,0.68*scale,0.95*scale,4.0,outfit)
    child_rect(f'C{ch}_waist',0,0.22,0.68*scale,0.17*scale,4.1,GOLD)
    child_rect(f'C{ch}_legL',-0.17,-0.26,0.18*scale,0.76*scale,3.9,pants)
    child_rect(f'C{ch}_legR',0.17,-0.26,0.18*scale,0.76*scale,3.9,pants)
    child_rect(f'C{ch}_armL',-0.43,0.80,0.16*scale,0.72*scale,4.05,outfit)
    child_rect(f'C{ch}_armR',0.43,0.80,0.16*scale,0.72*scale,4.05,outfit)
    # Small face details
    child_circle(f'C{ch}_eyeL',-0.09,1.48,0.025*scale,0.035*scale,4.5,INK)
    child_circle(f'C{ch}_eyeR',0.09,1.48,0.025*scale,0.035*scale,4.5,INK)
    for ob in parts:
        ob.parent=root
    if label_text:
        # name label is separate, but kept in the same visual chapter
        label(f'C{ch}_person_label',label_text,x,y+2.05,0.23,INK,ch,align='CENTER')
    return root


def add_header_footer(ch, heading, footer):
    rect(f'C{ch}_headerbar', 0, 4.55, 18.5, 0.82, 5.5, INK, ch)
    label(f'C{ch}_heading', heading, -8.45, 4.55, 0.48, WHITE, ch)
    rect(f'C{ch}_footerbar', 0, -4.65, 18.5, 0.72, 5.5, INK, ch)
    label(f'C{ch}_footer', footer, -8.35, -4.65, 0.28, CREAM, ch)


def add_arrow(ch, x1, y1, x2, y2, mat=GOLD):
    line(f'C{ch}_arrowline', [(x1,y1),(x2,y2)], 4.5, mat, ch, 0.045)
    ang=math.atan2(y2-y1,x2-x1)
    a1=ang+2.55; a2=ang-2.55
    line(f'C{ch}_arrowhead1',[(x2,y2),(x2+0.22*math.cos(a1),y2+0.22*math.sin(a1))],4.5,mat,ch,0.045)
    line(f'C{ch}_arrowhead2',[(x2,y2),(x2+0.22*math.cos(a2),y2+0.22*math.sin(a2))],4.5,mat,ch,0.045)

# -----------------------------------------------------------------------------
# TEN CHAPTERS — one minute each, continuous 10-minute timeline
# -----------------------------------------------------------------------------
chapters = [
    ("JEJAK WARISAN ACEH", "Rumoh Aceh: rumah, identitas, dan kebijaksanaan leluhur."),
    ("AKAR SEJARAH", "Bentuk rumah tumbuh dari pengalaman masyarakat dan lingkungan Aceh."),
    ("MATERIAL DARI ALAM", "Kayu, bambu, rotan, dan daun rumbia menjadi bahan utama."),
    ("RUMAH PANGGUNG", "Tiang tinggi, ruang kolong, atap lebar, dan tangga kayu."),
    ("DIBANGUN DENGAN KETELITIAN", "Sambungan pasak dan ikatan menggantikan paku besi."),
    ("TIGA RUANG UTAMA", "Seuramoe Keue, Seuramoe Teungoh, dan Seuramoe Likot."),
    ("KEHIDUPAN DI DALAM RUMAH", "Rumah menjadi ruang menerima tamu, berkumpul, dan berkeluarga."),
    ("BERSAHABAT DENGAN ALAM", "Bentuk panggung dan ventilasi membantu menghadapi iklim tropis."),
    ("WARISAN DI MASA KINI", "Rumoh Aceh dijaga melalui museum, dokumentasi, dan pendidikan."),
    ("MENJAGA CERITA, MENJAGA BUDAYA", "Warisan akan hidup bila dipelajari dan diteruskan bersama."),
]

for ch, (heading, footer) in enumerate(chapters):
    add_sky(ch, dusk=(ch==9), rain=(ch==7))
    add_header_footer(ch, heading, footer)

    if ch == 0:
        # Opening panorama: one large house and two villagers.
        add_house(ch, x=0.0, scale=0.78, detailed=True)
        p1=add_person(ch,-5.2,-2.6,outfit=RED,scale=0.95)
        p2=add_person(ch,5.5,-2.6,outfit=GREEN,scale=0.95)
        s=label('C0_title_main','SEJARAH RUMOH ACEH',0,0.05,0.88,WHITE,ch,align='CENTER')
        label('C0_title_sub','Sebuah kisah tentang arsitektur dan kehidupan',0,-0.75,0.30,CREAM,ch,align='CENTER')
        # Title sits in front of the house with a dark translucent-like panel.
        rect('C0_title_back',0,-0.02,8.8,1.55,6.5,INK,ch)
        # Re-create text at a higher z so it remains legible.
        label('C0_title_top','SEJARAH RUMOH ACEH',0,0.18,0.82,WHITE,ch,align='CENTER')
        label('C0_title_tag','ANIMASI DOKUMENTER • 10 MENIT',0,-0.47,0.26,GOLD,ch,align='CENTER')
        animate_x(p1,1,SEGMENT_FRAMES,-5.2,-4.7)
        animate_x(p2,1,SEGMENT_FRAMES,5.5,4.95)

    elif ch == 1:
        add_house(ch, x=2.0, scale=0.65, detailed=False)
        # Timeline from customary life to the present.
        line('C1_timeline',[(-7.2,-1.6),(6.7,-1.6)],4.7,GOLD,ch,0.055)
        years=[(-6.4,'MASA LAMPAU'),(-1.9,'GENERASI KE GENERASI'),(3.6,'MASA KINI')]
        for idx,(xx,txt) in enumerate(years):
            circle(f'C1_timeline_dot{idx}',xx,-1.6,0.16,0.16,4.9,RED,ch)
            label(f'C1_timeline_text{idx}',txt,xx,-2.15,0.25,WHITE,ch,align='CENTER')
        label('C1_history_note','Bukan satu tanggal kelahiran, melainkan tradisi bangunan\nyang berkembang bersama masyarakat Aceh.',-7.5,1.1,0.34,INK,ch)
        add_person(ch,-6.0,-2.6,outfit=GOLD,scale=0.8)

    elif ch == 2:
        # Materials display on the left, house under construction on the right.
        add_house(ch,x=2.7,scale=0.54,detailed=False)
        # timber beams
        for i in range(4):
            rect(f'C2_timber{i}',-5.9,-2.5+i*0.42,3.1,0.18,3.0,WOOD_LIGHT if i%2==0 else WOOD,ch)
        # bamboo bundle
        for i in range(5):
            line(f'C2_bamboo{i}',[(-7.5+i*0.20,-0.2),(-6.8+i*0.20,1.1)],3.2,GREEN,ch,0.055)
        # rumbia leaves bundle
        for i in range(7):
            line(f'C2_rumbia{i}',[(-6.8+i*0.22,1.25),(-6.2+i*0.22,1.75)],3.3,GOLD,ch,0.035)
        label('C2_wood_label','KAYU',-6.0,-3.35,0.25,WHITE,ch,align='CENTER')
        label('C2_bamboo_label','BAMBU',-6.0,0.0,0.25,WHITE,ch,align='CENTER')
        label('C2_rumbia_label','DAUN RUMBIA',-5.9,2.1,0.25,WHITE,ch,align='CENTER')
        add_person(ch,0.1,-2.5,outfit=RED,scale=0.8)
        add_person(ch,1.1,-2.5,outfit=GREEN,scale=0.8)

    elif ch == 3:
        add_house(ch,x=0.0,scale=0.88,detailed=True)
        label('C3_height_note','KOLONG TERBUKA',-7.3,-2.25,0.30,WHITE,ch)
        add_arrow(ch,-6.4,-1.8,-6.4,-0.6)
        label('C3_roof_note','ATAP LEBAR',5.0,3.0,0.28,WHITE,ch)
        add_arrow(ch,5.8,2.65,4.0,2.3)
        label('C3_steps_note','TANGGA KAYU',5.1,-2.1,0.28,WHITE,ch)
        add_arrow(ch,5.0,-1.65,4.6,-0.95)

    elif ch == 4:
        # Big technical diagram of a wooden peg joint, plus house silhouette.
        add_house(ch,x=-2.9,scale=0.52,detailed=False)
        rect('C4_joint_back',4.9,0.1,5.4,4.5,3.0,CREAM,ch)
        rect('C4_beam_h',4.9,0.1,4.2,0.58,3.3,WOOD,ch)
        rect('C4_beam_v',4.9,0.1,0.58,3.2,3.4,WOOD_LIGHT,ch)
        rect('C4_peg',4.9,0.1,0.24,1.1,3.6,GOLD,ch)
        circle('C4_peg_head',4.9,0.66,0.24,0.24,3.7,RED,ch)
        label('C4_joint_title','CONTOH SAMBUNGAN PASAK',2.55,2.2,0.28,INK,ch)
        label('C4_joint_note','Balok kayu dikunci dengan pasak\ndan ikatan, bukan paku besi.',2.55,-1.55,0.32,INK,ch)
        add_arrow(ch,4.9,1.2,4.9,0.82,RED)

    elif ch == 5:
        # A clear three-zone cutaway / floor plan.
        rect('C5_plan_outer',0,0.35,13.6,3.5,3.0,WOOD_DARK,ch)
        rect('C5_plan_front',-4.5,0.35,4.45,3.15,3.2,WOOD_LIGHT,ch)
        rect('C5_plan_middle',0,0.35,4.45,3.15,3.2,GOLD,ch)
        rect('C5_plan_back',4.5,0.35,4.45,3.15,3.2,RED,ch)
        for i in range(15):
            line(f'C5_floorboard{i}',[(-6.7+i*0.9,-1.25),(-6.7+i*0.9,1.95)],3.4,WOOD_DARK,ch,0.018)
        label('C5_zone1','SEURAMOE\nKEUE',-4.5,0.4,0.42,INK,ch,align='CENTER')
        label('C5_zone2','SEURAMOE\nTEUNGOH',0,0.4,0.42,INK,ch,align='CENTER')
        label('C5_zone3','SEURAMOE\nLIKOT',4.5,0.4,0.42,WHITE,ch,align='CENTER')
        label('C5_plan_caption','DEPAN  →  TENGAH  →  BELAKANG',0,-1.75,0.31,WHITE,ch,align='CENTER')
        add_arrow(ch,-4.5,-2.25,4.5,-2.25,GOLD)
        label('C5_privacy','Susunan dan fungsi ruang dapat berbeda menurut rumah dan keluarga.',0,2.65,0.26,INK,ch,align='CENTER')

    elif ch == 6:
        add_house(ch,x=0.0,scale=0.65,detailed=True)
        # Family/community group in front of the house.
        p1=add_person(ch,-4.7,-2.7,outfit=RED,scale=0.88)
        p2=add_person(ch,-3.5,-2.7,outfit=GREEN,scale=0.88)
        p3=add_person(ch,4.4,-2.7,outfit=GOLD,scale=0.88)
        # small mat for a gathering
        rect('C6_mat',0,-2.55,2.3,0.16,4.6,RED,ch)
        label('C6_gathering','MENERIMA TAMU • MUSYAWARAH • KEHIDUPAN KELUARGA',0,-3.4,0.26,WHITE,ch,align='CENTER')
        animate_x(p1,1+ch*SEGMENT_FRAMES,(ch+1)*SEGMENT_FRAMES,-4.7,-4.2)
        animate_x(p2,1+ch*SEGMENT_FRAMES,(ch+1)*SEGMENT_FRAMES,-3.5,-3.3)
        animate_x(p3,1+ch*SEGMENT_FRAMES,(ch+1)*SEGMENT_FRAMES,4.4,4.1)

    elif ch == 7:
        add_house(ch,x=-0.2,scale=0.68,detailed=True)
        # Water line beneath elevated house and airflow arrows.
        rect('C7_water',0,-3.65,18.5,0.42,1.2,SEA,ch)
        for i in range(5):
            add_arrow(ch,-5.8+i*0.62,-0.8,-4.9+i*0.62,-0.8,GOLD)
        label('C7_air','ALIRAN UDARA',-7.5,-0.15,0.25,WHITE,ch)
        label('C7_waterlabel','RUANG PANGGUNG MEMBANTU MENGHADAPI KONDISI LINGKUNGAN',0,-3.95,0.24,WHITE,ch,align='CENTER')
        label('C7_note','Desain ini membantu sirkulasi udara dan mengurangi\nrisiko kelembapan serta genangan pada lantai hunian.',-7.5,1.35,0.31,INK,ch)

    elif ch == 8:
        # Split visual: preserved heritage house beside a contemporary building.
        add_house(ch,x=-3.7,scale=0.63,detailed=True)
        rect('C8_modern_building',5.6,-0.1,4.4,5.4,1.8,GREY,ch)
        for row in range(3):
            for col in range(3):
                rect(f'C8_modern_window_{row}_{col}',4.2+col*1.35,1.15-row*1.35,0.75,0.72,2.1,SKY,ch)
        label('C8_museum','MUSEUM & DOKUMENTASI',-7.8,2.7,0.28,WHITE,ch)
        label('C8_future','GENERASI MUDA',4.0,-2.65,0.28,WHITE,ch)
        add_person(ch,5.6,-2.65,outfit=GOLD,scale=0.9)
        label('C8_note','Belajar, merawat, mendokumentasikan,\ndan mengenalkan kembali kepada generasi muda.',-7.8,-3.25,0.28,WHITE,ch)

    elif ch == 9:
        add_house(ch,x=0.0,scale=0.86,detailed=True)
        # Lantern-like light and final message.
        circle('C9_glow',0,0.5,1.15,1.15,5.0,GOLD,ch)
        # Re-add a dark readable panel above the house.
        rect('C9_message_panel',0,-0.1,9.7,1.65,6.0,INK,ch)
        label('C9_message','RUMOH ACEH ADALAH CERITA KITA',0,0.2,0.52,WHITE,ch,align='CENTER')
        label('C9_message2','Jaga warisannya, kenali maknanya, teruskan kepada generasi berikutnya.',0,-0.42,0.25,GOLD,ch,align='CENTER')
        label('C9_end_credit','TERIMA KASIH • ACEH',0,-3.65,0.34,WHITE,ch,align='CENTER')

# -----------------------------------------------------------------------------
# CAMERA MOVEMENT AND TIMELINE MARKERS
# -----------------------------------------------------------------------------
for ch in range(10):
    start = 1 + ch*SEGMENT_FRAMES
    end = (ch+1)*SEGMENT_FRAMES
    cam.location = (0, 0, 30)
    cam.data.ortho_scale = 18.4
    cam.keyframe_insert(data_path='location', frame=start)
    cam.data.keyframe_insert(data_path='ortho_scale', frame=start)
    cam.location.x = 0.22 if ch % 2 == 0 else -0.22
    cam.data.ortho_scale = 17.9
    cam.keyframe_insert(data_path='location', frame=end)
    cam.data.keyframe_insert(data_path='ortho_scale', frame=end)

for fc in cam.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'BEZIER'

# Add timeline markers to make editing easy.
for ch, (heading, _) in enumerate(chapters):
    scene.timeline_markers.new(f'{ch+1:02d} - {heading}', frame=1+ch*SEGMENT_FRAMES)

# Render configuration: MP4/H.264; user can still switch to PNG sequence.
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(RENDER_DIR, 'frame_')
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'HIGH'
scene.render.ffmpeg.ffmpeg_preset = 'GOOD'
scene.render.filepath = os.path.join(RENDER_DIR, 'Sejarah_Rumoh_Aceh.mp4')
scene.render.image_settings.color_mode = 'RGB'
scene.frame_set(1)

# Select camera for a convenient opening state and save a .blend next to script.
bpy.ops.object.select_all(action='DESELECT')
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
blend_path = os.path.join(PROJECT_DIR, 'Sejarah_Rumoh_Aceh.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

print('SELESAI: Project Blender dibuat di:', blend_path)
print('Timeline: 10 menit | 24 fps | 1920x1080 | 14400 frames')
print('Render MP4 ke:', scene.render.filepath)
print('Catatan: rekam/import narasi dan musik secara terpisah melalui Video Sequencer atau editor audio.')
