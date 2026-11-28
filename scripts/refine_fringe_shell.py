"""Improve the existing extracted fringe, preserving the source design and UVs."""
import bpy, bmesh, math, json, pathlib, os
from mathutils import Vector
from PIL import Image, ImageDraw
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_fringe_candidate.blend"))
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
    result=dict(vertices=len(bm.verts),faces=len(bm.faces),boundary=sum(e.is_boundary for e in bm.edges),nonmanifold=sum(not e.is_manifold for e in bm.edges))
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
        path=p/f"fringe_shell_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{stage} / {ang}",fill="black")
render(0)
# Retain the visible external silhouette and all UV loop coordinates.
bm=bmesh.new();bm.from_mesh(fringe.data);bm.verts.ensure_lookup_table()
original={v:v.co.copy() for v in bm.verts}
fixed={v for v in bm.verts if any(not e.is_manifold for e in v.link_edges)}
scale=max(abs(s) for s in fringe.matrix_world.to_scale())
cap=h*.0015/max(scale,1e-8)
for alpha in (.35,-.30,.35,-.30):
    updates={}
    for v in bm.verts:
        if v in fixed: continue
        n=[e.other_vert(v) for e in v.link_edges]
        if not n: continue
        q=v.co+alpha*(sum((u.co for u in n),Vector())/len(n)-v.co)
        d=q-original[v]
        if d.length>cap:q=original[v]+d.normalized()*cap
        updates[v]=q
    for v,q in updates.items():v.co=q
max_move=max(((v.co-original[v]).length*scale for v in bm.verts),default=0)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(fringe.data);bm.free();fringe.data.update()
# Give the extracted surface a thin inner wall, not a new outer hairstyle.
for o in scene.objects:o.select_set(False)
fringe.select_set(True);bpy.context.view_layer.objects.active=fringe
mod=fringe.modifiers.new("Fringe inner shell","SOLIDIFY")
mod.thickness=h*.0008/max(scale,1e-8);mod.offset=-1;mod.use_rim=True
mod.use_even_offset=False
bpy.ops.object.modifier_apply(modifier=mod.name)
after=metrics(fringe)
assert after["faces"]>before["faces"]
assert after["boundary"]<before["boundary"],(before,after)
assert all(len(bpy.data.objects[n].data.polygons)==count for n,count in other_counts.items())
render(1);sheet.save(p/"fringe_shell_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in mesh:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_fringe_shell_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_fringe_shell_candidate.blend"))
report={"source_run":46142705614,"before":before,"after":after,"max_surface_move_world":max_move,"other_mesh_faces_unchanged":True,"final_avatar":False,"limitations":["shell only, not complete strand sculpt","body-side opening and face geometry not repaired","no rig or runtime validation"]}
(p/"fringe_shell_report.json").write_text(json.dumps(report,indent=2))
print(report,flush=True);os._exit(0)
