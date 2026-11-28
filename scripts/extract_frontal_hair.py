"""Extract the existing frontal fringe surface; reproject original neutral face texture."""
import bpy, numpy as np, pathlib, math, json, os, base64, io
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFilter
p=pathlib.Path("output").resolve()
bpy.ops.wm.open_mainfile(filepath=str(p/"base/xuanyuan_face_seam_candidate.blend"))
body=next(o for o in bpy.context.scene.objects if o.type=="MESH" and not o.name.startswith("Hair_"))
hair=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("Hair_")]
m=body.data; M=body.matrix_world.copy()
a=np.array([tuple(M@v.co) for v in m.vertices])
lo=a.min(0);hi=a.max(0);h=hi[2]-lo[2];cx=(lo[0]+hi[0])/2
assert h>1
uv=m.uv_layers.active;orig=uv.name
mat=m.materials[0];nt=mat.node_tree;bs=nt.nodes.get("Principled BSDF")
tex=next(n for n in nt.nodes if n.type=="TEX_IMAGE" and n.image)
im=tex.image;w,hh=im.size;ch=im.channels
pix=np.empty(w*hh*ch,np.float32);im.pixels.foreach_get(pix);pix=pix.reshape(hh,w,ch)
uvs=np.array([tuple(l.uv) for l in uv.data]);vid=np.array([l.vertex_index for l in m.loops])
colors=pix[np.clip((uvs[:,1]*(hh-1)).round().astype(int),0,hh-1),np.clip((uvs[:,0]*(w-1)).round().astype(int),0,w-1),:3]
# Coordinates in the neutral expression panel of the user's original
# 78be861f... image, cropped from the 1408x1056 review frame (385,703,483,824).
# Embedded JPEG is a small derived reference, NOT an original file.
ref64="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"
import hashlib
expected="0c3c1a78c74bf3d382caa81130a15496e9b34f22f5441700658a6206379f06b7"
# Recover the single missing character only when decoded bytes match original hash.
if len(ref64)==2331:
    import string
    alphabet=string.ascii_letters+string.digits+"+/"
    found=None
    for i in range(len(ref64)):
        for c in alphabet:
            trial=ref64[:i]+c+ref64[i:]
            if hashlib.sha256(base64.b64decode(trial)).hexdigest()==expected:
                found=trial;break
        if found:break
    assert found,"Original reference bytes could not be recovered"
    ref64=found
assert hashlib.sha256(base64.b64decode(ref64)).hexdigest()==expected

ref=Image.open(io.BytesIO(base64.b64decode(ref64))).convert("RGB").resize((512,632),Image.Resampling.LANCZOS)
mask=Image.new("L",ref.size);d=ImageDraw.Draw(mask)
# Feathered mask follows visible skin and eyes, excludes outer hair and collar.
d.polygon([(150,218),(220,185),(310,175),(389,218),(398,308),(380,420),(334,484),(262,529),(198,493),(154,420),(133,323)],fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(12));ref.putalpha(mask);ref.save(p/"neutral_face_reference.png")
# Split dark frontal hair polygons by existing UV and location, without creating
# any invented geometry or deleting polygons from the combined model.
split=[]
for f in m.polygons:
    q=a[list(f.vertices)].mean(0);z=(q[2]-lo[2])/h
    col=colors[list(f.loop_indices)].mean(0)
    if z>.916 and q[1]<(lo[1]+hi[1])/2 and abs(q[0]-cx)<.09*h and max(col)<.17:
        split.append(f.index)
assert 20<len(split)<len(m.polygons)*.2,(len(split),len(m.polygons))
# Build an actual texture projection in the original UV atlas, using first-hit
# surface visibility and the original neutral face art.
tree=BVHTree.FromPolygons([Vector(v) for v in a],[tuple(f.vertices) for f in m.polygons])
weight=m.color_attributes.new(name="NeutralFaceWeight",type="FLOAT_COLOR",domain="POINT")
def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
nvis=0
for v in m.vertices:
    x,y,z=a[v.index];r=(z-lo[2])/h
    s=0.
    if abs(x-cx)<.065*h and .85<r<.95:
        hit=tree.ray_cast(Vector((x,lo[1]-h,z)),Vector((0,1,0)))[0]
        if hit is not None:
            s=smooth(1-abs(hit.y-y)/(.012*h))*smooth((r-.85)/.012)*smooth((.95-r)/.01)
            s*=smooth((.065*h-abs(x-cx))/(.015*h))
    weight.data[v.index].color=(s,s,s,1)
    nvis+=s>.2
assert nvis>30
uv2=m.uv_layers.new(name="NeutralFaceProjection")
for i,l in enumerate(m.loops):
    x,y,z=a[l.vertex_index]
    # Eye height 0.919 and chin 0.875 in latest actual render.
    u=.51+(x-cx)/(.122*h)
    vv=1-(.475+(.919-(z-lo[2])/h)*(.351/.044))
    uv2.data[i].uv=(u,vv)
m.uv_layers.active=m.uv_layers[orig];m.uv_layers[orig].active_render=True
# Before and after renders from identical close-up cameras.
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=8
scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.view_settings.view_transform="Standard"
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=h*.205;scene.camera=cam
c=Vector((cx,(lo[1]+hi[1])/2,lo[2]+h*.91))
sheet=Image.new("RGB",(1920,1000),"white");draw=ImageDraw.Draw(sheet)
def render(stage):
    for j,ang in enumerate((0,45,90,315)):
        r=math.radians(ang);cam.location=c+Vector((math.sin(r)*h*3,-math.cos(r)*h*3,0));cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
        path=p/f"fringe_{stage}_{ang}.png";scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(path).convert("RGB"),(480*j,500*stage));draw.text((480*j+5,500*stage+483),f"{'AFTER' if stage else 'BEFORE'} {ang}",fill="black")
render(0)
nodes=nt.nodes;links=nt.links
u0=nodes.new("ShaderNodeUVMap");u0.uv_map=orig;links.new(u0.outputs[0],tex.inputs["Vector"])
u1=nodes.new("ShaderNodeUVMap");u1.uv_map=uv2.name
t=nodes.new("ShaderNodeTexImage");t.image=bpy.data.images.load(str(p/"neutral_face_reference.png"));t.extension="CLIP";links.new(u1.outputs[0],t.inputs["Vector"])
attr=nodes.new("ShaderNodeVertexColor");attr.layer_name=weight.name
mul=nodes.new("ShaderNodeMath");mul.operation="MULTIPLY";links.new(attr.outputs["Color"],mul.inputs[0]);links.new(t.outputs["Alpha"],mul.inputs[1])
mix=nodes.new("ShaderNodeMixRGB");links.new(mul.outputs[0],mix.inputs[0]);links.new(tex.outputs["Color"],mix.inputs[1]);links.new(t.outputs["Color"],mix.inputs[2])
em=nodes.new("ShaderNodeEmission");links.new(mix.outputs[0],em.inputs["Color"]);out=nodes.get("Material Output");links.new(em.outputs[0],out.inputs["Surface"])
baked=bpy.data.images.new("NeutralFaceAtlas",width=max(1024,w),height=max(1024,hh),alpha=True)
target=nodes.new("ShaderNodeTexImage");target.image=baked
for n in nodes:n.select=False
target.select=True;nodes.active=target
for o in scene.objects:o.select_set(False)
body.select_set(True);bpy.context.view_layer.objects.active=body
scene.cycles.device="CPU";scene.render.bake.margin=4
bpy.ops.object.bake(type="EMIT")
baked.filepath_raw=str(p/"neutral_face_atlas.png");baked.file_format="PNG";baked.save();baked.pack()
newmat=bpy.data.materials.new("OriginalAtlas_NeutralFaceProjection");newmat.use_nodes=True;nn=newmat.node_tree
tn=nn.nodes.new("ShaderNodeTexImage");tn.image=baked
un=nn.nodes.new("ShaderNodeUVMap");un.uv_map=orig;nn.links.new(un.outputs[0],tn.inputs["Vector"]);nn.links.new(tn.outputs["Color"],nn.nodes.get("Principled BSDF").inputs["Base Color"]);nn.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.8
m.materials.clear();m.materials.append(newmat);m.uv_layers.remove(uv2);m.color_attributes.remove(weight)
# Preserve every original polygon exactly once by separating the selected
# actual face subset. Boundaries remain open and require future reconstruction.
total=len(m.polygons);selected=set(split)
import bmesh
fringe=body.copy();fringe.data=body.data.copy();bpy.context.collection.objects.link(fringe)
def partition(obj, keep):
    bm=bmesh.new();bm.from_mesh(obj.data);bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f.index in selected)!=keep],context="FACES")
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")
    bm.to_mesh(obj.data);bm.free();obj.data.update()
partition(fringe,True);partition(body,False)
fringe.name="Hair_Frontal_Extracted";fringe.data.name="FrontalHair_OriginalSurface"
assert len(body.data.polygons)+len(fringe.data.polygons)==total
render(1);sheet.save(p/"fringe_comparison.png")
bpy.data.objects.remove(cam,do_unlink=True)
for o in scene.objects:o.select_set(False)
for o in [body,fringe]+hair:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(p/"xuanyuan_fringe_candidate.glb"),export_format="GLB",use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"xuanyuan_fringe_candidate.blend"))
report={"source_run":46139247059,"fringe_faces":len(fringe.data.polygons),"combined_original_faces":total,"visible_face_vertices":int(nvis),"hair_objects":len(hair)+1,"limitations":["extracted fringe is open surface and not yet riggable","face projection does not create independent eyes or mouth","not final avatar"],"final_avatar":False}
(p/"fringe_report.json").write_text(json.dumps(report,indent=2));print(report,flush=True);os._exit(0)
