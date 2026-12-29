# Extends Workspace.LobbyMap.LobbyPaths: north to the gate, west to the last rally squares.
# World XZ in Roblox studs. Uses the path's own 4x4 palette texture (140535001467091).
import bpy,json,math,random
import numpy as np
from scipy.spatial import Delaunay
from mathutils import Vector as V
random.seed(11); R=random.uniform; bpy.ops.wm.read_factory_settings(use_empty=True)
TOP=1.135; DIRT=[(0,3),(1,3),(2,3),(3,3)]; DARK=[(0,2),(1,2)]; STONE=[(0,1),(2,2),(3,2),(1,1)]; SIDE=[(1,1),(3,1)]; SPECK=[(0,0),(1,2)]
M={}
def tri(mesh,pts,cell):
    a,b,c=[V((-p[0],p[2],p[1])) for p in pts]
    if (b-a).cross(c-a).z<0: b,c=c,b
    m=M.setdefault(mesh,([],[],[])); i=len(m[0]); m[0].extend([a,b,c]); m[1].append((i,i+1,i+2))
    u0,v0=(cell[0]+R(.25,.6))/4,1-(cell[1]+R(.4,.75))/4
    m[2].extend([(u0+min(.08,(p.x-a.x)*.012 if abs(p.x-a.x)<6 else 0)*.5,v0+max(-.03,min(.03,(p.y-a.y)*.006))) for p in (a,b,c)])
def inside(p,poly):
    c=False; j=len(poly)-1
    for i in range(len(poly)):
        a,b=poly[i],poly[j]
        if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]: c=not c
        j=i
    return c
def dist(p,poly): 
    d=9e9
    for i in range(len(poly)):
        a,b=np.array(poly[i-1]),np.array(poly[i]); t=np.clip(np.dot(np.array(p)-a,b-a)/max(1e-9,np.dot(b-a,b-a)),0,1); d=min(d,np.linalg.norm(np.array(p)-a-t*(b-a)))
    return d
def patch(name,rim,seam,stone_ok):
    """rim: open outline with a dark edge; seam: points closing it on top of the old path (no edge)"""
    n=len(rim); area=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(rim+seam,(rim+seam)[1:]+rim[:1])); sg=1 if area>0 else -1
    inner=[]
    for i,p in enumerate(rim):
        a=np.array(rim[max(0,i-1)]); b=np.array(rim[min(n-1,i+1)]); t=(b-a)/np.linalg.norm(b-a); nn=np.array((-t[1],t[0]))*sg; inner.append(tuple(np.array(p)+nn*R(.45,.85)))
    for i in range(n-1):
        cell=random.choice(DARK) if random.random()<.72 else (3,3)
        o0,o1,i0,i1=rim[i],rim[i+1],inner[i],inner[i+1]; h=lambda p,y:(p[0],y,p[1])
        out=lambda o,q:(o[0]+(o[0]-q[0])*.18,.9,o[1]+(o[1]-q[1])*.18)
        tri(name+'_Dirt',(h(i0,TOP),h(i1,TOP),h(o1,1.10)),cell); tri(name+'_Dirt',(h(i0,TOP),h(o1,1.10),h(o0,1.10)),cell if random.random()<.7 else random.choice(DARK))
        c2=random.choice(DARK); tri(name+'_Dirt',(h(o0,1.10),h(o1,1.10),out(o1,i1)),c2); tri(name+'_Dirt',(h(o0,1.10),out(o1,i1),out(o0,i0)),c2)
    poly=inner+seam; xs=[p[0] for p in poly]; zs=[p[1] for p in poly]; pts=list(poly)
    for _ in range(6000):
        p=(R(min(xs),max(xs)),R(min(zs),max(zs)))
        if inside(p,poly) and dist(p,poly)>.9 and all((p[0]-q[0])**2+(p[1]-q[1])**2>2.1**2 for q in pts[len(poly):]): pts.append(p)
    for s in Delaunay(np.array(pts)).simplices:
        t=[pts[k] for k in s]; c=(sum(p[0] for p in t)/3,sum(p[1] for p in t)/3)
        if inside(c,poly): tri(name+'_Dirt',[(p[0],TOP,p[1]) for p in t],random.choice(DIRT))
    st=[]
    for _ in range(9000):                                   # flagstones
        r=R(.72,1.3); p=(R(min(xs),max(xs)),R(min(zs),max(zs)))
        if stone_ok(p) and inside(p,poly) and dist(p,poly)>r+.55 and all(math.dist(p,q[:2])>r+q[2]+.5 for q in st): st.append((*p,r))
    for x,z,r in st:
        k=random.choice((5,6,6,7)); a0=R(0,6.28); ang=[a0+(i+R(-.16,.16))*6.283/k for i in range(k)]; rr=[r*R(.9,1.06) for _ in ang]; cell=random.choice(STONE)
        up=[(x+math.cos(a)*q*.88,1.25,z+math.sin(a)*q*.88) for a,q in zip(ang,rr)]; lo=[(x+math.cos(a)*q,1.05,z+math.sin(a)*q) for a,q in zip(ang,rr)]
        sd=random.choice(SIDE)
        for i in range(k):
            j=(i+1)%k; tri(name+'_Stones',((x,1.25,z),up[i],up[j]),cell); tri(name+'_Stones',(up[i],lo[i],lo[j]),sd); tri(name+'_Stones',(up[i],lo[j],up[j]),sd)
    for _ in range(int((max(xs)-min(xs))*(max(zs)-min(zs))*.55)):          # specks
        p=(R(min(xs),max(xs)),R(min(zs),max(zs)))
        if inside(p,poly) and dist(p,poly)>.4 and all(math.dist(p,q[:2])>q[2]+.2 for q in st):
            s=R(.07,.15); a0=R(0,1.5); q=[(p[0]+math.cos(a0+i*1.571)*s,TOP+.012,p[1]+math.sin(a0+i*1.571)*s) for i in range(4)]; c=random.choice(SPECK); tri(name+'_Dirt',q[:3],c); tri(name+'_Dirt',(q[0],q[2],q[3]),c)
# --- north: right-hand curve off the side path, up through the gate (Z 284), round end, back down the left
END=300; w=lambda z,k:.35*math.sin(z*.21+k)+R(-.18,.18)
right=[(-118.2,232.75),(-115.6,233.15),(-113.2,233.9),(-111.2,235.3),(-109.9,237.3)]+[(-109.35+w(z,0),z) for z in np.arange(239.6,END-3,2.4)]
cap=[(-105+4.3*math.cos(a),END-3+3.4*math.sin(a)) for a in np.radians([155,125,95,62,28])]
left=[(-100.65+w(z,1.3),z) for z in np.arange(END-4.5,221,-2.4)]+[(-100.72,219)]
patch('North',right+cap+left,[(-102.5,218.4),(-104.5,219.3),(-106.4,221),(-107.6,224.5),(-109.8,227.8),(-113.5,230.4),(-116.5,231.4)],lambda p:p[1]>233.2)
# --- west: along to the far edge of the last squares (X -186)
E=-188.3; up=[(x,230.45+R(-.12,.2)) for x in np.arange(-166,E+3,-2.3)]; dn=[(x,223.25+R(-.2,.12)) for x in np.arange(E+3,-165,2.3)]
cap=[(E+2.4-2.4*math.cos(a),226.85+3.3*math.sin(a)) for a in np.radians([58,28,0,-28,-58])]
patch('West',up+cap+dn,[(-164.6,224.6),(-165.4,226.3),(-164.4,228),(-165.2,229.4)],lambda p:p[0]<-173.4)
I={}
for n,(v,f,u) in M.items():
    me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',[x for p in u for x in p]); o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); o.select_set(True)
    lo=[min(p[k] for p in v) for k in range(3)]; hi=[max(p[k] for p in v) for k in range(3)]; I[n]=dict(c=[round(-(lo[0]+hi[0])/2,4),round((lo[2]+hi[2])/2,4),round((lo[1]+hi[1])/2,4)],s=[round(b-a,3) for a,b in zip(lo,hi)],tris=len(f))
print('T',json.dumps(I)); bpy.ops.wm.save_as_mainfile(filepath='/tmp/l/out/path_extension.blend'); bpy.ops.export_scene.gltf(filepath='/tmp/l/out/path_extension.glb',use_selection=True)
