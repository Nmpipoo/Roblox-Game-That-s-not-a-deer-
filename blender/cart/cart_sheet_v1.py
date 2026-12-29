"""Build a low-poly camp cart from meshes and render one six-view design sheet."""
import bpy, bmesh, math, sys
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root / "concept-art/cart"
preview = "--final" not in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Antler cart"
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
def ring(name,y,levels,mat):
    n=24
    verts=[(r*cos((2*i+1)*pi/n),y+t,R+r*sin((2*i+1)*pi/n)) for r,t in levels for i in range(n)]
    faces=[]
    for j in range(len(levels)):
        for i in range(n):
            a=j*n; c=((j+1)%len(levels))*n
            faces.append((a+i,a+(i+1)%n,c+(i+1)%n,c+i))
    mesh(name,verts,faces,mat)

R=.698
group("01  Bed and axle")
for i in range(5):
    box("Floor plank %s"%(i+1),(0,(i-2)*.243,.941),(2.38,.240,.091),
        ['bed1','bed2','bed3','bed1','bed2'][i],.007)
for s in (-1,1):
    box("Long bearer",(0,s*.552,.830),(2.49,.137,.17),'frame',.012)
    box("Sill",(0,s*.630,1.06),(2.40,.086,.203),'wood',.009)
    box("End board",(s*1.187,0,1.085),(.095,1.205,.238),'bed2',.009)
    box("End cap",(s*1.19,0,1.203),(.112,1.174,.042),'light',.006)
    box("End bearer",(s*1.124,0,.846),(.138,1.295,.137),'frame')
    box("Axle block",(0,s*.548,.724),(.316,.17,.167),'ash',.012)
cyl("Axle",(0,0,R),.067,1.79,'dark',12,'Y')
slots=[(i-2.5)*.364 for i in range(6)]
for s in (-1,1):
    group("02  Notched rail "+str(s))
    for e in (-1,1):
        x=e*1.158; y=s*.638
        box("Rail upright",(x,y,1.144),(.144,.148,.708),'post',.012)
        box("Foot strap",(x,y,.912),(.156,.163,.111),'iron',.009)
        cyl("Square cut fastener",(x,s*.725,.912),.025,.02,'steel',6,'Y',.002)
    y=s*.638
    path=[(-1.237,1.422),(-1.237,1.622),(-1.21,1.649)]
    for x in slots:
        path.extend([(x-.094,1.649),(x-.061,1.566),(x-.033,1.541),
                     (x+.033,1.541),(x+.061,1.566),(x+.094,1.649)])
    path += [(1.21,1.649),(1.237,1.622),(1.237,1.422)]
    profile("Six saddles",path,y,.163,'wood')
    for e in (-1,1):
        x=e*1.157
        box("Rail binding",(x,y,1.535),(.086,.175,.236),'iron',.007)
        cyl("Fastener",(x,s*.727,1.476),.022,.017,'steel',6,'Y',.001)

for s in (-1,1):
    y=s*.829
    group("03  Wheel "+str(s),(0,y,R))
    ring("Chestnut felloe",y,[(.519,-.054),(.536,-.074),(.644,-.074),(.644,.074),(.536,.074),(.519,.054)],'wheel')
    outer=R/cos(pi/24)
    ring("Iron tyre",y,[(.622,-.083),(.681,-.083),(outer,-.062),(outer,.062),(.681,.083),(.622,.083)],'iron')
    for i in range(6):
        a=i*pi/3
        c=Vector((0,y,R))
        mat=Matrix.Rotation(a,3,'Y')
        stack("Spoke %d"%(i+1),[[c+mat@Vector((x,j,h)) for x,j in [(-w,-.047),(w,-.047),(w,.047),(-w,.047)]] for h,w in [(.065,.072),(.553,.054)]],'light',.008)
    cyl("Wood hub",(0,y,R),.171,.225,'post',12,'Y',.014)
    cyl("Hub band",(0,s*.937,R),.144,.051,'dark',12,'Y',.006)
    cyl("Hub cap",(0,s*.977,R),.10,.055,'steel',8,'Y',.009)
    cyl("Axle bolt",(0,s*1.006,R),.05,.025,'iron',6,'Y',.004)

group("04  Pull frame")
for s in (-1,1):
    y=s*.464
    box("Shaft",(-1.767,y,.862),(1.35,.116,.119),'post',.011)
    box("Grip end",(-2.372,y,.863),(.135,.13,.135),'frame',.01)
    box("Shaft ferrule",(-1.321,y,.86),(.132,.131,.132),'iron',.007)
cyl("Crossbar",(-2.374,0,.866),.07,1.138,'light',8,'Y',.005)
for s in (-1,1):
    cyl("End tie",(-2.374,.541*s,.866),.077,.065,'iron',8,'Y',.004)
group("05  Faded tie")
for i in range(3):
    cyl("Wound cloth",(-2.374,(i-1)*.073,.866),[.088,.095,.086][i],.087,['cloth','knot','cloth'][i],8,'Y',.005)
box("Knot",(-2.446,0,.853),(.099,.123,.108),'fold',.016,Matrix.Rotation(.3,3,'X'))
for s in (-1,1):
    rings=[]
    for x,y,z,w,tilt in [(-2.439,.02,.837,.043,0),(-2.474,.065,.753,.052,.012),(-2.501+.028*s,.108,.706,.045,.016),(-2.531+.051*s,.152,.661+.014*s,.042,-.009)]:
        rings.append([(x+dx+.045*dy,s*y+dy,z+tilt*dy/w) for dx,dy in [(-.011,-w),(-.011,w),(.011,w),(.011,-w)]])
    stack("Cloth tail",rings,'cloth' if s==1 else 'knot')
group("06  Folding prop",(-1.097,0,.765))
box("Hinge block",(-1.1,0,.766),(.199,.235,.157),'iron',.014)
cyl("Hinge pin",(-1.096,0,.75),.051,.267,'steel',8,'Y')
beam("Kickstand",(-1.096,0,.739),(-1.245,0,.066),.113,.136,'post',.009)
box("Foot",(-1.245,0,.059),(.183,.194,.118),'iron',.011)

group("07  Lantern")
x,y=1.158,-.638
box("Lamp post",(x,y,1.733),(.137,.141,.203),'post',.01)
box("Lamp collar",(x,y,1.788),(.175,.178,.07),'frame',.008)
taper("Lantern base",x,y,[(1.814,.13),(1.835,.17),(1.88,.17),(1.9,.146)],'iron')
taper("Amber glass",x,y,[(1.891,.135),(1.934,.152),(2.083,.152),(2.13,.135)],'lamp')
taper("Lamp cap",x,y,[(2.119,.178),(2.154,.177),(2.219,.093),(2.227,.069)],'iron')
cyl("Finial",(x,y,2.24),.046,.049,'steel',8)
for s in (-1,1):
    for t in (-1,1):
        box("Lamp upright",(x+.105*s,y+.105*t,2.0),(.028,.028,.25),'dark',.003)
    box("Warm pane",(x+.143*s,y,2.007),(.007,.102,.164),'fire',0)
    box("Warm pane",(x,y+.143*s,2.007),(.102,.007,.164),'fire',0)
    beam("Bail",(x+s*.092,y,2.162),(x+s*.067,y,2.329),.024,.022,'dark',.002)
box("Bail top",(x,y,2.323),(.15,.026,.025),'dark',.002)

def bone(name,pts):
    path=[Vector(p[:3]) for p in pts]
    rings=[]
    for i,p in enumerate(path):
        t=(path[min(i+1,len(pts)-1)]-path[max(i-1,0)]).normalized()
        b=t.cross(Vector((1,0,0))).normalized()
        a=b.cross(t)
        rings.append([p+pts[i][3]*(a*cos(j*pi/3+.25)+b*sin(j*pi/3+.25)) for j in range(6)])
    stack(name,rings,'bone')
for s in (-1,1):
    for i,x in enumerate(slots):
        y=s*.638
        group("08  Antler "+str(s)+"-"+str(i+1),(x,y,1.54))
        scale=[1,.93,1.09,.96,1.06,1][i]
        def branch(name,coords):
            points=[]
            for dx,dy,z,r in coords:
                lean=dy+s*max(0,z-.12)*.12
                u,v=.81*dx+.59*lean-(.21 if s < 0 else .105)*max(z-.12,0),-.59*dx+.81*lean
                points.append((x+u,y+v,1.54+z*scale,r))
            bone(name,points)
        cyl("Burr",(x,y,1.548),.068,.066,'base',7,'Z')
        branch("Crown",[(0,0,-.045,.039),(0,0,.109,.047),(-.03,0,.222,.043),
             (-.112,0,.37,.034),(-.158,.01,.51,.023),(-.161,.023,.596,.015),(-.132,.045,.686,.001)])
        branch("Brow",[(0,0,.115,.031),(.079,.023,.190,.023),(.113,.038,.29,.001)])
        branch("Tine A",[(-.021,0,.212,.031),(.047,-.035,.351,.024),(.070,-.048,.448,.014),(.062,-.051,.529,.001)])
        branch("Tine B",[(-.100,0,.347,.029),(-.038,-.013,.477,.021),(-.021,-.014,.561,.013),(-.035,-.012,.65,.001)])
bpy.context.view_layer.update()
assert sum(ob.name.startswith('Spoke ') for ob,_ in parts)==12
assert sum(ob.name.startswith('Floor plank') for ob,_ in parts)==5
assert sum(ob.name.startswith('Burr') for ob,_ in parts)==12
if not preview:
    sc.view_settings.view_transform='Standard'
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            space.region_3d.view_distance=6
            space.region_3d.view_location=(-.45,0,1.12)
            space.region_3d.view_rotation=Vector((-.68,-.75,.65)).to_track_quat('Z','Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_suffix('.blend')))

# Render a single orthographic sheet of the six projections of the source meshes.
# Pinhole coordinates in the last two studies share a single framing transform.
source=[]
for ob,mat in parts:
    points=[ob.matrix_world@v.co for v in ob.data.vertices]
    faces=[(tuple(f.vertices),f.normal.copy()) for f in ob.data.polygons]
    source.append((points,faces,mat,ob.parent.name.startswith("08")))
sheet=bpy.data.scenes.new("Sheet")
bpy.context.window.scene=sheet
verts=[]; faces=[]; colors=[]
def project(cam,load=False):
    normal=Vector(cam).normalized()
    right=Vector((1,0,0)) if cam[2]==1 else Vector((0,0,1)).cross(normal).normalized()
    up=normal.cross(right)
    light=(up*.43-right*.44+normal*.60+Vector((0,0,.88))).normalized()
    mid=Vector((-.48,0,1.12))
    depth=11 if cam[2] not in (0,1) else 0
    pos=[]; poly=[]; rgbvals=[]
    for points,fs,mat,antler in source:
        if antler and not load:continue
        start=len(pos)
        for w in points:
            p=w-mid
            z=p.dot(normal)
            k=depth/(depth-z) if depth else 1
            pos.append((p.dot(right)*k,p.dot(up)*k,z*k))
        for inds,n in fs:
            nd=n.dot(light)
            lum=.54+.75*max(0,nd)+.25*min(0,nd)
            if mat=='bone':lum=.70+.47*max(0,nd)+.23*min(0,nd)
            if mat in ('lamp','fire'):lum=1.02 if mat=='fire' else .982
            poly.append(tuple(start+i for i in inds))
            rgbvals.append(tuple(min(1,k*lum) for k in materials[mat].diffuse_color[:3])+(1,))
    xs,ys,zs=zip(*pos)
    bounds=(min(xs),max(xs),min(ys),max(ys))
    return pos,poly,rgbvals,bounds
def place(data,cx,cy,scale,baseline=False,reference=None):
    points,fs,cs,bounds=data
    l,r,b,t=reference or bounds
    dx=cx-scale*(l+r)/2
    dy=cy-scale*(b if baseline else (t+b)/2)
    start=len(verts)
    verts.extend([((dx+scale*x-1800)/360,(dy+scale*y-1200)/360,z*.40) for x,y,z in points])
    faces.extend([tuple(start+i for i in f) for f in fs])
    colors.extend(cs)
    a,d,e,g=data[3]
    print("Bounds on sheet",*(round(x) for x in (dx+scale*a,dx+scale*d,dy+scale*e,dy+scale*g)),flush=True)
upper=[project(cam) for cam in [(0,-1,0),(-1,0,0),(1,0,0)]]
widths=[item[3][1]-item[3][0] for item in upper]
scale=3100/sum(widths)
dx=102
for obj,w in zip(upper,widths):
    place(obj,dx+scale*w/2,1240,scale,True)
    dx+=scale*w+148
angle=(-.62,-.90,.83)
empty=project(angle)
full=project(angle,True)
top=project((0,0,1))
width=empty[3][1]-empty[3][0]
small=min(1095/width,1110/(top[3][1]-top[3][0]))
place(top,635,615,small)
place(empty,1800,615,small)
place(full,2965,615,small,reference=empty[3])

me=bpy.data.meshes.new("Projections")
me.from_pydata(verts,[],faces)
me.update()
attribute=me.color_attributes.new(name='FaceColor',type='FLOAT_COLOR',domain='CORNER')
attribute.data.foreach_set('color',[c for p,col in zip(me.polygons,colors) for i in p.loop_indices for c in col])
ob=bpy.data.objects.new('All views',me)
sheet.collection.objects.link(ob)
m=bpy.data.materials.new('Flat light')
m.use_nodes=True
nodes=m.node_tree.nodes
nodes.clear()
col=nodes.new('ShaderNodeVertexColor')
col.layer_name='FaceColor'
em=nodes.new('ShaderNodeEmission')
dest=nodes.new('ShaderNodeOutputMaterial')
m.node_tree.links.new(col.outputs[0],em.inputs[0])
m.node_tree.links.new(em.outputs[0],dest.inputs[0])
me.materials.append(m)
cam=bpy.data.cameras.new("Orthographic")
cam.type='ORTHO'
cam.ortho_scale=10
sheet.camera=bpy.data.objects.new("Sheet camera",cam)
sheet.camera.location=(0,0,9)
sheet.collection.objects.link(sheet.camera)
sheet.world=bpy.data.worlds.new("Grey")
sheet.world.use_nodes=True
sheet.world.node_tree.nodes.get('Background').inputs[0].default_value=(*rgb("E8E9ED"),1)
sheet.render.engine='CYCLES'
sheet.cycles.samples=8 if preview else 32
sheet.cycles.use_adaptive_sampling=False
sheet.cycles.max_bounces=0
sheet.cycles.use_denoising=False
sheet.view_settings.view_transform='Standard'
sheet.render.resolution_percentage=100
sheet.render.resolution_x=1500 if preview else 3600
sheet.render.resolution_y=1000 if preview else 2400
sheet.render.image_settings.file_format='PNG'
sheet.render.image_settings.color_mode='RGB'
sheet.render.dither_intensity=0
sheet.render.filepath=str(Path(__file__).with_name("campcart_check.png") if preview else out / "cart_sheet_v1.png")
print('OUTPUT',sheet.render.filepath,flush=True)
bpy.ops.render.render(write_still=True)
