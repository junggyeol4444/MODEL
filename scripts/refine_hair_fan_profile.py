"""Refine the corrected rear hair silhouette with a continuous fan and tapered ends."""
import bpy, bmesh, math, json, pathlib, os
from mathutils import Vector
from PIL import Image, ImageDraw
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_hair_identified_candidate.blend"))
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
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=h*.72;scene.camera=cam
c=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]+h*.70))
sheet=Image.new("RGB",(1920,1000),"white");draw=ImageDraw.Draw(sheet)
def render(stage):
    for j,ang in enumerate((0,90,180,315)):
        r=math.radians(ang);cam.location=c+Vector((math.sin(r)*h*3,-math.cos(r)*h*3,0));cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
        path=p/f"hair_fan_profile_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{stage} / {ang}",fill="black")
render(0)
# Common continuous lateral warp retains ordering of the already corrected locks.
# Taper each tip around its local cross-section center without changing connectivity.
def smooth(t):
    t=max(0.0,min(1.0,t))
    return t*t*(3-2*t)
mid=(lo[0]+hi[0])/2
changed={}; inventory={}; max_move=0.0
for obj in mesh:
    if not obj.name.startswith("Hair_"): continue
    mat=obj.matrix_world; inv=mat.inverted()
    coords=[mat@v.co for v in obj.data.vertices]
    low=min(q.z for q in coords); high=max(q.z for q in coords); span=high-low
    if span<h*.18 or low>lo[2]+h*.76: continue
    # Shared height-dependent mapping keeps all side-to-side ordering intact.
    # The lower silhouette fans gently and returns towards a pointed tip.
    # All roots remain unchanged; do not move frontal extraction or short crown.
    count=0; root_count=0
    for v,q in zip(obj.data.vertices,coords):
        t=(high-q.z)/span
        if t<=.18: root_count+=1; continue
        global_t=max(0,min(1,(lo[2]+h*.91-q.z)/(h*.40)))
        fan=1+.24*smooth((global_t-.12)/.53)*(1-.60*smooth((global_t-.78)/.22))
        blend=smooth((t-.18)/.35)
        x=mid+(q.x-mid)*(1+(fan-1)*blend)
        # Slightly sharpen the last quarter of each existing lock around its cross-section.
        near=[r.x for r in coords if abs(r.z-q.z)<span*.035]
        center=sum(near)/len(near) if near else q.x
        taper=.28*smooth((t-.72)/.28)
        x-= (q.x-center)*taper
        dx=x-q.x
        if abs(dx)<1e-7: continue
        v.co=inv@(q+Vector((dx,0,0))); count+=1
        max_move=max(max_move,abs(dx))
    obj.data.update()
    if count:
        changed[obj.name]=count
        inventory[obj.name]={"root_vertices_unchanged":root_count,"span":span}
print("DRAPE_PROFILE",inventory,flush=True)
assert changed, "No long hair vertices changed"
assert before==metrics(fringe)
assert all(len(bpy.data.objects[n].data.polygons)==count for n,count in other_counts.items())
render(1);sheet.save(p/"hair_fan_profile_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in mesh:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_hair_fan_profile_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_hair_fan_profile_candidate.blend"))
report={"source_run":46198796262,"drape_profile":inventory,"changed_objects":changed,"max_move_world":max_move,"final_avatar":False}
(p/"hair_fan_profile_report.json").write_text(json.dumps(report,indent=2))
print(report,flush=True);os._exit(0)
