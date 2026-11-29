import bpy,sys,os
from mathutils import Vector,Matrix
args=sys.argv[sys.argv.index('--')+1:]
GLB,ANIMS,OUT=args[0],args[1],args[2]
NOMBRES=['idle','feliz','hablar','asentir','pensar','saludo','caminar','mirar']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
malla=[o for o in bpy.data.objects if o.type=='MESH'][0]
# aplicar transformaciones, quitar padre
bpy.context.view_layer.objects.active=malla
for o in bpy.data.objects: o.select_set(o==malla)
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for o in list(bpy.data.objects):
    if o.type=='EMPTY': bpy.data.objects.remove(o)
vs=[v.co for v in malla.data.vertices]
xmin=min(v.x for v in vs);xmax=max(v.x for v in vs);ymin=min(v.y for v in vs);ymax=max(v.y for v in vs);zmin=min(v.z for v in vs);zmax=max(v.z for v in vs)
H=zmax-zmin;cx=(xmin+xmax)/2;cy=(ymin+ymax)/2
# llevar a pies en 0, centrada
for v in malla.data.vertices: v.co=Vector(((v.co.x-cx)/H,(v.co.y-cy)/H,(v.co.z-zmin)/H))
malla.data.update()
import bmesh
bm=bmesh.new();bm.from_mesh(malla.data);n0=len(bm.verts);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.0004);print('SOLDADO',n0,'->',len(bm.verts));bm.to_mesh(malla.data);bm.free();malla.data.update()
def P(x,y,z): return Vector((x,-z,y))   # normalizado (x, alto, frente) -> Blender
J={'Hips':((0,.50,0),(0,.56,0)),'Spine':((0,.56,0),(0,.62,0)),'Spine1':((0,.62,0),(0,.68,0)),'Spine2':((0,.68,0),(0,.755,0)),
   'Neck':((0,.765,0),(0,.80,0)),'Head':((0,.80,0),(0,.93,0)),'HeadTop_End':((0,.93,0),(0,1.0,0))}
for s,L in((1,'Left'),(-1,'Right')):
    J[L+'Shoulder']=((s*.02,.745,0),(s*.085,.75,0));J[L+'Arm']=((s*.085,.75,0),(s*.118,.62,0))
    J[L+'ForeArm']=((s*.118,.62,0),(s*.135,.50,.01));J[L+'Hand']=((s*.135,.50,.01),(s*.147,.385,.02))
    J[L+'UpLeg']=((s*.045,.49,.02),(s*.047,.29,.03));J[L+'Leg']=((s*.047,.29,.03),(s*.05,.06,.03))
    J[L+'Foot']=((s*.05,.06,.03),(s*.05,.015,.08));J[L+'ToeBase']=((s*.05,.015,.08),(s*.05,.01,.12));J[L+'Toe_End']=((s*.05,.01,.12),(s*.05,.01,.15))
def importar(n):
    antes=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(ANIMS,n+'.fbx'))
    nuevos=[o for o in bpy.data.objects if o not in antes]
    arm=[o for o in nuevos if o.type=='ARMATURE'][0]
    return arm,nuevos
# --- esqueleto de Elena a partir del de Mixamo
src,nuevos=importar('idle')
for o in nuevos:
    if o.type=='MESH': bpy.data.objects.remove(o)
src.animation_data.action=None
bpy.context.view_layer.update()
hipsH=(src.matrix_world@src.data.bones['mixamorig:Hips'].head_local).z
src.scale=src.scale*(0.50/hipsH); bpy.context.view_layer.update()
SRCM=src.matrix_world.copy()
srcrest={b.name:(SRCM@b.matrix_local) for b in src.data.bones}
arm_d=bpy.data.armatures.new('Esqueleto');arm=bpy.data.objects.new('Elena_rig',arm_d);bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm
for o in bpy.data.objects: o.select_set(o==arm)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm_d.edit_bones
for nb,(h,t) in J.items():
    b=eb.new('mixamorig:'+nb);b.head=P(*h);b.tail=P(*t)
padres={}
for b in src.data.bones:
    if b.name in eb and b.parent and b.parent.name in eb: eb[b.name].parent=eb[b.parent.name]; eb[b.name].use_connect=False
for b in eb:
    R=srcrest[b.name].to_3x3().normalized(); yd=R.col[1]; zs=R.col[2]
    rot=yd.rotation_difference((b.tail-b.head).normalized()); b.align_roll(rot@zs)
bpy.ops.object.mode_set(mode='OBJECT')
# --- piel
# proxy cerrado para los pesos
proxy=malla.copy();proxy.data=malla.data.copy();bpy.context.collection.objects.link(proxy)
rm=proxy.modifiers.new('rm','REMESH');rm.mode='VOXEL';rm.voxel_size=0.006
bpy.context.view_layer.objects.active=proxy
for o in bpy.data.objects: o.select_set(o==proxy)
bpy.ops.object.modifier_apply(modifier='rm')
print('PROXY verts',len(proxy.data.vertices))
for o in bpy.data.objects: o.select_set(o in(proxy,arm))
bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
print('PESOS proxy sin peso',sum(1 for v in proxy.data.vertices if not v.groups))
for o in bpy.data.objects: o.select_set(o in(malla,arm))
bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_NAME')
dt=malla.modifiers.new('dt','DATA_TRANSFER');dt.object=proxy;dt.use_vert_data=True;dt.data_types_verts={'VGROUP_WEIGHTS'};dt.vert_mapping='POLYINTERP_NEAREST'
dt.layers_vgroup_select_src='ALL';dt.layers_vgroup_select_dst='NAME'
bpy.context.view_layer.objects.active=malla
for o in bpy.data.objects: o.select_set(o==malla)
while malla.modifiers[0].name!='dt': bpy.ops.object.modifier_move_up(modifier='dt')
bpy.ops.object.modifier_apply(modifier='dt')
bpy.data.objects.remove(proxy)
vacios=sum(1 for v in malla.data.vertices if not v.groups)
print('PESOS: vertices sin peso',vacios,'de',len(malla.data.vertices))
# --- animaciones
def limpiar_src(objs):
    for o in objs:
        if o.name in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[o.name])
limpiar_src([src])
arm.animation_data_create()
for n in NOMBRES:
    s,nuevos=importar(n)
    for o in nuevos:
        if o.type=='MESH': bpy.data.objects.remove(o)
    s.scale=s.scale*(0.50/hipsH); bpy.context.view_layer.update()
    ac=s.animation_data.action; f0,f1=map(int,ac.frame_range)
    for pb in arm.pose.bones:
        for c in list(pb.constraints): pb.constraints.remove(c)
        if pb.name not in s.pose.bones: continue
        c=pb.constraints.new('COPY_ROTATION');c.target=s;c.subtarget=pb.name;c.owner_space='WORLD';c.target_space='WORLD'
        if pb.name=='mixamorig:Hips':
            c=pb.constraints.new('COPY_LOCATION');c.target=s;c.subtarget=pb.name;c.owner_space='WORLD';c.target_space='WORLD'
    bpy.context.scene.frame_start=f0;bpy.context.scene.frame_end=f1
    for o in bpy.data.objects: o.select_set(o==arm)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.nla.bake(frame_start=f0,frame_end=f1,only_selected=True,visual_keying=True,clear_constraints=True,use_current_action=False,bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT')
    a=arm.animation_data.action; a.name=n; a.use_fake_user=True
    tr=arm.animation_data.nla_tracks.new(); tr.name=n; tr.strips.new(n,f0,a); arm.animation_data.action=None
    print('ANIM',n,f0,f1,flush=True)
    bpy.data.actions.remove(ac); bpy.data.objects.remove(s)
for a in list(bpy.data.actions):
    if a.name not in NOMBRES: bpy.data.actions.remove(a)
for pb in arm.pose.bones: pb.location=(0,0,0);pb.rotation_quaternion=(1,0,0,0);pb.rotation_euler=(0,0,0)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb','.blend'))
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animation_mode='NLA_TRACKS',export_image_format='JPEG',export_jpeg_quality=88,export_apply=False)
print('LISTO',OUT)
