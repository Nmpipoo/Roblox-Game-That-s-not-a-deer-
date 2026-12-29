"""Build the three empty cart tiers, then render a same-scale 3D lineup.
Run in Blender in background with -- --final for the release render.
"""
import bpy, bmesh, math, sys
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root / "concept-art/cart"
preview = "--final" not in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Camp transport"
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
def replica(prefix,name,start,to,ratio=1):
    head=next(o for o in empty if o.name.startswith(prefix))
    origin=Vector(to)
    group(name,origin)
    for old,material in hand:
        if old.parent!=head:continue
        new=old.copy()
        new.parent=holder
        new.location=ratio*(old.matrix_world.translation-Vector(start))
        new.scale=(ratio,)*3
        sc.collection.objects.link(new)
        parts.append((new,material))
def fixture(name,x,y,z):
    replica('07 ',name,(1.158,-.638,1.649),(x,y,z),1.04)
def bolt(x,y,z,s,r=.032):
    cyl("Pin",(x,y,z),r,.023,'rim',6,'Y',.003)
def flat_side(name,p,y,thick,mat,bev=.008):
    return stack(name,[[(x,y+t,z) for x,z in p] for t in (-thick/2,thick/2)],mat,bev)
def girder(name,x1,x2,y,z,w,h,mat):
    box(name,((x1+x2)/2,y,z),(x2-x1,w,h),mat,.012)
def rubber_wheel(name,x,y,r,width,lugs=False):
    # Lathed sidewall and rim around the local Y axle
    side=1 if y>0 else -1
    group(name,(x,y,r))
    n=16 if lugs else 20
    w=width*.5
    def lathe(name,points,mat):
        verts=[(x+rad*cos((2*i+1)*pi/n),y+offset,r+rad*sin((2*i+1)*pi/n))
            for rad,offset in points for i in range(n)]
        faces=[]
        for j in range(len(points)):
            a=j*n
            b=(j+1)%len(points)*n
            for i in range(n):
                m=(i+1)%n
                faces.append((a+i,a+m,b+m,b+i))
        mesh(name,verts,faces,mat)
    outer=(r-.024 if lugs else r)/cos(pi/n)
    lathe("Tyre",[(.49*r,-w*.92),(.66*r,-w*1.03),(.84*r,-w*.99),(outer,-w*.73),
                   (outer,w*.73),(.84*r,w*.99),(.66*r,w*1.03),(.49*r,w*.92)],'rubber')
    if lugs:
        for j in range(n):
            m=Matrix.Rotation(j*2*pi/n,3,'Y')
            p=Vector((x,y,r))+m@Vector((0,0,r-.022))
            box("Tread",p,(r*.24,width*.82,.044),'tread',.008,m)
    cyl("Rim barrel",(x,y,r),r*.53,width*.96,'iron',n,'Y',.015)
    def disk(label,k,off,depth,mat,n=12):
        cyl(label,(x,y+side*(w+off),r),k*r,depth,mat,n,'Y',.007)
    disk("Steel rim",.475,-.005,.038,'rim',n)
    disk("Dish",.397,.013,.036,'dark',n)
    disk("Hub",.238,.043,.06,'steel',8)
    disk("Grease cap",.13,.075,.035,'iron',8)
    for j in range(5):
        a=2*pi*j/5
        bolt(x+cos(a)*.30*r,y+side*(w+.03),r+sin(a)*.30*r,side,r*.037)
def basket(trailer):
    half,span,z,top,n,count=(2.24,1.04,1.06,2.04,13,8) if trailer else (1.75,.854,1.012,1.896,9,7)
    timber='frame' if not trailer else 'iron'
    metal='dark' if trailer else 'iron'
    group("Bed frame")
    pitch=(2*span-.08)/count
    for j in range(count):
        box("Deck plank",(0,(j-(count-1)*.5)*pitch,z-.05),(half*2-.10,pitch-.004,.10),
            ['bed1','bed2','bed3','bed1','bed2','bed1','bed3','bed2'][j],.006)
    for s in (-1,1):
        y=s*span
        box("Main runner",(0,y*.96,z-.168),(2*half,.163,.202),timber,.012)
        box("Bottom stave",(0,y,z+.120),(2*half-.11,.116,.252),'wood',.009)
        box("Upper stave",(0,y,z+.345),(2*half-.12,.107,.171),'bed1',.009)
        box("End sill",(s*(half-.082),0,z-.175),(.16,span*2,.18),timber,.011)
        box("End plank",(s*(half-.057),0,z+.125),(.128,span*2,.254),'bed2',.009)
        box("End upper",(s*(half-.057),0,z+.351),(.126,span*2,.184),'bed1',.008)
        box("End trim",(s*(half-.060),0,z+.457),(.154,span*2,.053),metal if trailer else 'light',.005)
        for es in (-1,1):
            x=(half-.086)*es
            box("Corner post",(x,y,(top+z-.36)*.5),(.177,.18,top-z+.15),timber if trailer else 'post',.012)
            box("Corner shoe",(x,y,z-.06),(.204,.202,.365),metal,.008)
            box("Corner plate",(x-es*.092,y+s*.104,z-.123),(.365,.024,.197),'steel' if trailer else 'iron',.006)
            box("End strap",(x+es*.105,y-s*.098,z-.119),(.026,.382,.19),metal,.005)
            for t in (0,.207):bolt(x-es*t,y+s*.12,z-.12,s)
            box("Corner brace",(x+es*.10,y,z+.202),(.033,.19,.49),metal,.006)
            for h in (.035,.357):
                cyl("Carriage bolt",(x+es*.12,y,z+h),.03,.025,'rim',6,'X',.003)
        for ux in ((-.80,.80) if trailer else (0,)):
            box("Stake",(ux,y,(z+top-.355)*.5),(.114,.162,top-z-.105),metal if trailer else 'post',.006)
            box("Stake strap",(ux,y+s*.085,z+.027),(.131,.035,.37),'iron',.005)
            bolt(ux,y+s*.109,z+.10,s)
        group("Rack "+str(n)+" places", (0,y,top))
        p=[(-half,top-.258),(-half,top-.032),(-half+.032,top)]
        step=(2*half-.68)/(n-1)
        for j in range(n):
            u=step*(j-(n-1)/2)
            p.extend([(u-.094,top),(u-.061,top-.083),(u-.033,top-.108),
                      (u+.033,top-.108),(u+.061,top-.083),(u+.094,top)])
        p.extend([(half-.032,top),(half,top-.032),(half,top-.258)])
        rail=profile("Slotted rail",p,y,.182,'wood')
        rail['notches']=n
        for e in (-1,1):
            x=e*(half-.084)
            box("Band",(x,y,top-.129),(.117,.199,.27),metal,.006)
            bolt(x,y+s*.103,top-.177,s)
        fixture("Rear corner light",half-.084,y,top)
        group("Side trim")
        if trailer:
            box("Steel side rib",(0,y+s*.066,top-.243),(2*half,.067,.062),'iron',.005)
            for x in (-1.85,1.85):
                box("Side reflector",(x,y+s*.121,z-.13),(.24,.027,.074),'cloth',.006)
    return half
def wagon():
    length=basket(False)
    for x,r in [(-1.082,.602),(1.002,.747)]:
        group("Carriage")
        cyl("Wagon axle",(x,0,r),.081,2.114,'iron',12,'Y')
        for s in (-1,1):
            box("Bearing",(x,s*.8,(r+.847)/2),(.32,.19,.847-r+.12),'ash',.016)
            box("Iron saddle",(x,s*.8,r+.03),(.36,.214,.116),'iron',.012)
            replica("03  Wheel "+str(s),"Wagon wheel",(0,s*.829,.698),(x,s*1.077,r),r/.698)
    group("Wagon drawbar",(-1.37,0,.752))
    for s in (-1,1):
        beam("Bridle",(-1.247,s*.539,.758),(-2.083,s*.049,.717),.102,.094,'iron')
    box("Pole",(-2.258,0,.763),(1.664,.148,.15),'post',.011,Matrix.Rotation(.103,3,'Y'))
    box("Throat strap",(-2.056,0,.742),(.165,.17,.179),'iron',.009,Matrix.Rotation(.103,3,'Y'))
    box("Grip housing",(-3.04,0,.848),(.154,.197,.18),'iron',.014)
    cyl("T handle",(-3.067,0,.854),.065,1.015,'light',10,'Y')
    for s in (-1,1):
        cyl("Wrapped handgrip",(-3.067,s*.34,.854),.079,.275,'cloth',10,'Y')
        cyl("Ferrule",(-3.067,s*.50,.854),.083,.049,'iron',10,'Y')
def trailer_bed():
    half=basket(True)
    group("Trailer chassis")
    cyl('Axle',(.201,0,.584),.092,2.78,'dark',10,'Y')
    for s in (-1,1):
        beam('A frame',(-half+.36,s*.921,.905),(-half-.976,0,.648),.137,.125,'iron',.011)
        box('Spring support',(.2,s*.932,.734),(.626,.19,.261),'iron',.014)
        box('Leaf spring',(.2,s*.98,.685),(1.13,.115,.071),'steel',.009)
    beam('Tow tongue',(-half+.21,0,.816),(-half-1.71,0,.587),.157,.15,'steel',.009)
    box("Coupler",(-half-1.81,0,.587),(.343,.213,.165),'iron',.024)
    cyl("Hitch lock",(-half-1.85,0,.687),.072,.065,'rim',8)
    for s in (-1,1):
        rubber_wheel("Trailer wheel",.201,s*1.366,.584,.408)
        group("Trailer mudguard")
        y=1.367*s
        path=[(-.591,.901),(-.221,1.305),(.631,1.305),(.993,.901),(.879,.875),(.57,1.202),(-.166,1.202),(-.47,.875)]
        flat_side('Pressed steel guard',path,y,.506,'iron',.011)
        box('Rib',(.205,y+s*.259,1.255),(.736,.022,.037),'steel',.004)
        for e in (-1,1):
            box("Wing mount",(.2+e*.433,y*.875,1.161),(.105,.238,.129),'iron',.01)
        box('Mud flap',(.956,y,.671),(.067,.441,.45),'rubber',.006)

def atv():
    for x in (-.829,.829):
        for s in (-1,1):
            rubber_wheel("ATV wheel",x,s*.693,.451,.422,True)
        group("Suspension")
        cyl("Axle",(x,0,.451),.087,1.59,'iron',10,'Y')
    group("ATV belly")
    box("Main frame",(0,0,.569),(2.136,.743,.305),'dark',.072)
    box("Crankcase",(.015,0,.77),(.78,.776,.48),'iron',.071)
    box("Footboard",(.019,0,.463),(.834,1.496,.117),'dark',.028)
    box("Towing eye",(1.279,0,.435),(.715,.18,.105),'steel',.012)
    cyl('Ball joint',(1.575,0,.473),.064,.158,'rim',8)
    for s in (-1,1):
        box("Tread strip",(0,s*.74,.482),(.747,.042,.091),'steel',.01)
        cyl("Motor disc",(.155,s*.41,.738),.192,.109,'dark',10,'Y',.012)
        cyl("Motor cap",(.155,s*.468,.738),.132,.045,'steel',10,'Y',.008)
        cyl("Motor boss",(.155,s*.499,.738),.081,.023,'iron',8,'Y')
        for x in (-.806,.806):
            beam("Control arm",(x*.72,s*.29,.709),(x,s*.56,.476),.081,.088,'steel')
        for z in (.723,.790,.857):
            box("Cooling fin",(-.189,s*.41,z),(.234,.077,.034),'steel',.004)
        beam("Foot well",(-.407,s*.647,.464),(-.624,s*.62,.92),.093,.146,'iron')
    group("ATV body")
    box("Tank",(-.355,0,1.065),(.702,.781,.465),'paint',.100)
    box("Saddle base",(.335,0,1.033),(.979,.625,.276),'under',.064)
    flat_side("Saddle",[(-.219,1.181),(-.120,1.31),(.049,1.272),(.624,1.294),(.76,1.265),(.812,1.152),(.678,1.118),(-.129,1.116)],0,.566,'brown',.036)
    flat_side("Seat cushion",[(-.221,1.279),(-.131,1.351),(.059,1.294),(.59,1.322),(.717,1.316),(.76,1.24),(.086,1.217)],0,.551,'saddle',.018)
    front=[(-1.397,.803),(-1.337,1.047),(-1.144,1.179),(-.561,1.17),(-.385,1.003),(-.283,.628),(-.373,.574),(-.649,.978),(-1.116,.978),(-1.282,.787)]
    back=[(.302,.658),(.428,1.046),(.566,1.165),(1.22,1.165),(1.377,1.006),(1.31,.756),(1.201,.786),(1.143,.968),(.598,.969),(.39,.576)]
    for s in (-1,1):
        flat_side("Front mudguard",front,s*.612,.575,'paint',.02)
        flat_side("Rear mudguard",back,s*.612,.575,'paint',.02)
        box("Front fender stripe",(-.872,s*.902,1.040),(.457,.019,.077),'trim',.009)
        box("Back fender stripe",(.89,s*.902,1.035),(.407,.019,.077),'trim',.007)
        box("Tail light",(1.317,s*.684,.932),(.089,.273,.128),'fold',.016)
    box("Nose",(-.983,0,.891),(.683,1.157,.534),'under',.057)
    box("Hood",(-.891,0,1.127),(.822,.909,.222),'paint',.072)
    box("Radiator",(-1.337,0,.849),(.104,.802,.403),'dark',.036)
    for height in (.753,.865,.977):
        box("Grille",(-1.398,0,height),(.069,.639,.04),'steel',.006)
    for s in (-1,1):
        box("Headlamp rim",(-1.335,s*.594,.958),(.157,.397,.222),'iron',.038)
        box("Headlamp",(-1.419,s*.594,.961),(.036,.317,.147),'honey',.021)
        box("Lamp lens",(-1.439,s*.594,.965),(.01,.251,.086),'bone',.003)
        beam("Brush guard",(-1.446,s*.276,.548),(-1.48,s*.384,.861),.062,.067,'iron')
    box("Front bumper",(-1.381,0,.575),(.217,1.365,.135),'iron',.048)
    box("Top bar",(-1.478,0,.856),(.071,.879,.068),'iron',.013)
    box("Skid plate",(-1.251,0,.451),(.382,.759,.116),'steel',.024,Matrix.Rotation(.342,3,'Y'))
    group("ATV racks")
    for x,top,w,d in [(-.971,1.321,1.391,.521),(.983,1.246,1.489,.522)]:
        for s in (-1,1):
            box("Rack crossbar",(x+s*d*.5,0,top),(.064,w,.065),'iron',.012)
            for a in (-1,1):
                box("Rack bracket",(x+s*d*.3,w*.28*a,top-.104),(.051,.059,.169),'dark',.007)
        for i in (-2,-1,0,1,2):
            box("Rack slat",(x,w*i*.24,top),(d,.059,.061),'iron',.009)
    group("Steering")
    beam("Column",(-.56,0,1.172),(-.324,0,1.569),.121,.154,'iron')
    box("Gauge housing",(-.414,0,1.476),(.27,.436,.223),'paint',.049,Matrix.Rotation(.308,3,'Y'))
    box("Console",(-.347,0,1.536),(.191,.311,.13),'dark',.031,Matrix.Rotation(.308,3,'Y'))
    cyl("Bar",(-.30,0,1.568),.04,.427,'steel',8,'Y')
    for s in (-1,1):
        beam("Handlebar",(-.30,s*.203,1.568),(-.237,s*.421,1.699),.061,.065,'steel')
        cyl("Rubber grip",(-.232,s*.558,1.691),.056,.309,'rubber',8,'Y')
        cyl("Ring",(-.232,s*.427,1.691),.065,.058,'steel',8,'Y')

a=len(parts)
wagon()
b=len(parts)
trailer_bed()
c=len(parts)
atv()
sets=[parts[:a],parts[a:b],parts[b:c],parts[c:]]
labels=['01   Handcart','02   Wagon','03   Trailer','04   Utility quad']
models=[]
for i,items in enumerate(sets):
    col=bpy.data.collections.new(labels[i])
    sc.collection.children.link(col)
    assembly=bpy.data.objects.new(labels[i],None)
    col.objects.link(assembly)
    assembly.empty_display_size=.13
    models.append(assembly)
    for obj in set([o for o,k in items]+[o.parent for o,k in items]):
        if not obj.parent:
            obj.parent=assembly
        col.objects.link(obj)
        sc.collection.objects.unlink(obj)
    print(labels[i],len(items),'meshes')
    if i<3:assembly["antler_slots"]=[12,18,26][i]
models[3].parent=models[2]
models[3].scale=(1.18,)*3
models[3].location=(-4.09-1.575*1.18,0,0)
bpy.context.view_layer.update()
# Arrange the models in real space on a shared horizontal plane.
normal=Vector((-.69,-.96,.685)).normalized()
right=Vector((-normal.y,normal.x,0)).normalized()
up=normal.cross(right)
key=(up*.43-right*.44+normal*.60+Vector((0,0,.88))).normalized()
def bounds(items):
    vs=[ob.matrix_world@v.co for ob,_ in items for v in ob.data.vertices]
    xs=[p.dot(right) for p in vs]
    ys=[p.dot(up) for p in vs]
    return min(xs),max(xs),min(ys),max(ys)
cursor=0
axis=Vector((normal.x,normal.y,0)).normalized()
groups=[sets[0],sets[1],sets[2]+sets[3]]
for model,items in zip(models,groups):
    x0,x1,y0,y1=bounds(items)
    shift=(y0+y1)*.5
    model.location=right*(cursor-x0)+axis*((shift-.10*(y1-y0))/(-axis.dot(up)))
    cursor+=x1-x0+.585
bpy.context.view_layer.update()
height=0
for items in groups:
    x0,x1,y0,y1=bounds(items)
    print("Extents",x0,x1,y0,y1,flush=True)
width=cursor-.585
x0,x1,y0,y1=bounds(parts)
target=right*(width/2)+up*((y0+y1)/2)
camera=bpy.data.cameras.new('Lineup')
camera.type='ORTHO'
camera.ortho_scale=width+.95
sc.camera=bpy.data.objects.new('Comparison camera',camera)
sc.collection.objects.link(sc.camera)
sc.camera.location=target+normal*32
sc.camera.rotation_euler=(-normal).to_track_quat('-Z','Y').to_euler()

# Match the original sheet's face lighting. The shader stays fully editable.
for mat,m in materials.items():
    m.use_nodes=True
    nodes=m.node_tree.nodes
    nodes.clear()
    def wire(a,b):m.node_tree.links.new(a,b)
    geo=nodes.new("ShaderNodeNewGeometry")
    dot=nodes.new("ShaderNodeVectorMath")
    dot.operation='DOT_PRODUCT'
    dot.inputs[1].default_value=key
    wire(geo.outputs['True Normal'],dot.inputs[0])
    ramp=nodes.new("ShaderNodeValToRGB")
    wire(dot.outputs['Value'],ramp.inputs[0])
    # light value = .54 + .75 * max(dot,0) + .25 * min(dot,0)
    lo=nodes.new("ShaderNodeMath")
    lo.operation='MULTIPLY_ADD'
    wire(dot.outputs['Value'],lo.inputs[0])
    lo.inputs[1].default_value=.25
    lo.inputs[2].default_value=.54
    bright=nodes.new("ShaderNodeMath")
    bright.operation='MULTIPLY_ADD'
    wire(ramp.outputs[0],bright.inputs[0])
    bright.inputs[1].default_value=.50
    wire(lo.outputs[0],bright.inputs[2])
    em=nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=m.diffuse_color
    if mat not in ('lamp','fire'):wire(bright.outputs[0],em.inputs[1])
    dest=nodes.new('ShaderNodeOutputMaterial')
    wire(em.outputs[0],dest.inputs[0])
    for nd,p in zip([geo,dot,ramp,lo,bright,em,dest],[(-1050,0),(-850,0),(-620,200),(-590,-125),(-300,0),(-60,0),(150,0)]):nd.location=p
sc.world=bpy.data.worlds.new('Paper grey')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(*rgb("E8E9ED"),1)
sc.render.engine='CYCLES'
sc.cycles.samples=6 if preview else 24
sc.cycles.use_adaptive_sampling=False
sc.cycles.max_bounces=0
sc.cycles.use_denoising=False
sc.view_settings.view_transform='Standard'
sc.render.resolution_percentage=100
sc.render.resolution_x=1800 if preview else 4800
sc.render.resolution_y=round(sc.render.resolution_x*(y1-y0+.87)/camera.ortho_scale)
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.dither_intensity=0
sc.render.filepath=str(Path(__file__).with_name("upgrade_check.png") if preview else out / "cart_upgrades_v1.png")
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=5
if not preview:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_suffix('.blend')))
bpy.ops.render.render(write_still=True)
