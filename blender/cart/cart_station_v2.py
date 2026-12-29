"""Build the compact one-cart lobby stand using the original empty hand cart."""
import bpy, bmesh, math, sys
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root / "concept-art/cart"
preview = "--final" not in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Cart selection shelter"
sc.unit_settings.system = 'METRIC'


def linear(n):
    c = n / 255
    return c/12.92 if c < .04045 else ((c+.055)/1.055)**2.4
def rgb(h):
    return tuple(linear(int(h[i:i+2],16)) for i in (0,2,4))
palette = dict(wood='AC5D32', light='C67B45', frame='784126', post='914B28',
    wheel='AC5F33', edge='D18A50', bed1='BD7040', bed2='AE6236', bed3='CA7F47',
    iron='374153',dark='252D3C',steel='576377',ash='643720',honey='E0A261',
    cloth='AD4640', fold='933431', knot='C15548', bone='F7DBAD',base='DBB17E',
    lamp='FFB441',fire='FFDA72',amber='E6852D', copper='B9713C')
palette.update(rubber='232532',tread='303341',brown='5E3829',saddle='925033',
               paint='A43832',under='712928',rim='828993',trim='BA6140')
palette.update(pine='213F32', fir='30523F', seam='172F2B', wall='304331',panel='254731',stone='706668', cap='96847A',slab='D3B79E', rope='AE753B', band='93A077')
materials={}
for key,h in palette.items():
    m=bpy.data.materials.new(key)
    m.diffuse_color=(*rgb(h),1)
    materials[key]=m
parts=[]
def group(name,center=(0,0,0)):
    global holder
    holder=bpy.data.objects.new(name,None)
    sc.collection.objects.link(holder)
    holder.empty_display_size=.07
    holder.location=center
    holder['assembly']=True
    return holder
def mesh(name,verts,faces,mat,bevel=0):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.materials.append(materials[mat])
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bevel:
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=1,affect='EDGES',clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob=bpy.data.objects.new(name,me)
    sc.collection.objects.link(ob)
    ob.parent=holder
    ob.location=-holder.location
    parts.append((ob,mat))
    return ob
def stack(name,rings,mat,b=0):
    n=len(rings[0])
    faces=[list(reversed(range(n)))]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i
            c=j*n+(i+1)%n
            faces.append([a,c,c+n,a+n])
    faces.append(list(range((len(rings)-1)*n,len(rings)*n)))
    return mesh(name,[v for r in rings for v in r],faces,mat,b)
def box(name,center,size,mat,b=.009,rot=None):
    m=rot or Matrix.Identity(3)
    v=Vector(center)
    a,c,d=[i/2 for i in size]
    return stack(name,[[v+m@Vector((x,y,z)) for x,y in [(-a,-c),(a,-c),(a,c),(-a,c)]] for z in [-d,d]],mat,b)
def beam(name,a,b,w,d,mat,bev=.005):
    p=Vector(a); q=Vector(b)
    return box(name,(p+q)*.5,(w,d,(q-p).length),mat,bev,(q-p).to_track_quat('Z','Y').to_matrix())
def cyl(name,center,r,l,mat,n=10,axis='Z',bev=.004):
    p=Vector(center)
    m=Vector({'Z':(0,0,1),'Y':(0,1,0),'X':(1,0,0)}[axis]).to_track_quat('Z','Y').to_matrix()
    return stack(name,[[p+m@Vector((r*cos((2*i+1)*pi/n),r*sin((2*i+1)*pi/n),h)) for i in range(n)] for h in (-l/2,l/2)],mat,bev)
def taper(name,x,y,levels,mat,n=8):
    return stack(name,[[(x+r*cos((2*i+1)*pi/n),y+r*sin((2*i+1)*pi/n),z) for i in range(n)] for z,r in levels],mat)
def profile(name,path,y,thick,mat):
    return stack(name,[[(x,y+t,z) for x,z in path] for t in (-thick/2,thick/2)],mat)

# Read the actual empty assembly from the original scene. Only link cart parts.
with bpy.data.libraries.load(str(Path(__file__).with_name('cart_sheet_v1.blend'))) as (lib, dst):
    dst.objects=list(lib.objects)
empty=[o for o in dst.objects if o.type=='EMPTY' and not o.name.startswith('08')]
for root_ob in empty:
    sc.collection.objects.link(root_ob)
    for ob in root_ob.children:
        sc.collection.objects.link(ob)
        key=ob.data.materials[0].name.split('.')[0]
        ob.data.materials[0]=materials[key]
        parts.append((ob,key))
bpy.context.view_layer.update()
hand=list(parts)

def folder(name):
    coll=bpy.data.collections.new(name)
    sc.collection.children.link(coll)
    return coll
cart=folder("01  Display cart")
stand=folder("02  Shelter")
selector=folder("03  Selection post")
stage=folder("04  Lighting and camera")
display=group("Display origin")
for ob in empty: ob.parent=display
display.location=(.345,.32,.139)
display.rotation_euler.z=radians(49)
def move_to(ob,dest):
    sc.collection.objects.unlink(ob)
    dest.objects.link(ob)
for ob in empty+[a for a,_ in hand]+[display]:move_to(ob,cart)
group("Clipped stone pad")
outline=[(-2.7,-2.79),(2.7,-2.79),(3.13,-2.36),(3.13,2.22),(2.83,2.52),(-2.83,2.52),(-3.13,2.22),(-3.13,-2.36)]
stack('Single stone apron',[[(x,y,z) for x,y in outline] for z in (0,.14)],'slab',.018)
group("Cedar frame")
for t in (-1,1):
    x=2.755*t
    for s in (-1,1):
        y=s*2.03
        for i in (-1,1):
            for j in (-1,1):
                box("Base stone",(x+.19*i,y+.19*j,.399),(.38,.38,.522),'stone',.009)
        box("Base cap",(x,y,.762),(.678,.678,.206),'cap',.017)
        box("Post",(x,y,2.365),(.416,.416,3.013),'post',.019)
        box("Capital",(x,y,3.821),(.509,.513,.227),'frame',.012)
        beam("Knee brace",(x,y,2.997),(x-.947*t,y,3.944),.197,.215,'wood',.008)
        beam("Side brace",(x,y,2.997),(x,y-.947*s,3.944),.197,.215,'frame',.008)
    box("End beam",(x,0,4.044),(.309,4.966,.317),'frame',.017)
    box("Lintel",(0,2.284*t,4.038),(6.363,.306,.382),'frame',.016)
    box("Fascia",(0,2.584*t,4.19),(6.69,.20,.219),'wood',.007)
    # Closed timber triangle beneath the roof at each end
    stack("Gable end",[[(x0,-2.51,4.18),(x0,2.51,4.18),(x0,0,5.437)] for x0 in (3.009*t,3.067*t)],'post')
    for s in (-1,1):
        beam("End trim",(3.128*t,0,5.415),(3.128*t,s*2.556,4.17),.134,.122,'wood')
group("Forest-green back")
for i in range(20):
    box("Back plank",((i-9.5)*.264,2.16,2.013),(.264,.111,3.758),'wall' if i%3 else 'pine',.005)
box("Back wall sill",(0,2.213,.225),(5.426,.129,.167),'frame')
group("Green sheet metal")
slope=math.atan2(1.24,2.675)
for s in (-1,1):
    m=Matrix.Rotation(-s*slope,3,'X')
    center=Vector((0,1.3375*s,4.905))
    length=math.hypot(1.24,2.675)
    box("Roof sheet",center,(6.868,length,.125),'fir',.011,m)
    for j in range(-6,7):
        p=center+m@Vector((j*.562,0,.088))
        box("Standing seam",p,(.051,length,.059),'pine',.005,m)
    box("Drip edge",(0,2.66*s,4.269),(6.884,.097,.142),'seam',.011)
    for j in (-2,-1,0,1,2):
        p=center+m@Vector((j*1.31,0,-.141))
        box("Rafter",p,(.124,length-.06,.17),'frame',.008,m)
box("Ridge cap",(0,0,5.553),(6.928,.195,.136),'pine',.016)
def hoop(name,x,y,z,r,section,mat,n=32):
    path=[(x+(r+dr)*cos(i*2*pi/n),y+dy,z+(r+dr)*sin(i*2*pi/n)) for i in range(n) for dr,dy in section]
    k=len(section)
    f=[]
    for i in range(n):
        a=i*k; b=(i+1)%n*k
        for j in range(k):
            t=(j+1)%k
            f.append((a+j,b+j,b+t,a+t))
    mesh(name,path,f,mat)
group("Wheel crest")
hoop("Wheel tyre",0,-2.788,3.988,.566,[(-.016,-.067),(.038,-.067),(.038,.067),(-.016,.067)],'dark',24)
hoop("Chestnut rim",0,-2.788,3.988,.498,[(-.04,-.08),(.05,-.08),(.071,-.045),(.071,.07),(-.04,.07)],'light',24)
for i in range(6):
    a=i*pi/3
    beam("Spoke",(0,-2.789,3.988),(.49*sin(a),-2.789,3.988+.49*cos(a)),.081,.08,'wood')
cyl("Wheel boss",(0,-2.671,3.988),.129,.449,'frame',12,'Y')
cyl("Wheel pin",(0,-2.918,3.988),.085,.065,'steel',8,'Y')
group("Workshop lantern")
x,y=-1.382,-1.125
box("Fixture rail",(0,y,4.108),(5.545,.126,.138),'frame')
cyl("Drop",(x,y,3.917),.022,.341,'dark',8)
taper("Lamp hood",x,y,[(3.584,.238),(3.617,.236),(3.704,.100),(3.777,.069)],'dark')
taper("Lamp glass",x,y,[(3.207,.198),(3.596,.198)],'fire')
taper("Lamp foot",x,y,[(3.155,.124),(3.193,.224),(3.239,.224)],'iron')
for s in (-1,1):
    for t in (-1,1):
        box('Cage',(x+.131*s,y+.131*t,3.396),(.032,.032,.388),'dark',.002)
group("Rope")
for j in range(3):
    hoop("Coil",.765,1.988-.042*j,2.968,.259+.031*j,[(.026*cos(i*pi/3),.026*sin(i*pi/3)) for i in range(6)],'rope',16)
box("Rope peg",(.765,1.98,3.281),(.095,.37,.108),'wood')
box("Rope tie",(.765,1.918,3.259),(.097,.188,.17),'frame',.007)
beam("Rope end",(1.016,1.923,3.065),(1.123,1.951,2.572),.043,.043,'rope')
for ob in list(sc.collection.objects):move_to(ob,stand)
group("Select cart")
x,y=1.932,-3.044
box("Plaque stem",(x,y,.422),(.188,.195,.837),'post',.01)
m=Matrix.Rotation(radians(42),3,'X')
p=Vector((x,y,.873))
box("Plaque body",p,(.986,.65,.118),'frame',.014,m)
box("Selection face",p+m@Vector((0,0,.066)),(.829,.494,.02),'panel',.007,m)
for s in (-1,1):
    box("Frame edge",p+m@Vector((0,s*.287,.071)),(.981,.076,.048),'light',.006,m)
    box("End border",p+m@Vector((s*.453,0,.071)),(.077,.504,.047),'wood',.006,m)
for ob in list(sc.collection.objects):move_to(ob,selector)
for k,m in materials.items():
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=.77
    if k in ('fire','lamp'):
        bs.inputs['Emission Color'].default_value=m.diffuse_color
        bs.inputs['Emission Strength'].default_value=2.3 if k=='fire' else 1
def light(name,mode,loc,power,color,size):
    lamp=bpy.data.lights.new(name,mode)
    lamp.energy=power
    lamp.color=color
    ob=bpy.data.objects.new(name,lamp)
    stage.objects.link(ob)
    ob.location=loc
    if mode=='POINT':lamp.shadow_soft_size=size
    else:
        ob.rotation_euler=(Vector((0,0,1.5))-ob.location).to_track_quat('-Z','Y').to_euler()
        lamp.size=size
light("Key",'AREA',(5,-6,10),1670,(1,.84,.61),5)
light("Fill",'AREA',(-6,-4,4),680,(.91,.93,1),5)
light("Lantern glow",'POINT',(-1.38,-1.125,3.082),53,(1,.42,.09),.34)
light("Cart light",'POINT',(.99,.73,2.255),24,(1,.52,.19),.31)
camera=bpy.data.cameras.new("Station")
sc.camera=bpy.data.objects.new("Presentation camera",camera)
stage.objects.link(sc.camera)
sc.camera.location=(4.8,-16.9,6.8)
sc.camera.rotation_euler=(Vector((0,-.13,2.439))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
camera.lens=49
sc.world=bpy.data.worlds.new('Ambient')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.68,.743,.82,1)
sc.render.engine='CYCLES'
sc.cycles.samples=4 if preview else 24
sc.cycles.max_bounces=3
sc.cycles.use_denoising=True
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.render.resolution_x=1100 if preview else 2200
sc.render.resolution_y=750 if preview else 1500
sc.render.resolution_percentage=100
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=4
bpy.context.view_layer.update()
sc.render.filepath=str(Path(__file__).with_name("station_check.png"))
if not preview:
    sc.render.filepath="//cart_station_render.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_suffix(".blend")))
else:bpy.ops.render.render(write_still=True)
