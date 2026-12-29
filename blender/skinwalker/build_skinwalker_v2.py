# Builds the skinwalker mesh + rig. Run: blender -b --python build_skinwalker_v2.py -- <out.blend> <concept.png>
import bpy, sys, os, math
from mathutils import Vector, Matrix
OUT, CONCEPT = sys.argv[sys.argv.index('--')+1:][:2]
HERE=os.path.dirname(os.path.abspath(OUT))
bpy.ops.wm.read_factory_settings(use_empty=True)
S=0.00284                       # concept pixels -> units (keeps the deer's head size)
def P(px,py,x=0): return Vector((x*S,(px-400)*S,(903-py)*S))

# ---------- palette sampled from the concept ----------
img=bpy.data.images.load(CONCEPT); W,H=img.size; pix=list(img.pixels)
def samp(x,y):
    r=[0,0,0]
    for dx in range(-2,3):
        for dy in range(-2,3):
            i=((H-1-(y+dy))*W+x+dx)*4
            for c in range(3): r[c]+=pix[i+c]/25
    return r
COL={k:samp(*p) for k,p in dict(coat=(420,240),top=(320,165),dark=(470,390),cream=(268,303),creamd=(268,303),
  antler=(180,227),leg=(400,400),mid=(372,640),low=(340,810),hoof=(328,890),face=(110,315),muzzle=(56,322),ear=(172,277),nose=(28,320)).items()}
COL['creamd']=[c*.86 for c in COL['cream']]; COL['eye']=[.10,.09,.09]; COL['pupil']=[.95,.92,.84]
names=list(COL); N=4; CELL=16
pal=bpy.data.images.new('skinwalker_palette',N*CELL,N*CELL)
buf=[0]*(N*CELL)**2*4
for y in range(N*CELL):
    for x in range(N*CELL):
        k=(y//CELL)*N+x//CELL; c=COL[names[k]] if k<len(names) else [0,0,0]
        buf[(y*N*CELL+x)*4:(y*N*CELL+x)*4+4]=[*c,1]
pal.pixels=buf; pal.filepath_raw=os.path.join(HERE,'skinwalker_palette.png'); pal.file_format='PNG'; pal.save(); pal.pack()
def cell(n): k=names.index(n); return ((k%N+.5)/N,(k//N+.5)/N)

V=[];F=[];FC=[];WT=[]
def add(vs,fs,cols,ws):
    # orient the closed part outward
    b=len(V); vol=0
    for f in fs:
        for i in range(1,len(f)-1): vol+=vs[f[0]].dot(vs[f[i]].cross(vs[f[i+1]]))
    if vol<0: fs=[tuple(reversed(f)) for f in fs]
    V.extend(vs); F.extend(tuple(b+i for i in f) for f in fs); FC.extend(cols); WT.extend(ws)
def loft(rings,weights,colf):
    n=len(rings[0]); vs=[v for r in rings for v in r]; fs=[];cs=[]
    for i in range(len(rings)-1):
        for j in range(n):
            fs.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)); cs.append(colf(i,j))
    fs.append(tuple(range(n))[::-1]); cs.append(colf(0,0)); fs.append(tuple((len(rings)-1)*n+j for j in range(n))); cs.append(colf(len(rings)-2,0))
    add(vs,fs,cs,[w for w in weights for _ in range(n)])

# ---------- torso + neck: (top outline point, belly outline point, half width, stripe half width, weights) ----------
# the neck's front end is locked inside the skull, so it can never pull away; the bend happens in the next two rings
T=[((128,284),(100,339),33,30,{'Head':1}),
   ((150,283),(122,345.5),36,28,{'Head':.85,'Neck2':.15}),
   ((172,284),(160,356),36,26,{'Head':.35,'Neck2':.65}),
   ((206,286),(211,370),35,24,{'Neck1':.5,'Neck2':.5}),
   ((277,167),(322,240),48,27,{'Chest':.6,'Neck1':.4}),
   ((356,136),(336,236),60,27,{'Chest':1}),
   ((437,185),(362,268),71,29,{'Chest':1}),
   ((478,268),(398,330),64,28,{'Chest':.5,'Spine':.5}),
   ((523,325),(430,383),52,23,{'Spine':1}),
   ((540,400),(465,437),42,14,{'Spine':.5,'Hips':.5}),
   ((570,440),(481,488),52,3,{'Hips':1}),
   ((579,490),(494,520),52,2,{'Hips':1}),
   ((562,536),(512,536),30,2,{'Hips':1})]
rings=[]
for (t,b,w,c,_) in T:
    t=Vector(t);b=Vector(b); q=lambda k,x:P(*(t.lerp(b,k)),x)
    k=min(.30,30/max((b-t).length,1))   # cream band height as seen from the side
    if c<=3: k=.06
    rings.append([q(0,w*.22),q(.22,w*.80),q(.52,w),q(1-k,c*1.15),q(1,c*.7),
                  q(1,-c*.7),q(1-k,-c*1.15),q(.52,-w),q(.22,-w*.80),q(0,-w*.22)])
def tcol(i,j):
    if j in(3,4,5) and i<10: return 'cream' if i<4 else ('cream' if j==4 else 'creamd')
    return {9:'top',0:'top',8:'top'}.get(j,'coat' if j in(1,7) else 'dark')
loft(rings,[t[4] for t in T],tcol)

# ---------- limbs: (y, x0, x1, side offset, half width, weights, colour below) ----------
def limb(rows,s,sfx):
    R=[];Wt=[]
    for y,x0,x1,o,h,w,_ in rows:
        c=.28; d=(x1-x0)
        pts=[(x0,-1+2*c),(x0,1-2*c),(x0+d*c,1),(x1-d*c,1),(x1,1-2*c),(x1,-1+2*c),(x1-d*c,-1),(x0+d*c,-1)]
        R.append([P(px,y,s*(o+h*k)) for px,k in pts]); Wt.append({(b+sfx if b not in('Hips','Chest') else b):v for b,v in w.items()})
    loft(R,Wt,lambda i,j:rows[i][6])
front=[(190,402,430,48,8,{'Scap':1},'coat'),(214,396,436,62,16,{'Scap':1},'coat'),(250,393,441,77,21,{'Scap':.8,'FUpper':.2},'coat'),(300,397,440,84,20,{'FUpper':1},'leg'),
 (522,367,397,98,14,{'FUpper':1},'leg'),(549,358,397,102,18.5,{'FUpper':.5,'FLower':.5},'leg'),(573,362,390,102,14.5,{'FLower':1},'mid'),
 (713,336,358,105,11.5,{'FLower':1},'mid'),(740,330,363,106,16,{'FLower':.5,'FCannon':.5},'mid'),(761,333,357,106,11.5,{'FCannon':1},'low'),(872,322,350,107,13.5,{'FCannon':.5,'FHoof':.5},'low')]
back=[(440,516,556,24,14,{'Hips':1},'coat'),(494,493,579,43,28,{'Hips':.5,'BUpper':.5},'coat'),(555,493,558,46,23,{'BUpper':1},'leg'),
 (604,492,541,43,16,{'BUpper':.5,'BLower':.5},'leg'),(640,512,560,42,13,{'BLower':1},'leg'),(684,545,590,41,20,{'BLower':.5,'BCannon':.5},'mid'),
 (715,543,585,42,16,{'BCannon':1},'low'),(835,530,559,51,14.5,{'BCannon':1},'low'),(858,526,560,53,15.5,{'BCannon':.5,'BHoof':.5},'low'),(872,523,556,53,16,{'BHoof':1},'low')]
def hoof(t0,t1,b0,b1,o,h,s,b):
    for a,c in((-1,-.05),(.05,1)):     # two toes: the split hoof
        r=[]
        for y,x0,x1,k in((870,t0,t1,.84),(903,b0,b1,1)):
            r.append([P(x0,y,s*(o+h*k*(a*.72 if a==-1 else a))),P(x0,y,s*(o+h*k*(c*.72 if c==1 else c))),P(x1,y,s*(o+h*k*c)),P(x1,y,s*(o+h*k*a))])
        loft(r,[{b:1}]*2,lambda i,j:'hoof')
for s,x in((1,'_L'),(-1,'_R')):
    limb(front,s,x); limb(back,s,x)
    hoof(318,351,303,349,107,20,s,'FHoof'+x); hoof(521,557,503,554,53,20,s,'BHoof'+x)

# ---------- head, ears, antlers reused from the deer ----------
src=os.path.join(HERE,'..','deer','deer_mid.blend'); want=['Head','Ear_L','Ear_R','Antler_L','Antler_R']
with bpy.data.libraries.load(src) as (a,b): b.objects=want
objs={o.name.split('.')[0]:o for o in b.objects}
mats={n:Matrix.LocRotScale(o.location,o.rotation_euler,o.scale) for n,o in objs.items()}
hv=[mats['Head']@v.co for v in objs['Head'].data.vertices]
off=Vector((0,P(18,0).y-min(v.y for v in hv),P(0,343).z-min(v.z for v in hv)))
dimg=[i for i in bpy.data.images if i not in(img,pal) and i.size[0]][0]; dp=list(dimg.pixels); dw,dh=dimg.size
def cls(c,part):
    r,g,b=c[:3]
    if part.startswith('Antler'): return 'antler'
    if r<.35 and abs(r-b)<.08: return 'eye' if r<.2 else 'nose'
    if g>.55: return 'ear' if part.startswith('Ear') else 'muzzle'
    return 'face'
seen={}; eyes=[]
for n,o in objs.items():
    if n=='Head': continue
    me=o.data; uv=me.uv_layers.active.data; b0=len(V)
    V.extend(mats[n]@v.co+off for v in me.vertices); WT.extend([{'Head' if not n.startswith('Ear') else n:1}]*len(me.vertices))
    for p in me.polygons:
        u=sum((uv[i].uv for i in p.loop_indices),Vector((0,0)))/len(p.loop_indices)
        i=(int(u.y%1*dh)*dw+int(u.x%1*dw))*4; c=dp[i:i+3]; k=cls(c,n); key=(n.split('_')[0],k,tuple(round(q,2) for q in c)); seen[key]=seen.get(key,0)+1
        F.append(tuple(b0+i for i in p.vertices)); FC.append(k)
        if k=='eye': eyes.append((p.area,mats[n]@p.center+off,p.normal.copy(),[mats[n]@me.vertices[i].co+off for i in p.vertices]))
print('SEEN',seen); print('EYES',[(round(a,5),[round(q,3) for q in c],[round(q,2) for q in nn]) for a,c,nn,_ in eyes])
# head: skull with chamfered front corners, so the eyes on them read from the side AND the front
def oct_(px,t,b,h,c):  # vertical section across the head
    return [P(px,t,h-c),P(px,t+c,h),P(px,b-c,h),P(px,b,h-c),P(px,b,-(h-c)),P(px,b-c,-h),P(px,t+c,-h),P(px,t,-(h-c))]
H1=[{'Head':1}]
loft([oct_(148,281,334,33,8),oct_(136,269,341,40,7),oct_(101,269,342,40,7),oct_(72,277,342,23,5),oct_(65,302,342,22,4)],H1*5,lambda i,j:'cream' if j==3 else 'face')   # cream under the jaw, joins muzzle to throat
loft([oct_(76,301,343.5,25,4),oct_(44,304,343.5,22,5),oct_(27,322,343,18,5)],H1*3,lambda i,j:'muzzle')
loft([oct_(44,306,334,15,4),oct_(21,306,334,15.5,4),oct_(18,309,331,13,3)],H1*3,lambda i,j:'nose')
for s_ in(1,-1):
    p0,p1=P(72,292,23*s_),P(101,292,40*s_); t=(p1-p0).normalized(); up=Vector((0,0,1)); n=t.cross(up)
    if n.x*s_<0: n=-n
    def box(c,w,h,d,col):
        f=[c+n*q+t*a*w+up*b_*h for q in(-.006,d) for a,b_ in((-1,-1),(1,-1),(1,1),(-1,1))]
        add(f,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],[col]*6,[{'Head':1}]*8)
    c=p0.lerp(p1,.5); box(c,9.5*S,8*S,.005,'eye'); box(c-t*1.5*S,3.6*S,4*S,.009,'pupil')
for o in objs.values(): bpy.data.objects.remove(o)

me=bpy.data.meshes.new('Skinwalker'); me.from_pydata(V,[],F); 
uv=me.uv_layers.new(name='UVMap')
for p in me.polygons:
    for i in p.loop_indices: uv.data[i].uv=cell(FC[p.index])
me.validate(); ob=bpy.data.objects.new('Skinwalker',me); bpy.context.scene.collection.objects.link(ob)
m=bpy.data.materials.new('SkinwalkerPalette'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF'] 
bs.inputs['Roughness'].default_value=.95; bs.inputs['Specular IOR Level'].default_value=.1
t=nt.nodes.new('ShaderNodeTexImage'); t.image=pal; t.interpolation='Closest'; nt.links.new(t.outputs[0],bs.inputs[0]); me.materials.append(m)

# ---------- rig ----------
B=[('Root',None,(400,903),(400,860),0,0),('Hips','Root',(535,490),(505,385),0,0),('Spine','Hips',(505,385),(450,290),0,0),('Chest','Spine',(450,290),(310,195),0,0),
 ('Neck1','Chest',(310,195),(210,328),0,0),('Neck2','Neck1',(210,328),(145,308),0,0),('Head','Neck2',(145,308),(30,308),0,0)]
for s,x in((1,'_L'),(-1,'_R')):
    B+=[('Ear'+x,'Head',(143,278),(197,262),s*38,s*88),('Scap'+x,'Chest',(385,185),(415,236),s*40,s*76),('FUpper'+x,'Scap'+x,(415,236),(378,549),s*76,s*102),
     ('FLower'+x,'FUpper'+x,(378,549),(346,740),s*102,s*106),('FCannon'+x,'FLower'+x,(346,740),(336,872),s*106,s*107),('FHoof'+x,'FCannon'+x,(336,872),(326,903),s*107,s*107),
     ('BUpper'+x,'Hips',(535,490),(516,604),s*43,s*43),('BLower'+x,'BUpper'+x,(516,604),(567,684),s*43,s*41),('BCannon'+x,'BLower'+x,(567,684),(543,858),s*41,s*53),('BHoof'+x,'BCannon'+x,(543,858),(529,903),s*53,s*53)]
ad=bpy.data.armatures.new('SkinwalkerRig'); arm=bpy.data.objects.new('SkinwalkerRig',ad); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
for n,p,h,t,x0,x1 in B:
    e=ad.edit_bones.new(n); e.head=P(*h,x0); e.tail=P(*t,x1)
    if p: e.parent=ad.edit_bones[p]
    d=(e.tail-e.head).normalized(); e.align_roll(Vector((1,0,0)).cross(d))
bpy.ops.object.mode_set(mode='OBJECT'); ad.display_type='STICK'; arm.show_in_front=True
g={n[0]:ob.vertex_groups.new(name=n[0]) for n in B if n[0]!='Root'}
for i,w in enumerate(WT):
    for b_,v in w.items(): g[b_].add([i],v,'REPLACE')
ob.parent=arm; ob.modifiers.new('Rig','ARMATURE').object=arm
me.calc_loop_triangles(); print('STATS verts',len(me.vertices),'tris',len(me.loop_triangles),'dims',[round(d,3) for d in ob.dimensions],'bones',len(B))
for i in [i for i in bpy.data.images if i!=pal]: bpy.data.images.remove(i)
for mm in [mm for mm in bpy.data.materials if mm!=m]: bpy.data.materials.remove(mm)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
