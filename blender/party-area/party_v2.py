# Party area: map shelter (Kiosk), forest gate (Gate) and rally lamp (Lamp). Units: studs. x = right, y = towards the forest, z = up, seen from the plaza. Origin of each model = ground centre.
import bpy,bmesh,math,json,os,random,sys
from mathutils import Vector as V,Matrix as M
from PIL import Image
OUT=os.environ.get('LAND_OUT','/tmp/l/out'); bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(4)
#          kind, colour (sRGB)
COL=dict(cedar=('wood',(78,47,34)),cedar2=('wood',(66,40,29)),dark=('wood',(72,38,24)),birch=('wood',(186,150,102)),birch2=('wood',(150,116,76)),slate=('stone',(54,57,70)),slate2=('stone',(46,49,60)),roof=('metal',(28,58,58)),rib=('metal',(33,66,65)),roofd=('metal',(44,40,40)),green=('paint',(22,50,42)),green2=('paint',(18,42,36)),cream=('paint',(206,186,146)),brass=('metal',(140,98,44)),iron=('metal',(34,33,37)),g1=('land',(98,118,58)),g2=('land',(70,100,52)),g3=('land',(42,78,48)),g4=('land',(32,60,42)),snow=('land',(206,202,192)),water=('land',(74,122,146)),orange=('paint',(178,88,36)),white=('paint',(255,255,255)),glow=('glow',(230,112,28)))
K=list(COL); MATS={}
def lin(c): return tuple(((v/255+.055)/1.055)**2.4 if v>10 else v/255/12.92 for v in c)+(1,)
def material(k):
    kind,c=COL[k]; m=bpy.data.materials.new(k); m.use_nodes=True; T=m.node_tree; N=T.nodes; N.clear(); L=T.links
    out=N.new('ShaderNodeOutputMaterial'); em=N.new('ShaderNodeEmission'); L.new(em.outputs[0],out.inputs[0])
    at=N.new('ShaderNodeAttribute'); at.attribute_name='loc'; ed=N.new('ShaderNodeAttribute'); ed.attribute_name='edge'
    def noise(scale,detail,vec): 
        mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=vec; L.new(at.outputs['Vector'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; L.new(mp.outputs[0],n.inputs['Vector']); return n.outputs[0]
    def math_(op,a,b_): 
        n=N.new('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b_)):
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    def ramp(v,lo,hi,a,b_): n=N.new('ShaderNodeMapRange'); L.new(v,n.inputs[0]); [setattr(n.inputs[i+1],'default_value',x) for i,x in enumerate((lo,hi,a,b_))]; return n.outputs[0]
    f=1.0
    if kind=='wood':
        f=math_('MULTIPLY',ramp(noise(1,3,(.10,2.6,2.6)),.32,.68,.70,1.26),ramp(noise(1,2,(.16,7,7)),.38,.52,.80,1.06)); f=math_('MULTIPLY',f,ramp(noise(.35,1,(1,1,1)),.3,.7,.9,1.1))
    elif kind=='stone': f=math_('MULTIPLY',ramp(noise(.9,4,(1,1,1)),.3,.7,.76,1.26),ramp(noise(5,2,(1,1,1)),.3,.7,.92,1.08))
    elif kind=='metal': f=ramp(noise(.5,3,(.4,1.5,1.5)),.3,.7,.86,1.14)
    elif kind=='paint': f=ramp(noise(1,3,(.2,3,3)),.3,.7,.88,1.12)
    elif kind=='land': f=ramp(noise(1.3,3,(1,1,1)),.3,.7,.86,1.14)
    f=math_('MULTIPLY',f,ramp(ed.outputs['Fac'],0,1,1,1.28))
    ao=N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=2.2; ao.samples=8; f=math_('MULTIPLY',f,ramp(ao.outputs['AO'],.1,1,.42,1.05))
    v=N.new('ShaderNodeVectorMath'); v.operation='SCALE'; v.inputs[0].default_value=lin(c)[:3]
    if isinstance(f,float): v.inputs['Scale'].default_value=f
    else: L.new(f,v.inputs['Scale'])
    L.new(v.outputs[0],em.inputs[0]); 
    if kind=='glow': em.inputs[0].default_value=lin((255,150,60)); L.remove(em.inputs[0].links[0]); em.inputs[1].default_value=1.4
    return m
P={}                      # part name -> list of (verts, faces, colours, edge flags)
cur='x'
def add(bm,color,X=None):
    ext=[(max(v.co[k] for v in bm.verts)-min(v.co[k] for v in bm.verts),k) for k in range(3)]; od=[k for _,k in sorted(ext,reverse=True)]; of=[random.uniform(0,90) for _ in range(3)]
    loc=[tuple(v.co[od[i]]+of[i] for i in range(3)) for v in bm.verts]
    if X: bmesh.ops.transform(bm,matrix=X,verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); lay=bm.faces.layers.int.get('e')
    P.setdefault(cur,[]).append(([v.co.copy() for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],[(color(f) if callable(color) else color) for f in bm.faces],[f[lay] if lay else 0 for f in bm.faces],loc)); bm.free()
def solid(vs,fs,color,bev=0,X=None):
    bm=bmesh.new(); q=[bm.verts.new(v) for v in vs]; [bm.faces.new([q[i] for i in f]) for f in fs]; bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.verts.index_update()
    if bev:
        lay=bm.faces.layers.int.new('e'); r=bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=1,affect='EDGES',profile=.5,clamp_overlap=True)
        for f in r['faces']: f[lay]=1
        bm.verts.index_update()
    add(bm,color,X)
BF=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
def box(c,s,color,bev=.07,X=None,taper=1):       # taper: size of the top compared with the bottom
    x,y,z=[v/2 for v in s]; T=taper; vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x*T,-y*T,z),(x*T,-y*T,z),(x*T,y*T,z),(-x*T,y*T,z)]
    solid(vs,BF,color,bev,M.Translation(V(c))@(X or M.Identity(4)))
def beam(a,b_,w,h,color,bev=.07,up=V((0,0,1))):          # box from a to b
    a,b_=V(a),V(b_); d=(b_-a); L=d.length; d.normalize(); s=d.cross(up)
    if s.length<.01: s=d.cross(V((0,1,0)))
    s.normalize(); u=s.cross(d); X=M((( s.x,d.x,u.x,0),(s.y,d.y,u.y,0),(s.z,d.z,u.z,0),(0,0,0,1))); box((a+b_)/2,(w,L,h),color,bev,X)
def ngon(n,r0,r1,z0,z1,color,c=(0,0,0),bev=0,ph=0,X=None):
    A=[(math.cos(ph+6.28319*i/n)*r0,math.sin(ph+6.28319*i/n)*r0,z0) for i in range(n)]; B=[(math.cos(ph+6.28319*i/n)*r1,math.sin(ph+6.28319*i/n)*r1,z1) for i in range(n)]
    X=M.Translation(V(c))@(X or M.Identity(4))
    if r1<.001: solid(A+[(0,0,z1)],[tuple(range(n))[::-1]]+[(i,(i+1)%n,n) for i in range(n)],color,bev,X)
    else: solid(A+B,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],color,bev,X)
def slab(poly,th,color,X=None,bev=0):              # flat outline (x,y) given a thickness, local z up
    n=len(poly); solid([(x,y,0) for x,y in poly]+[(x,y,th) for x,y in poly],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],color,bev,X)
def plate(q,th,color,bev=0):                # thick panel from 3 or 4 corner points
    q=[V(p) for p in q]; n=(q[1]-q[0]).cross(q[2]-q[0]).normalized(); n=n if n.z>0 or abs(n.z)<1e-6 else -n; m=len(q); solid([tuple(p) for p in q]+[tuple(p-n*th) for p in q],[tuple(range(m)),tuple(range(m,2*m))[::-1]]+[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(m)],color,bev); return n
def ribs(a0,a1,b0,b1,n,up,color='rib',w=.24,h=.22,skip=lambda t:False):          # standing seams from edge a0-a1 (eave) to b0-b1 (ridge)
    a0,a1,b0,b1=map(V,(a0,a1,b0,b1))
    for i in range(n):
        t=(i+.5)/n
        if skip(t): continue
        p,q=a0.lerp(a1,t),b0.lerp(b1,t); beam(p+up*h*.3,q+up*h*.3,w,h,color,.04,up)
def lantern(c,s,glow,metal='iron',hook=True):         # hexagon-like caged lantern, s = scale
    global cur; keep=cur; x,y,z=c; ph=math.pi/4
    ngon(4,.95*s,.95*s,-.0,.22*s,metal,(x,y,z),.03*s,ph); ngon(4,.8*s,1.05*s,2.0*s,2.2*s,metal,(x,y,z),0,ph); ngon(4,1.12*s,.42*s,2.2*s,2.65*s,metal,(x,y,z),.03*s,ph); ngon(4,.2*s,.2*s,2.65*s,3.35*s,metal,(x,y,z),0)
    for a in range(4): q=ph+a*math.pi/2; box((x+math.cos(q)*.78*s,y+math.sin(q)*.78*s,z+1.1*s),(.17*s,.17*s,1.9*s),metal,0)
    for a in range(4): q=a*math.pi/2; box((x+math.cos(q)*.55*s,y+math.sin(q)*.55*s,z+1.1*s),(.09*s,.09*s,1.85*s),metal,0)
    cur=glow; ngon(4,.72*s,.72*s,.2*s,2.02*s,'glow',(x,y,z),0,ph); cur=keep
def star(c,r,X,tips,th=.35,w=.17):       # four-point compass star, raised in the middle
    for k in range(4):
        a=math.pi/2-k*math.pi/2; t=(math.cos(a)*r,math.sin(a)*r,0); l=(math.cos(a+.785)*r*w*1.35,math.sin(a+.785)*r*w*1.35,0); q=(math.cos(a-.785)*r*w*1.35,math.sin(a-.785)*r*w*1.35,0); o=(0,0,0); m=(0,0,th)
        solid([o,l,t,q,m],[(0,1,2,3)[::-1],(1,2,4)[::-1],(2,3,4)[::-1],(0,1,4),(3,0,4)],tips[k],0,M.Translation(V(c))@X)
FR=M.Rotation(math.pi/2,4,'X')        # local x,y,z -> x, up, towards the plaza
# ------------------------------------------------ GATE
cur='Gate_Frame'
for sx in (-1,1):
    X=sx*10
    for z,h,w in ((.75,1.5,5.0),(2.2,1.4,4.7)):           # two courses of stone blocks
        for qx,qy in ((-1,-1),(1,-1),(1,1),(-1,1)): box((X+qx*w/4+(0 if z<1 else 0),qy*w/4,z),(w/2-.05,w/2-.05,h),'slate' if (qx*qy>0)==(z<1) else 'slate2',.09)
    box((X,0,3.05),(5.2,5.2,.4),'slate',.09)
    box((X,0,3.8),(3.4,3.4,1.1),'cedar',.08); box((X,0,9.0),(2.5,2.5,9.8),'cedar',.07); box((X,0,12.75),(3.1,3.1,.7),'cedar',.07)
    beam((X-sx*1.0,0,9.9),(X-sx*4.5,0,13.4),.8,.8,'cedar2',.08); beam((X,-1.0,10.9),(X,-3.9,13.8),.75,.75,'cedar2',.08); beam((X,1.0,10.9),(X,3.9,13.8),.75,.75,'cedar2',.08)
    box((X,0,14.3),(1.5,10.6,1.0),'cedar2',.08)
    box((X,-1.32,9.2),(.6,.2,1.6),'iron',.03); beam((X,-1.2,9.75),(X,-2.35,9.75),.2,.2,'iron',0); beam((X,-1.3,8.9),(X,-2.1,9.7),.14,.14,'iron',0)
    lantern((X,-2.3,7.05),.8,'Gate_Glow'); 
for y in (-1.15,1.15): box((0,y,13.9),(25,.95,1.5),'cedar',.08)
for y in (-5.7,5.7): box((0,y,15.1),(30.2,.6,1.0),'cedar',.08)
for sx in (-1,1): box((sx*14.8,0,15.1),(.6,11.4,1.0),'cedar',.08)
for i in range(9):
    x=-12+i*3
    if abs(abs(x)-10)>1.2: box((x,0,14.6),(.9,10.8,.7),'cedar2',.05)
box((0,-6.2,14.75),(16.2,.7,1.1),'cedar',.08)
cur='Gate_Roof'; E=15.55; RZ=20.8; YD=6.5; XR=15.4
for sy in (-1,1):
    n=plate([(-XR,sy*YD,E),(XR,sy*YD,E),(XR,0,RZ),(-XR,0,RZ)],.42,'roof',.05); ribs((-XR,sy*YD,E),(XR,sy*YD,E),(-XR,0,RZ),(XR,0,RZ),16,n,skip=lambda t:sy<0 and abs(t-.5)<.235)
    box((0,sy*(YD+.02),E-.12),(2*XR+.1,.34,.6),'roofd',.05)
    for sx in (-1,1): beam((sx*XR,sy*YD,E+.02),(sx*XR,0,RZ+.02),.5,.62,'rib',.05)
box((0,0,RZ+.08),(2*XR+.4,.8,.42),'rib',.06)
for sx in (-1,1): solid([(sx*14.5,-5.9,E-.1),(sx*14.5,5.9,E-.1),(sx*14.5,0,RZ-.5),(sx*14.1,-5.9,E-.1),(sx*14.1,5.9,E-.1),(sx*14.1,0,RZ-.5)],[(0,1,2),(3,4,5)[::-1],(0,1,4,3),(1,2,5,4),(2,0,3,5)],'green')
F=-7.6; A=(0,F,23.4); 
for sx in (-1,1):          # front gable, its ridge drops back onto the main ridge
    n=plate([(sx*8.3,F,E+.15),(0,F,23.4),(0,.2,RZ+.15),(sx*8.3,.2,E+.15)],.42,'roof',.05)
    for t in (.2,.42,.64,.86):
        a=V((sx*8.3,F,E+.15)).lerp(V((0,F,23.4)),t); b_=V((sx*8.3,.2,E+.15)).lerp(V((0,.2,RZ+.15)),t); 
        beam(V((a.x,F+.1,a.z))+n*.07,V((b_.x,-.1,b_.z))+n*.07,.24,.22,'rib',.04,n)
    beam((sx*8.35,F-.05,E+.12),(0,F-.05,23.42),.55,.7,'roofd',.05)
beam((0,F-.1,23.5),(0,.2,RZ+.3),.7,.4,'rib',.05)
cur='Gate_Frame'
solid([(-7.2,F+1.0,E-.3),(7.2,F+1.0,E-.3),(0,F+1.0,22.4),(-7.2,F+1.5,E-.3),(7.2,F+1.5,E-.3),(0,F+1.5,22.4)],[(0,1,2),(3,4,5)[::-1],(0,1,4,3),(1,2,5,4),(2,0,3,5)],'green')
for i in range(-5,6): 
    zt=22.0-abs(i*1.2)*.98; box((i*1.2+.0,F+.98,(E+zt)/2-.2),(.1,.12,zt-E+.2),'roofd',0)
for sx in (-1,1): beam((sx*7.7,F+.55,E-.15),(sx*.0,F+.55,22.55),.75,.85,'cedar',.06); box((sx*6.9,F+.75,E-.75),(.9,1.1,1.0),'cedar',.06)
box((0,F+.53,22.2),(1.3,1.05,1.0),'cedar',.08); cur='Gate_Roof'; box((0,F-.06,23.25),(.8,.75,.8),'roofd',.06)
cur='Gate_Compass'; C=(0,F+.62,17.9); n=20
rv=[];rf=[];n=24
for i in range(n):
    q=2*math.pi*i/n
    for rr,yy in ((2.22,-.14),(2.46,-.14),(2.46,.14),(2.22,.14)): rv.append((math.cos(q)*rr,C[1]+yy,C[2]+math.sin(q)*rr))
    j=(i+1)%n
    for k in range(4): rf.append((4*i+k,4*i+(k+1)%4,4*j+(k+1)%4,4*j+k))
solid(rv,rf,'brass')
star((0,F+.55,C[2]),2.75,FR,['orange','cream','cream','cream'],.4,.15); ngon(8,.36,.26,0,.5,'brass',(0,F+.5,C[2]),.03,0,FR)
# ------------------------------------------------ MAP SHELTER
cur='Map_Frame'; PX,PY=6.0,4.5
for sx in (-1,1):
    for sy in (-1,1):
        x,y=sx*PX,sy*PY; box((x,y,.7),(2.1,2.1,1.4),'slate',.09); box((x,y,1.75),(1.7,1.7,.7),'cedar',.06); box((x,y,6.0),(1.2,1.2,8.0),'cedar',.05)
        beam((x-sx*.6,y,7.7),(x-sx*2.6,y,9.7),.6,.6,'cedar2',.06); beam((x,y-sy*.6,7.7),(x,y-sy*2.4,9.6),.6,.6,'cedar2',.06)
        box((x-sx*0,y+sy*.55,9.75),(.8,1.6,.75),'cedar2',.06); box((x+sx*.9,y,9.75),(1.0,.8,.75),'cedar2',.06)
for sy in (-1,1): box((0,sy*PY,9.75),(13.4,.9,.9),'cedar2',.07)
for sx in (-1,1): box((sx*PX,0,9.75),(.9,9.4,.9),'cedar2',.07)
box((0,PY,7.6),(11.4,.55,.8),'cedar2',.06); box((0,PY,1.7),(10.8,.6,1.0),'green',.06); box((0,0,10.1),(13,9.6,.3),'cedar2',0)
HX,HY=8.4,6.9
for sy in (-1,1): box((0,sy*(HY-.35),10.65),(2*HX-.1,.6,1.0),'cedar',.08)
for sx in (-1,1): box((sx*(HX-.35),0,10.65),(.58,2*HY-1.35,.98),'cedar',.08)
cur='Map_Roof'; E=11.1; T=15.2; RX=2.2; HX+=.35; HY+=.35
e=[(-HX,-HY,E),(HX,-HY,E),(HX,HY,E),(-HX,HY,E)]; tl,tr=(-RX,0,T),(RX,0,T)
SK=lambda t:abs(t-.5)<.29
for q,ed,rd,m,sk in (([e[0],e[1],tr,tl],(e[0],e[1]),(tl,tr),9,SK),([e[2],e[3],tl,tr],(e[2],e[3]),(tr,tl),9,lambda t:False),([e[1],e[2],tr],(e[1],e[2]),(tr,tr),6,lambda t:False),([e[3],e[0],tl],(e[3],e[0]),(tl,tl),6,lambda t:False)):
    n=plate(q,.4,'roof',.05)
    a0,a1,b0,b1=map(V,(*ed,*rd))
    for i in range(m):         # seams run straight up the slope and stop at the hip
        t=(i+.5)/m
        if sk(t): continue
        p=a0.lerp(a1,t); up=((b0+b1)/2-(a0+a1)/2); al=(a1-a0).normalized(); s=(p-(a0+a1)/2).dot(al); half=(a1-a0).length/2; rh=(b1-b0).length/2; k=1 if abs(s)<=rh else (half-abs(s))/(half-rh); beam(p+n*.06,p+up*max(.08,k*.97)+n*.06,.22,.2,'rib',.03,n)
for a,b_ in ((e[0],tl),(e[1],tr),(e[2],tr),(e[3],tl),(tl,tr)): beam(V(a)+V((0,0,.12)),V(b_)+V((0,0,.12)),.5,.36,'rib',.05)
for a,b_ in zip(e,e[1:]+e[:1]): beam(V(a)-V((0,0,.12)),V(b_)-V((0,0,.12)),.34,.55,'roofd',.04)
Y0=-HY-.45; GW,GA=4.9,15.1                          # front gable, same shape as the gate and the gun shop
for sx in (-1,1):
    n=plate([(sx*GW,Y0,E+.05),(0,Y0,GA),(0,-.3,T+.1),(sx*GW,-2.6,E+.05)],.35,'roof',.04)
    for t in (.25,.55,.85): a=V((sx*GW,Y0,E+.05)).lerp(V((0,Y0,GA)),t); b_=V((sx*GW,-2.6,E+.05)).lerp(V((0,-.3,T+.1)),t); beam(a+n*.05+V((0,.1,0)),b_+n*.05,.2,.18,'rib',.03,n)
    beam((sx*(GW+.05),Y0-.03,E+.02),(0,Y0-.03,GA+.02),.4,.5,'roofd',.04)
beam((0,Y0-.05,GA+.08),(0,-.3,T+.2),.5,.3,'rib',.04); box((0,Y0-.04,GA-.05),(.6,.55,.6),'roofd',.04)
cur='Map_Sign'
solid([(-4.3,Y0+.7,E-.2),(4.3,Y0+.7,E-.2),(0,Y0+.7,14.4),(-4.3,Y0+1.1,E-.2),(4.3,Y0+1.1,E-.2),(0,Y0+1.1,14.4)],[(0,1,2),(3,4,5)[::-1],(0,1,4,3),(1,2,5,4),(2,0,3,5)],'green')
for i in range(-3,4): zt=14.2-abs(i*1.1)*.81; box((i*1.1,Y0+.69,(E+zt)/2-.1),(.07,.08,zt-E+.1),'green2',0)
for sx in (-1,1): beam((sx*4.5,Y0+.4,E-.1),(0,Y0+.4,14.5),.6,.65,'cedar',.05)
box((0,Y0+.45,E-.05),(9.4,.7,.7),'cedar',.05); box((0,Y0+.42,14.3),(.9,.75,.7),'cedar',.05)
W=[-1.65,-.75,.15,1.05]; ZB=[0,-.16,0,-.16]; DP=[0,.16,0,.16]
for i in range(3):              # folded map
    a,b_=W[i],W[i+1]; ya,yb=Y0+.5-DP[i],Y0+.5-DP[i+1]; l0,l1=ZB[i],ZB[i+1]; zz=11.65; hh=1.35
    solid([(a,ya,zz+l0),(b_,yb,zz+l1),(b_,Y0+.75,zz+l1),(a,Y0+.75,zz+l0),(a,ya,zz+hh+l0),(b_,yb,zz+hh+l1),(b_,Y0+.75,zz+hh+l1),(a,Y0+.75,zz+hh+l0)],BF,'cream' if i!=1 else 'birch',.02)
p_,q_=.15,.48; slab([(-q_,-p_),(-p_,-p_),(-p_,-q_),(p_,-q_),(p_,-p_),(q_,-p_),(q_,p_),(p_,p_),(p_,q_),(-p_,q_),(-p_,p_),(-q_,p_)],.35,'brass',M.Translation(V((1.3,Y0+.42,11.95)))@FR,.02)
# hanging lamp + strip lights
cur='Map_Frame'; L=(0,-.6,8.75)
box((0,-.6,9.75),(2.2,1.6,.5),'cedar2',.05); box((0,-.6,9.4),(3.5,2.4,.3),'cedar',.05); box((0,-.6,8.05),(3.3,2.2,.3),'cedar',.05)
for x in (-1.45,-.5,.5,1.45):
    for y in (-1,1): box((x,-.6+y*.92,8.72),(.2,.2,1.1),'cedar',0)
cur='Map_Glow'; box((0,-.6,8.72),(2.9,1.75,1.1),'glow',0)
for x in (-3.0,3.0):
    for y in (-1,1): box((x,y*(HY-1.0),10.08),(2.6,.22,.14),'glow',0)
for x in (-1,1): box((x*(HX-1.0),0,10.08),(.22,2.6,.14),'glow',0)
# table
cur='Map_Table'; ang=math.radians(38); BX=M.Translation(V((0,-.35,4.75)))@M.Rotation(ang,4,'X'); bw,bh=9.3,5.9
box((0,0,-.3),(bw,bh,.5),'birch2',.07,BX)
for sy in (-1,1): 
    X=BX@M.Translation(V((0,sy*(bh/2-.25),.1))); box((0,0,0),(bw,.5,.65),'birch',.07,X)
for sx in (-1,1):
    X=BX@M.Translation(V((sx*(bw/2-.25),0,.1))); box((0,0,0),(.5,bh-.9,.65),'birch',.07,X)
def B(*a): return BX@V(a)
for sx in (-1,1): box((sx*3.3,-1.9,1.35),(.85,.85,2.7),'birch',.08); box((sx*3.3,1.5,2.6),(.8,.8,5.2),'birch2',.08); box((sx*3.3,-.2,2.35),(.7,3.0,.6),'birch2',.05)
# relief map, drawn flat in (u,v) and tilted with the board
Q=lambda x,y,z:BX@M.Translation(V((x,y,z)))
cur='Map_Relief'; slab([(-4.2,-2.5),(4.2,-2.5),(4.2,2.5),(-4.2,2.5)],.14,'g1',Q(0,0,-.05))
for p,c in (([(-4.1,.2),(-3.2,1.9),(-1.6,2.3),(.1,1.6),(.2,.4),(-1.2,-.5),(-3.1,-.6)],'g2'),([(.3,.9),(1.4,2.2),(3.8,2.4),(4.1,1.2),(3.6,.2),(1.6,0)],'g2'),([(-3.9,-2.3),(-3.6,-1.0),(-2.0,-.8),(-1.2,-1.6),(-1.6,-2.4)],'g2'),([(1.0,-2.4),(1.3,-1.1),(2.4,-.9),(4.0,-1.2),(4.1,-2.4)],'g2')): slab(p,.07,c,Q(0,0,.09))
def strip(pts,w,h,c):
    for a,b_ in zip(pts,pts[1:]):
        d=(V(b_)-V(a)).normalized(); a2=V(a)-d*w*.22; b2=V(b_)+d*w*.22; n=V((-d.y,d.x))*w/2; slab([tuple(a2-n),tuple(b2-n),tuple(b2+n),tuple(a2+n)],h,c,Q(0,0,.09))
strip([(-1.15,-2.45),(-.7,-1.9),(-.75,-1.5)],.34,.09,'water'); strip([(2.35,1.2),(2.2,.4),(2.45,-.3)],.22,.09,'water')
slab([(1.5,1.35),(1.9,1.9),(2.8,2.0),(3.4,1.6),(3.2,1.1),(2.3,.95)],.11,'water',Q(0,0,.09)); slab([(1.35,-.75),(1.6,-.2),(2.3,-.3),(2.9,-.05),(3.5,-.5),(3.2,-1.15),(2.1,-1.35)],.11,'water',Q(0,0,.09))
strip([(-1.5,-2.45),(-1.0,-1.7),(-.9,-1.0),(-.2,-.55),(.7,-.2),(1.0,.5),(1.15,1.3),(1.6,2.15)],.27,.16,'orange')
for x,y,r_,h,c in ((-2.45,.95,1.35,1.25,'g3'),(-3.35,.55,.85,.7,'g2'),(-1.45,.6,.95,.7,'g3'),(.1,1.55,.7,.4,'g3'),(-3.0,-1.55,.8,.5,'g3'),(-2.0,-1.75,.6,.4,'g3')): ngon(6,r_,0,.05,h,c,(0,0,0),0,.3+x,Q(x,y,.08))
for x,y,r_,z0,h in ((-2.45,.95,.64,.74,1.36),(-3.35,.55,.4,.44,.84),(-1.45,.6,.4,.46,.84)): ngon(6,r_,0,z0,h,'snow',(0,0,0),0,.3+x,Q(x,y,.08))
for x,y,s in ((-3.4,-1.2,1),(-2.6,-1.25,1.2),(-2.2,-1.75,1),(-3.1,-1.9,.9),(-.1,-1.4,1),(.5,-1.0,.8),(.4,-1.8,.9),(3.7,-1.9,1),(3.3,.35,.8),(3.8,.55,.9),(.3,.5,.9),(-.3,.9,.8),(.6,1.0,.7),(1.9,-1.9,.8)): ngon(5,.36*s,0,.05,.8*s,'g4' if s>.85 else 'g3',(0,0,0),0,x,Q(x,y,.08))
# ------------------------------------------------ RALLY LAMP
cur='Lamp_Post'
box((0,0,.3),(1.5,1.5,.6),'slate',.08); box((0,0,.8),(1.1,1.1,.4),'cedar',.05); box((0,0,2.1),(.74,.74,2.4),'cedar',.05); box((0,0,3.35),(1.05,1.05,.25),'cedar',.04)
lantern((0,0,3.47),.62,'Lamp_Glow')
cur='Lamp_Flag'; box((.45,0,2.4),(.12,.14,1.45),'white',.02); solid([(.48,-.05,3.0),(.48,-.05,1.8),(2.2,-.05,2.4),(.48,.05,3.0),(.48,.05,1.8),(2.2,.05,2.4)],[(0,1,2),(5,4,3),(0,1,4,3),(1,2,5,4),(2,0,3,5)],'white',.03)
# ------------------------------------------------ meshes
INFO={}; ONLY=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else None
for k in K: MATS[k]=material(k)
GROUP={'Gate_Frame':'GateFrame','Gate_Roof':'GateRoof','Gate_Compass':'Small','Map_Frame':'MapFrame','Map_Roof':'MapRoof','Map_Sign':'Small','Map_Table':'Table','Map_Relief':'Table','Lamp_Post':'Small'}
for name,L in P.items():
    vs=[];fs=[];cs=[];es=[];ls=[]
    for v,f,c,e_,l in L: o=len(vs); vs+=v; fs+=[[i+o for i in q] for q in f]; cs+=c; es+=e_; ls+=l
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); us=sorted(set(cs))
    for u in us: me.materials.append(MATS[u])
    for p,c in zip(me.polygons,cs): p.material_index=us.index(c)
    at=me.attributes.new('loc','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',[x for l in ls for x in l]); at=me.attributes.new('edge','FLOAT','FACE'); at.data.foreach_set('value',[float(e) for e in es])
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); me.uv_layers.new(name='UVMap')
    lo=[min(v[k] for v in vs) for k in range(3)]; hi=[max(v[k] for v in vs) for k in range(3)]; c=[(a+b_)/2 for a,b_ in zip(lo,hi)]
    INFO[name]=dict(center=[round(-c[0],4),round(c[2],4),round(c[1],4)],size=[round(b_-a,2) for a,b_ in zip(lo,hi)],tris=sum(len(p.vertices)-2 for p in me.polygons))
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=False; sc.view_settings.view_transform='Standard'; sc.render.bake.margin=6
def pick(obs):
    for o in bpy.context.view_layer.objects: o.select_set(o in obs)
    bpy.context.view_layer.objects.active=obs[0]
for g in sorted(set(GROUP.values())):          # every group gets its own unwrapped sheet
    obs=[bpy.data.objects[n] for n,q in GROUP.items() if q==g]; pick(obs); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.003,area_weight=0,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    if ONLY==g:
        im=bpy.data.images.new(g,1024,1024); used=set(m for o in obs for m in o.data.materials)
        for m in used: n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im; m.node_tree.nodes.active=n
        pre=g[:3]          # only neighbours of the same model may darken it
        for o in sc.collection.objects: o.hide_render=not (o.name.split('_')[0] in {x.name.split('_')[0] for x in obs}) or (g=='Small' and o not in obs)
        bpy.context.view_layer.update(); pick(obs); bpy.context.view_layer.update(); print('T sel',[(o.name,o.hide_render) for o in bpy.context.selected_objects],bpy.context.view_layer.objects.active); bpy.ops.object.bake(type='EMIT'); im.filepath_raw=OUT+f'/party_{g}.png'; im.file_format='PNG'; im.save(); print('T baked',g); sys.exit()
if ONLY=='final':
    for g in sorted(set(GROUP.values())):
        m=bpy.data.materials.new('P'+g); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0; t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(OUT+f'/party_{g}.png'); t.image.pack(); m.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
        for n,q in GROUP.items():
            if q==g: me=bpy.data.objects[n].data; me.materials.clear(); me.materials.append(m); [setattr(p,'material_index',0) for p in me.polygons]
    print('T',json.dumps(INFO)); json.dump(INFO,open(OUT+'/party.json','w')); bpy.ops.wm.save_as_mainfile(filepath=OUT+'/party_area_v2.blend')
    for o in sc.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT+'/party_area_v2.glb',use_selection=True,export_attributes=False)
import sys; sys.path.insert(0,'/tmp/k'); import shot
shot.DIST=90; shot.setup(24); cam=bpy.context.scene.camera
def only(pre):
    for o in bpy.context.scene.objects:
        if o.type=='MESH': o.hide_render=not o.name.startswith(pre)
def persp(n,loc,at,lens,res):
    cam.data.type='PERSP'; cam.data.lens=lens; cam.location=loc; cam.rotation_euler=(V(at)-V(loc)).to_track_quat('-Z','Y').to_euler(); sc=bpy.context.scene; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.filepath=n; bpy.ops.render.render(write_still=True)
R=(950,535)
only('Map'); persp('/tmp/l/p0.png',(-8,-31,8.5),(0,0,7.6),34,R); persp('/tmp/l/p2.png',(-12,29,9),(0,0,7.6),34,R)
only('Gate'); persp('/tmp/l/p1.png',(0,-46,9),(0,0,11.7),32,R); persp('/tmp/l/p3.png',(-16,36,9),(0,0,11),32,R)
only('Lamp'); persp('/tmp/l/p4.png',(-1.5,-9,3.4),(.5,0,3),35,(600,1070))
