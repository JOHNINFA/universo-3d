import bpy,sys,numpy as np
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=args[0])
m=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=m.data
img=[n.image for n in m.active_material.node_tree.nodes if n.type=='TEX_IMAGE'][0]
W,Hh=img.size; px=np.empty(W*Hh*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(Hh,W,4)
nv=len(me.vertices); uv=np.zeros((nv,2))
lv=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',lv)
luv=np.empty(len(me.loops)*2,np.float32); me.uv_layers.active.data.foreach_get('uv',luv); uv[lv]=luv.reshape(-1,2)
xi=np.clip((uv[:,0]*W).astype(int),0,W-1); yi=np.clip((uv[:,1]*Hh).astype(int),0,Hh-1)
col=px[yi,xi,:3]
r,g,b=col[:,0],col[:,1],col[:,2]; lum=0.3*r+0.59*g+0.11*b
co=np.empty(nv*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); z=co[:,2]
import math
def dseg(p,a,b):
    a=np.array(a);b=np.array(b);ab=b-a;t=np.clip(((p-a)@ab)/(ab@ab),0,1);return np.linalg.norm(p-(a+t[:,None]*ab),axis=1)
dbr=np.full(nv,9.0)
for s_ in(1,-1):
    pts=[(s_*.085,0,.75),(s_*.118,0,.62),(s_*.135,-.01,.50),(s_*.147,-.02,.385)]
    for a,b2 in zip(pts,pts[1:]): dbr=np.minimum(dbr,dseg(co,a,b2))
pelo=(lum<0.42)&(r>b*1.3)&(z>0.45)&(dbr>0.045)
sat=(np.max(col,1)-np.min(col,1))
vestido=(lum>0.6)&(sat<0.18)&(z<0.52)&(z>0.07)
print('pelo',pelo.sum(),'vestido',vestido.sum(),'de',nv,'lum media',float(lum.mean()))
G={g.name:g.index for g in m.vertex_groups}
inv={i:n for n,i in G.items()}
def ss(a,b,x):
    t=min(1.0,max(0.0,(x-a)/(b-a))); return t*t*(3-2*t)
brazo=lambda n: any(k in n for k in('Shoulder','Arm','Hand'))
def dseg1(p,a,b):
    a=np.array(a);b=np.array(b);ab=b-a;t=min(1,max(0,float((p-a)@ab/(ab@ab))));return float(np.linalg.norm(p-(a+t*ab)))
cuentaB=0
for vi in range(nv):
    v=me.vertices[vi]; w={inv[gg.group]:gg.weight for gg in v.groups}
    x,y,h=co[vi]; fr=-y; ax=abs(x); s_=1 if x>=0 else -1; L='Left' if x>=0 else 'Right'
    br=0.0
    if not pelo[vi] and 0.30<h<0.79 and fr>-0.08:
        q=np.array((ax,h,fr)); S=[(.09,.75,0),(.118,.62,0),(.135,.50,.01),(.147,.385,.02),(.15,.34,.02)]
        d=min(dseg1(q,a,b) for a,b in zip(S,S[1:]))
        afuera=ss(0.112,0.124,ax) if h<0.52 else ss(0.088,0.102,ax)
        piel=(not vestido[vi]) and sat[vi]>0.10
        mano=piel and ax>0.11 and 0.30<h<0.56 and d<0.065
        br=(1.0 if ((afuera>0.5 and d<0.036) or mano) else 0.0)*(1-ss(0.74,0.79,h))
    if br>0: cuentaB+=1
    wa={k:x_ for k,x_ in w.items() if brazo(k) and L in k}; ta=sum(wa.values())
    if ta<1e-3: wa={'mixamorig:'+L+('Arm' if h>0.62 else 'ForeArm' if h>0.50 else 'Hand'):1.0}; ta=1
    wa={k:x_/ta for k,x_ in wa.items()}
    if pelo[vi]:
        t=ss(0.66,0.80,float(h)); wb={'mixamorig:Head':t,'mixamorig:Neck':(1-t)*0.3,'mixamorig:Spine2':(1-t)*0.7}
    else:
        wb={k:x_ for k,x_ in w.items() if not brazo(k)}; tb=sum(wb.values())
        if tb<1e-3: wb={('mixamorig:Spine2' if h>0.62 else 'mixamorig:Spine' if h>0.5 else 'mixamorig:Hips'):1.0}; tb=1
        wb={k:x_/tb for k,x_ in wb.items()}
        if vestido[vi]:
            wb={k:x_*0.5 for k,x_ in wb.items()}; wb['mixamorig:Hips']=wb.get('mixamorig:Hips',0)+0.5
    fin={}
    for k,x_ in wa.items(): fin[k]=fin.get(k,0)+br*x_
    for k,x_ in wb.items(): fin[k]=fin.get(k,0)+(1-br)*x_
    fin=sorted(fin.items(),key=lambda e:-e[1])[:4]; tot=sum(x_ for _,x_ in fin) or 1
    for gg in list(v.groups): m.vertex_groups[gg.group].remove([vi])
    for k,x_ in fin:
        if x_>1e-4: m.vertex_groups[k].add([vi],x_/tot,'REPLACE')
print('vertices de brazo',cuentaB)
# cortar caras puente brazo<->cuerpo
import bmesh
ab=np.zeros(nv)
bidx=[g.index for g in m.vertex_groups if brazo(g.name)]
for v in me.vertices:
    ab[v.index]=sum(gg.weight for gg in v.groups if gg.group in bidx)
bm=bmesh.new();bm.from_mesh(me)
malas=[f for f in bm.faces if f.calc_center_median().z<0.71 and (max(ab[v.index] for v in f.verts)-min(ab[v.index] for v in f.verts))>float(args[2])]
print('caras puente',len(malas))
bmesh.ops.delete(bm,geom=malas,context='FACES_ONLY');bm.to_mesh(me);bm.free();me.update()
me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
if me.has_custom_normals:
    bpy.context.view_layer.objects.active=m;bpy.ops.mesh.customdata_custom_splitnormals_clear()
me.update()
bpy.ops.wm.save_as_mainfile(filepath=args[1].replace('.glb','.blend'))
bpy.ops.export_scene.gltf(filepath=args[1],export_format='GLB',export_animation_mode='NLA_TRACKS',export_image_format='JPEG',export_jpeg_quality=88)
print('LISTO')
