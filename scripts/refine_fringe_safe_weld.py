"""Recover the exterior fringe from the previous candidate and weld only safe seam pairs."""
import bpy, bmesh, math, json, pathlib, os
from mathutils import Vector
from PIL import Image, ImageDraw
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_fringe_shell_candidate.blend"))
scene=bpy.context.scene
mesh=[o for o in scene.objects if o.type=="MESH"]
fringe=bpy.data.objects["Hair_Frontal_Extracted"]
body=next(o for o in mesh if not o.name.startswith("Hair_"))
pts=[body.matrix_world@v.co for v in body.data.vertices]
lo=[min(v[i] for v in pts) for i in range(3)]
hi=[max(v[i] for v in pts) for i in range(3)]
h=hi[2]-lo[2]; assert h>0
def metrics(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    result=dict(vertices=len(bm.verts),faces=len(bm.faces),boundary=sum(e.is_boundary for e in bm.edges),nonmanifold=sum(not e.is_manifold for e in bm.edges),overfull=sum(len(e.link_faces)>2 for e in bm.edges),loops=sum(len(f.loops) for f in bm.faces))
    bm.free();return result
before=metrics(fringe)
other_counts={o.name:len(o.data.polygons) for o in mesh if o!=fringe}
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=8
scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=h*.205;scene.camera=cam
c=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]+h*.91))
sheet=Image.new("RGB",(1920,1000),"white");draw=ImageDraw.Draw(sheet)
def render(stage):
    for j,ang in enumerate((0,45,90,315)):
        r=math.radians(ang);cam.location=c+Vector((math.sin(r)*h*3,-math.cos(r)*h*3,0));cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
        path=p/f"fringe_safe_weld_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{stage} / {ang}",fill="black")
render(0)
# Latest shell is the scene input; replace only its visually rejected fringe.
shell_metrics=before
old_mesh=fringe.data
with bpy.data.libraries.load(str(p/"source/xuanyuan_fringe_candidate.blend"),link=False) as (src,dst):
    assert "Hair_Frontal_Extracted" in src.objects
    dst.objects=["Hair_Frontal_Extracted"]
source=dst.objects[0]
assert source is not None
fringe.data=source.data.copy()
bpy.data.objects.remove(source,do_unlink=True)
base_metrics=metrics(fringe)
assert base_metrics["faces"]==388,base_metrics
bm=bmesh.new();bm.from_mesh(fringe.data)
scale=max(abs(s) for s in fringe.matrix_world.to_scale())
distance=h*0.000015/max(scale,1e-8)
from mathutils.kdtree import KDTree
def stat(b):
    return (len(b.faces),sum(len(f.loops) for f in b.faces),sum(e.is_boundary for e in b.edges),sum(len(e.link_faces)>2 for e in b.edges))
def uv_signature(b):
    layers=list(b.loops.layers.uv.values())
    return sorted((f.material_index,tuple(sorted(tuple(round(float(c),7) for l in layers for c in loop[l].uv) for loop in f.loops))) for f in b.faces)
original_uv=uv_signature(bm)
accepted=0; rejected=0
while True:
    bm.verts.ensure_lookup_table();bm.verts.index_update()
    border=[v for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
    if len(border)<2:break
    kd=KDTree(len(border))
    for v in border:kd.insert(v.co,v.index)
    kd.balance()
    pairs=[]
    for v in border:
        for _,i,d in kd.find_range(v.co,distance):
            if i>v.index:pairs.append((d,v.index,i))
    baseline=stat(bm);changed=False
    for _,i,j in sorted(pairs):
        test=bm.copy();test.verts.ensure_lookup_table()
        v1,v2=test.verts[i],test.verts[j]
        if any(f in v2.link_faces for f in v1.link_faces):
            test.free();rejected+=1;continue
        bmesh.ops.weld_verts(test,targetmap={v2:v1})
        st=stat(test)
        if st[0:2]==baseline[0:2] and st[2]<=baseline[2] and st[3]<=baseline[3] and uv_signature(test)==original_uv:
            bm.free();bm=test;accepted+=1;changed=True;break
        test.free();rejected+=1
    if not changed:break
assert accepted>0,(base_metrics,accepted,rejected)
print("accepted",accepted,"rejected",rejected,"topology",stat(bm),flush=True)
bm.to_mesh(fringe.data);bm.free();fringe.data.update()
after=metrics(fringe)
assert after["faces"]==base_metrics["faces"]
assert after["loops"]==base_metrics["loops"]
assert after["boundary"]<base_metrics["boundary"]
assert all(len(bpy.data.objects[n].data.polygons)==count for n,count in other_counts.items())
render(1);sheet.save(p/"fringe_safe_weld_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in mesh:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_fringe_safe_weld_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_fringe_safe_weld_candidate.blend"))
report={"source_run":46144774604,"repair_surface_run":46142705614,"before":shell_metrics,"restored_surface":base_metrics,"after":after,"accepted_welds":accepted,"rejected_trials":rejected,"weld_tolerance_world":distance*scale,"uv_signature_preserved":True,"other_mesh_faces_unchanged":True,"final_avatar":False,"limitations":["safe seam weld only; thickness still missing","body-side opening and face geometry not repaired","no rig or runtime validation"]}
(p/"fringe_safe_weld_report.json").write_text(json.dumps(report,indent=2))
print(report,flush=True);os._exit(0)
