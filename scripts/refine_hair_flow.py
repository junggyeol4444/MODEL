"""Taper broad fringe side lobes without changing topology."""
import bpy, bmesh, math, json, pathlib, os
from mathutils import Vector
from PIL import Image, ImageDraw
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_fringe_coherent_candidate.blend"))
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
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=h*.48;scene.camera=cam
c=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]+h*.79))
sheet=Image.new("RGB",(1920,1000),"white");draw=ImageDraw.Draw(sheet)
def render(stage):
    for j,ang in enumerate((0,90,180,315)):
        r=math.radians(ang);cam.location=c+Vector((math.sin(r)*h*3,-math.cos(r)*h*3,0));cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
        path=p/f"hair_flow_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{stage} / {ang}",fill="black")
render(0)
# Refine existing long hair meshes, retaining roots and UVs.
changed={};max_move=0
for obj in mesh:
    if not obj.name.startswith("Hair_") or obj==fringe:continue
    mat=obj.matrix_world;inv=mat.inverted()
    coords=[mat@v.co for v in obj.data.vertices]
    if not coords:continue
    low=min(q.z for q in coords);high=max(q.z for q in coords)
    if high-low<h*.09:continue
    # Narrow lower locks towards their own centreline, not the head centre.
    bins={}
    for q in coords:
        k=min(15,int(16*(q.z-low)/(high-low)))
        bins.setdefault(k,[]).append(q)
    centers={k:sum(v,Vector())/len(v) for k,v in bins.items()}
    count=0
    for v,q in zip(obj.data.vertices,coords):
        t=(q.z-low)/(high-low)
        k=min(15,int(16*t))
        center=centers[k]
        w=(1-t)**2
        delta=Vector(((center.x-q.x)*.18*w,(center.y-q.y)*.18*w,0))
        if delta.length>h*1e-6:
            v.co=inv@(q+delta);count+=1;max_move=max(max_move,delta.length)
    obj.data.update()
    if count:changed[obj.name]=count
assert changed, "No eligible long hair meshes"
assert before==metrics(fringe)
assert all(len(bpy.data.objects[n].data.polygons)==count for n,count in other_counts.items())
render(1);sheet.save(p/"hair_flow_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in mesh:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_hair_flow_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_hair_flow_candidate.blend"))
report={"source_run":46162653298,"changed_objects":changed,"max_move_world":max_move,"final_avatar":False}
(p/"hair_flow_report.json").write_text(json.dumps(report,indent=2))
print(report,flush=True);os._exit(0)
