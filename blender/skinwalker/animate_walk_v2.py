# Uncanny stalk walk, in place, 120 frames @30fps (2 strides, loops). Body lurches, legs reach and hang,
# the head stays locked in space and snaps to a tilt once per loop.
# Run: blender -b skinwalker_v2.blend --python animate_walk_v2.py
import bpy, math
from mathutils import Vector, Matrix, Quaternion
S=.00284
arm=bpy.data.objects['SkinwalkerRig']; sc=bpy.context.scene
FPS,CYC,LOOPS=30,60,2; TOT=CYC*LOOPS
STRIDE=1.15; DUTY=.68                     # units travelled per cycle; share of the cycle a foot is down
sc.render.fps=FPS; sc.frame_start=1; sc.frame_end=TOT
bones=arm.data.bones; REST={b.name:b.matrix_local.copy() for b in bones}
order=[]
def walk(b): order.append(b.name); [walk(c) for c in b.children]
walk(bones['Root'])
X=Vector((1,0,0)); tau=math.tau
def smooth(t): t=min(1,max(0,t)); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
def keyed(t,ks):
    for (a,x),(b,y) in zip(ks,ks[1:]):
        if a<=t<=b: return lerp(x,y,smooth((t-a)/(b-a)))
    return ks[-1][1]
def rot(ax,deg): return Matrix.Rotation(math.radians(deg),4,ax)
def about(p,m): return Matrix.Translation(p)@m@Matrix.Translation(-p)
def aim(name,head,d,hinge):     # bone matrix: Y along d, X on the hinge, same handedness as rest
    y=d.normalized(); rx=REST[name].to_3x3().col[0]; h=hinge if rx.x>0 else -hinge
    x=(h-y*h.dot(y)).normalized(); z=x.cross(y)
    return Matrix.Translation(head)@Matrix((x,y,z)).transposed().to_4x4()
# phase each foot lands: hind-L, front-L, hind-R, front-R (lateral walk)
LAND={'B_L':0,'F_L':.22,'B_R':.5,'F_R':.74}
maxreach={}
def foot(key,ph,t):
    """-> (forward offset, lift, hoof pitch, cannon pitch, tremble)"""
    front=key[0]=='F'; p=(ph-LAND[key])%1
    a=-STRIDE*DUTY/2
    if p<DUTY:
        q=p/DUTY; y=a+STRIDE*p; roll=smooth((q-.8)/.2)
        return y,0,roll*(22 if front else 30),0,0
    s=(p-DUTY)/(1-DUTY)
    limp=key=='F_R'
    if front:   # snatched off the ground, reaches too far, hangs there feeling the air, then stabs down
        y=-a+(2*a)*keyed(s,[(0,0),(.12,.02),(.55,1.10),(.82,1.12),(1,1)])
        z=keyed(s,[(0,0),(.32,.30 if limp else .25),(.80,.24 if limp else .19),(1,0)])
        hoof=keyed(s,[(0,22),(.25,75),(.58,20),(.82,-14),(1,0)])
        can=keyed(s,[(0,0),(.28,52),(.62,8),(.82,-6),(1,0)])
        tr=math.sin(s*tau*5)*.012*keyed(s,[(0,0),(.55,0),(.65,1),(.78,1),(.86,0),(1,0)])*(1.6 if limp else 1)
        return y,z,hoof,can,tr
    y=-a+(2*a)*keyed(s,[(0,0),(.1,.02),(.72,1.04),(1,1)])
    return y,keyed(s,[(0,0),(.4,.17),(.75,.11),(1,0)]),keyed(s,[(0,30),(.35,55),(.8,-6),(1,0)]),keyed(s,[(0,0),(.4,14),(1,0)]),0
def pose(f):
    t=f/CYC; ph=t%1; loop=(f%TOT)/TOT; M={}
    w=tau*ph
    # hips: low, swaying over the loaded hind leg, dropping just after each landing
    sway=.045*math.sin(w+.5); drop=-.105+.030*math.cos(2*w+2.4); surge=.035*math.sin(2*w+.6)
    H=REST['Hips'].translation
    hips=Matrix.Translation((sway,surge,drop))@about(H,rot('Z',7*math.sin(w+.9))@rot('Y',5*math.sin(w+.4))@rot('X',9+2.5*math.sin(2*w)))
    M['Root']=REST['Root'].copy(); M['Hips']=hips@REST['Hips']
    def fk(n,parent,R):
        base=M[parent]@REST[parent].inverted()@REST[n]; p=base.translation
        M[n]=about(p,R)@base
    # spine bends against the hips; chest rolls heavily, dipping toward the reaching front leg
    fk('Spine','Hips',rot('Z',-6*math.sin(w+.9))@rot('X',4*math.sin(2*w+1.2))@rot('Y',-4*math.sin(w+.2)))
    fk('Chest','Spine',rot('Z',-9*math.sin(w+.5))@rot('Y',9*math.sin(w-.7))@rot('X',-3+3.5*math.sin(2*w+2.6)))
    # head: locked in space. One sudden tilt per loop, held too long, released
    tw=keyed(loop,[(0,0),(.52,0),(.545,1.12),(.56,1),(.76,1),(.79,-.06),(.81,0),(1,0)])
    hp=REST['Head'].translation+Vector((0,-.10,-.14))
    head=Matrix.Translation(hp)@rot('Y',34*tw)@rot('Z',7*tw)@Matrix.Translation(-REST['Head'].translation)@REST['Head']
    base=M['Chest']@REST['Chest'].inverted()@REST['Neck1']; A=base.translation
    l1,l2=bones['Neck1'].length,bones['Neck2'].length
    def ik(A,T,l1,l2,back,splay,key):
        d=T-A; L=d.length; maxreach[key]=max(maxreach.get(key,0),L/(l1+l2)); L=min(L,(l1+l2)*.9995); u=d.normalized()
        h=(X-u*X.dot(u)).normalized(); h=Matrix.Rotation(math.radians(splay),3,u)@h
        b=h.cross(u); b=b if b.y*back>0 else -b
        c=(l1*l1+L*L-l2*l2)/(2*l1*L); return A+u*l1*c+b*l1*math.sqrt(max(0,1-c*c)),A+u*L,h
    d=hp-A; u=d.normalized(); h=(X-u*X.dot(u)).normalized(); b=h.cross(u); b=b if b.z<0 else -b   # neck elbow sags down
    L=d.length; maxreach['neck']=max(maxreach.get('neck',0),L/(l1+l2)); L=min(L,(l1+l2)*.9995); c=(l1*l1+L*L-l2*l2)/(2*l1*L)
    K=A+u*l1*c+b*l1*math.sqrt(max(0,1-c*c))
    M['Neck1']=aim('Neck1',A,K-A,h); M['Neck2']=aim('Neck2',K,hp-K,h); M['Head']=head
    for s,x in((1,'_L'),(-1,'_R')):
        fl=keyed(loop,[(0,0),(.50,0),(.525,1),(.56,.15),(.74,.3),(.80,0),(1,0)])
        fk('Ear'+x,'Head',rot('Z',s*(-22)*fl)@rot('X',10*fl))
        for k,up,lo,ca,ho in(('F','FUpper','FLower','FCannon','FHoof'),('B','BUpper','BLower','BCannon','BHoof')):
            key=k+x; y,z,hpitch,cpitch,tr=foot(key,ph,t)
            ank=REST[ho+x].translation; toe=bones[ho+x].tail_local
            cen=Vector((-s*.03 if k=='F' else 0,-.05 if k=='F' else -.02,0))     # front feet plant narrower + further ahead
            fx=[(px-400)*S for px in ((303,349) if k=='F' else (503,554))]     # hoof front and back edge
            R=about(Vector((toe.x,fx[0],0)),rot('X',hpitch))   # pitch pivots on the front edge
            clear=max(0,-min((R@Vector((toe.x,q,0))).z for q in fx)-z)          # never push a hoof through the ground
            Mh=Matrix.Translation(cen+Vector((tr,y,z+clear)))@R
            M[ho+x]=Mh@REST[ho+x]; an=Mh@ank
            hk=REST[ca+x].translation-ank
            hk=Matrix.Rotation(math.atan2(y,1.5)*(.8 if k=='F' else .55)+math.radians(cpitch),3,'X')@hk   # lower leg leans with the stride
            hock=an+hk
            if k=='F':
                fk('Scap'+x,'Chest',rot('X',keyed(((ph-LAND[key])%1),[(0,16),(DUTY,-14),(DUTY+.2,14),(1,16)])*1.0))
                A=(M['Scap'+x]@REST['Scap'+x].inverted()@REST[up+x]).translation
                Kn,T,hg=ik(A,hock,bones[up+x].length,bones[lo+x].length,1,s*-10,key)
            else:
                A=(M['Hips']@REST['Hips'].inverted()@REST[up+x]).translation
                Kn,T,hg=ik(A,hock,bones[up+x].length,bones[lo+x].length,-1,s*6,key)
            M[up+x]=aim(up+x,A,Kn-A,hg); M[lo+x]=aim(lo+x,Kn,T-Kn,hg); M[ca+x]=aim(ca+x,T,an-T,X)
            ERR[key]=max(ERR.get(key,0),(T-hock).length)
    return M
ERR={}
if arm.animation_data: arm.animation_data_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
act=bpy.data.actions.new('Skinwalker_Walk'); arm.animation_data_create().action=act; act.use_fake_user=True
prev={}
for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
for f in range(TOT+1):
    M=pose(f)
    for n in order:
        b=bones[n]; loc=REST[n] if not b.parent else M[b.parent.name]@REST[b.parent.name].inverted()@REST[n]
        l,q,_=(loc.inverted()@M[n]).decompose(); pb=arm.pose.bones[n]
        if n in prev and prev[n].dot(q)<0: q.negate()
        prev[n]=q.copy(); pb.location=l; pb.rotation_quaternion=q
        pb.keyframe_insert('rotation_quaternion',frame=f+1,group=n)
        if n=='Hips': pb.keyframe_insert('location',frame=f+1,group=n)
print('REACH',{k:round(v,3) for k,v in maxreach.items()}); print('IKERR',{k:round(v,4) for k,v in ERR.items()})
# checks: loop seam, planted feet sliding, hooves below ground
me=bpy.data.objects['Skinwalker']; vg={g.index:g.name for g in me.vertex_groups}
toe={k:[v.index for v in me.data.vertices if any(vg[g.group]==k and g.weight>.9 for g in v.groups) and v.co.z<.002] for k in('FHoof_L','FHoof_R','BHoof_L','BHoof_R')}
for k in toe: m_=min(me.data.vertices[i].co.y for i in toe[k]); toe[k]=[i for i in toe[k] if me.data.vertices[i].co.y<m_+.002]
tr={k:[] for k in toe}; low=9; seam=None
for f in range(1,TOT+2):
    sc.frame_set(f); ev=me.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    low=min(low,min(v.co.z for v in ev.vertices))
    for k,ids in toe.items(): tr[k].append(sum((ev.vertices[i].co for i in ids),Vector())/len(ids))
    if f==1: first=[v.co.copy() for v in ev.vertices]
    if f==TOT+1: seam=max((a-v.co).length for a,v in zip(first,ev.vertices))
print('NECK_END_LOCKED', all(abs(sum(g.weight for g in me.data.vertices[i].groups if vg[g.group]=='Head')-1)<1e-6 for i in range(10)))
print('SEAM',round(seam,5),'LOWEST',round(low,4))
for k,p in tr.items():
    sl=[abs((p[i+1].y-p[i].y)-STRIDE/CYC)+abs(p[i+1].x-p[i].x) for i in range(TOT) if p[i].z<.001 and p[i+1].z<.001]
    print('SLIDE',k,'planted',len(sl),'max drift/frame',round(max(sl),5))
sc['walk_speed_units_per_sec']=STRIDE*FPS/CYC
sc.frame_set(1); bpy.ops.wm.save_mainfile(compress=True)
