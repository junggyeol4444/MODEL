"""Taper broad fringe side lobes without changing topology."""
import bpy, bmesh, math, json, pathlib, os
from mathutils import Vector
from PIL import Image, ImageDraw
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_fringe_smooth_candidate.blend"))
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
        path=p/f"fringe_contour_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{stage} / {ang}",fill="black")
render(0)
# Reduce broad lateral flare of the extracted fringe, retaining central bangs.
bm=bmesh.new();bm.from_mesh(fringe.data)
world=fringe.matrix_world;inv=world.inverted()
original={v:world@v.co for v in bm.verts}
xs=[q.x for q in original.values()];zs=[q.z for q in original.values()]
cx=(min(xs)+max(xs))/2;rx=(max(xs)-min(xs))/2
zlo,zhi=min(zs),max(zs)
assert rx>0 and zhi>zlo
def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
moved=0
for v,q in original.items():
    x=(q.x-cx)/rx;z=(q.z-zlo)/(zhi-zlo)
    # Taper wide lower side lobes while retaining the crown and central fringe.
    w=smooth((abs(x)-.48)/.52)*smooth((.78-z)/.55)
    delta=Vector((-x*rx*.22*w,0,-h*.006*w))
    v.co=inv@(q+delta)
    moved+=delta.length>1e-6
max_move=max((world@v.co-original[v]).length for v in bm.verts)
assert moved>0
bm.to_mesh(fringe.data);bm.free();fringe.data.update()
after=metrics(fringe)
assert before==after
assert all(len(bpy.data.objects[n].data.polygons)==count for n,count in other_counts.items())
render(1);sheet.save(p/"fringe_contour_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in mesh:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_fringe_contour_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_fringe_contour_candidate.blend"))
report={"source_run":46152278822,"before":before,"after":after,"moved_vertices":moved,"max_move_world":max_move,"final_avatar":False}
(p/"fringe_contour_report.json").write_text(json.dumps(report,indent=2))
print(report,flush=True);os._exit(0)
