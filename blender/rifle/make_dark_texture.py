import bpy,sys,math,json
from PIL import Image
from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/tmp/rifle.glb')
pal=Image.open('/tmp/rifle_palette.png').convert('RGB'); W,H=pal.size
obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
def lin(c): return tuple(((v/255+.055)/1.055)**2.4 for v in c)+(1,)
MAP={(152,78,44):('wood',(84,54,37)),(128,63,37):('wood',(80,51,35)),(108,51,31):('wood',(76,48,33)),(92,43,24):('wood',(72,45,31)),
(208,136,66):('wood',(98,66,45)),(172,104,48):('wood',(90,59,41)),(176,63,56):('cloth',(88,40,36)),(140,43,42):('cloth',(74,34,31)),
(76,88,115):('metal',(58,61,66)),(66,75,100):('metal',(52,54,59)),(44,50,70):('metal',(42,44,49)),(122,129,142):('steel',(98,101,106)),(158,164,176):('steel',(116,119,124)),
(96,140,170):('flat',(54,78,92)),(234,210,168):('bone',(188,168,134)),(200,172,128):('bone',(164,143,110)),(86,42,28):('cloth',(50,33,26)),(16,18,28):('flat',(14,14,17)),(0,0,0):('flat',(14,14,17))}
IMG=bpy.data.images.new('rifle',1024,1024)
def mat(key):
    kind,c=MAP[key]; m=bpy.data.materials.new(f'{kind}{c}'); m.use_nodes=True; T=m.node_tree; N=T.nodes; L=T.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial'); em=N.new('ShaderNodeEmission'); L.new(em.outputs[0],out.inputs[0])
    geo=N.new('ShaderNodeNewGeometry')
    def noise(scale,detail,vec):
        mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=vec; L.new(geo.outputs['Position'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; L.new(mp.outputs[0],n.inputs['Vector']); return n.outputs[0]
    def ma(op,a,b):
        n=N.new('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    def ramp(v,lo,hi,a,b): n=N.new('ShaderNodeMapRange'); L.new(v,n.inputs[0]); [setattr(n.inputs[i+1],'default_value',x) for i,x in enumerate((lo,hi,a,b))]; return n.outputs[0]
    ax=AX
    def st(l,c_): v=[c_]*3; v[ax]=l; return tuple(v)
    f=1.0
    if kind=='wood': f=ma('MULTIPLY',ramp(noise(1,4,st(4*S,60*S)),.3,.7,.72,1.26),ramp(noise(1,2,st(7*S,170*S)),.36,.55,.82,1.06)); f=ma('MULTIPLY',f,ramp(noise(5*S,1,(1,1,1)),.3,.7,.9,1.1))
    elif kind in('metal','steel'): f=ma('MULTIPLY',ramp(noise(14*S,4,(1,1,1)),.3,.7,.88,1.12),ramp(noise(1,2,st(8*S,120*S)),.3,.7,.95,1.05))
    elif kind=='cloth': f=ma('MULTIPLY',ramp(noise(90*S,2,(1,1,1)),.3,.7,.84,1.14),ramp(noise(12*S,2,(1,1,1)),.3,.7,.88,1.1))
    elif kind=='bone': f=ramp(noise(25*S,3,(1,1,1)),.3,.7,.86,1.12)
    if kind in('wood','metal','steel'):
        bv=N.new('ShaderNodeBevel'); bv.samples=8; bv.inputs['Radius'].default_value=.004/S
        d=N.new('ShaderNodeVectorMath'); d.operation='DOT_PRODUCT'; L.new(bv.outputs[0],d.inputs[0]); L.new(geo.outputs['True Normal'],d.inputs[1])
        wear=ma('MULTIPLY',ramp(d.outputs['Value'],.995,.93,0,1),ramp(noise(30*S,3,(1,1,1)),.38,.62,.15,1))
        f=ma('MULTIPLY',f,ramp(wear,0,1,1,1.38 if kind=='wood' else 1.5))
    if kind!='flat':
        ao=N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.06/S; ao.samples=8; f=ma('MULTIPLY',f,ramp(ao.outputs['AO'],.1,1,.5,1.04))
    v=N.new('ShaderNodeVectorMath'); v.operation='SCALE'; v.inputs[0].default_value=lin(c)[:3]
    if isinstance(f,float): v.inputs['Scale'].default_value=f
    else: L.new(f,v.inputs['Scale'])
    L.new(v.outputs[0],em.inputs[0]); t=N.new('ShaderNodeTexImage'); t.image=IMG; N.active=t
    return m
vs=[o.matrix_world@v.co for o in obs for v in o.data.vertices]; ext=[max(v[k] for v in vs)-min(v[k] for v in vs) for k in range(3)]; AX=ext.index(max(ext)); S=1.2/max(ext); print('T ext',ext,'axis',AX,[o.name for o in obs])
ms={}; un=set()
for o in obs:
    me=o.data; uv=me.uv_layers.active.data; keys=[]
    for p in me.polygons:
        u=sum((uv[i].uv for i in p.loop_indices),V((0,0)))/len(p.loop_indices); c=pal.getpixel((min(W-1,int(u.x*W)),min(H-1,int((1-u.y)*H)))); keys.append(c)
    me.materials.clear(); loc=[]
    for p,k in zip(me.polygons,keys):
        if k not in MAP: un.add(k); k=min(MAP,key=lambda q:sum((a-b)**2 for a,b in zip(q,k)))
        if k not in ms: ms[k]=mat(k)
        if k not in loc: loc.append(k); me.materials.append(ms[k])
        p.material_index=loc.index(k)
print('T unknown',un,'used',list(ms))
def pick():
    for o in bpy.context.view_layer.objects: o.select_set(o in obs)
    bpy.context.view_layer.objects.active=obs[0]
pick(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.004,area_weight=0,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False; sc.view_settings.view_transform='Standard'; sc.render.bake.margin=6
if not sc.world: sc.world=bpy.data.worlds.new('w')
pick(); bpy.ops.object.bake(type='EMIT'); IMG.filepath_raw='/tmp/rf/rifle_texture_dark.png'; IMG.file_format='PNG'; IMG.save(); print('T baked')
m=bpy.data.materials.new('RifleDark'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.85; t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load('/tmp/rf/rifle_texture_dark.png'); t.image.pack(); m.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
for o in obs: o.data.materials.clear(); o.data.materials.append(m); [setattr(p,'material_index',0) for p in o.data.polygons]
pick(); bpy.ops.export_scene.gltf(filepath='/tmp/rf/rifle_dark.glb',use_selection=True); bpy.ops.wm.save_as_mainfile(filepath='/tmp/rf/rifle_dark.blend')
c=sum(vs,V())/len(vs); L_=max(ext); cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.lens=60
sd=bpy.data.lights.new('s','SUN'); so=bpy.data.objects.new('s',sd); sc.collection.objects.link(so); sd.energy=3.2; so.rotation_euler=(.7,.3,.4); sc.world.use_nodes=True; sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.6,.62,.66,1); sc.world.node_tree.nodes['Background'].inputs[1].default_value=.8
for i,s in enumerate((1,-1)):
    d=[0,0,0]; d[AX]=.35*L_; d[1-AX if AX<2 else 0]=s*1.75*L_; d[2]=.45*L_; cam.location=c+V(d); cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler(); sc.render.resolution_x,sc.render.resolution_y=1300,560; sc.render.filepath=f'/tmp/rf/p{i}.png'; bpy.ops.render.render(write_still=True)
