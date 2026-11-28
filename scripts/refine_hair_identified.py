"""Separate lower rear locks into a tapered drape while preserving roots."""
import bpy, bmesh, math, json, pathlib, os
from mathutils import Vector
from PIL import Image, ImageDraw
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_hair_root_direction_candidate.blend"))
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
        path=p/f"hair_identified_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{stage} / {ang}",fill="black")
render(0)
# Identify every rear lock by projected centerline, not its name.
changed={};max_move=0
mid=(lo[0]+hi[0])/2
inventory={}
for obj in mesh:
    if not obj.name.startswith("Hair_"):continue
    mat=obj.matrix_world;inv=mat.inverted()
    coords=[mat@v.co for v in obj.data.vertices]
    low=min(q.z for q in coords);high=max(q.z for q in coords);span=high-low
    if span<h*.13:continue
    centers=[]
    for t in (.1,.35,.6,.85):
        band=[q for q in coords if abs(q.z-(high-t*span))<span*.07]
        centers.append(sum(q.x for q in band)/len(band) if band else None)
    inventory[obj.name]=centers
    if any(x is None for x in centers):continue
    root=centers[0]-mid
    if abs(root)<h*.002:continue
    sign=1 if root>0 else -1
    if not any(sign*(x-mid)<-h*.003 for x in centers[1:]):continue
    count=0
    for v,q in zip(obj.data.vertices,coords):
        t=(high-q.z)/span
        w=max(0,min(1,(t-.12)/.28));w=w*w*(3-2*w)
        band=[r.x for r in coords if abs(r.z-q.z)<span*.04]
        center=sum(band)/len(band) if band else q.x
        target=mid+sign*max(abs(root)*.65,h*.008)
        dx=(target-center)*w
        if sign*(center-mid)>=sign*(target-mid):continue
        v.co=inv@(q+Vector((dx,0,0)));count+=1;max_move=max(max_move,abs(dx))
    obj.data.update()
    if count:changed[obj.name]=count
print("CENTERLINES",inventory,flush=True)
assert changed, "No eligible long hair meshes"
assert before==metrics(fringe)
assert all(len(bpy.data.objects[n].data.polygons)==count for n,count in other_counts.items())
render(1);sheet.save(p/"hair_identified_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in mesh:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_hair_identified_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_hair_identified_candidate.blend"))
report={"source_run":46194052685,"centerlines":inventory,"changed_objects":changed,"max_move_world":max_move,"final_avatar":False}
(p/"hair_identified_report.json").write_text(json.dumps(report,indent=2))
print(report,flush=True);os._exit(0)
