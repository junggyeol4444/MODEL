"""Recover the exterior fringe from the previous candidate and weld only safe seam pairs."""
import bpy, bmesh, math, json, pathlib, os
from mathutils import Vector
from PIL import Image, ImageDraw
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_fringe_safe_weld_candidate.blend"))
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
        path=p/f"fringe_smooth_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{stage} / {ang}",fill="black")
render(0)
# Smooth only interior vertices of the existing extracted fringe, preserving the silhouette boundary and UVs.
bm=bmesh.new();bm.from_mesh(fringe.data)
bm.verts.ensure_lookup_table()
original={v:v.co.copy() for v in bm.verts}
interior=[v for v in bm.verts if v.link_edges and all(e.is_manifold for e in v.link_edges)]
assert interior
scale=max(abs(s) for s in fringe.matrix_world.to_scale())
limit=h*.0015/max(scale,1e-8)
for iteration in range(5):
    updates={}
    for v in interior:
        neighbors=[e.other_vert(v).co for e in v.link_edges]
        avg=sum(neighbors,Vector((0,0,0)))/len(neighbors)
        target=v.co+(avg-v.co)*.35
        delta=target-original[v]
        if delta.length>limit:target=original[v]+delta.normalized()*limit
        updates[v]=target
    for v,target in updates.items():v.co=target
max_move=max((v.co-original[v]).length for v in bm.verts)*scale
assert max_move>0
bm.to_mesh(fringe.data);bm.free();fringe.data.update()
after=metrics(fringe)
assert before==after
assert all(len(bpy.data.objects[n].data.polygons)==count for n,count in other_counts.items())
render(1);sheet.save(p/"fringe_smooth_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in mesh:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_fringe_smooth_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_fringe_smooth_candidate.blend"))
report={"source_run":46148739003,"before":before,"after":after,"interior_vertices":len(interior),"max_move_world":max_move,"final_avatar":False}
(p/"fringe_smooth_report.json").write_text(json.dumps(report,indent=2))
print(report,flush=True);os._exit(0)
