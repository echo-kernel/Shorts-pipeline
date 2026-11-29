import bpy, math, os, time, json, shutil, subprocess
from mathutils import Vector
from pathlib import Path

OUT = Path("/kaggle/working/blender-engine-poc")
FRAMES = int(os.getenv("BLENDER_TEST_FRAMES", "120"))
FPS = 24
OUT.mkdir(parents=True, exist_ok=True)

# Reset scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
    pass

def mat(name, color, metallic=0.0, rough=0.35):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    return m

steel = mat("Brushed steel", (0.34, 0.42, 0.50), 0.82, 0.24)
dark = mat("Engine block graphite", (0.055, 0.075, 0.095), 0.72, 0.3)
alum = mat("Machined aluminium", (0.68, 0.73, 0.77), 0.78, 0.2)
copper = mat("Copper alloy", (0.62, 0.23, 0.09), 0.7, 0.25)
red = mat("Combustion indicator", (0.95, 0.18, 0.045), 0.15, 0.28)
glass = mat("Cutaway glass", (0.08, 0.28, 0.38), 0.35, 0.18)

def cube(name, loc, scale, material, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Precision edge bevel","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def cylinder(name, loc, radius, depth, material, axis="Z", vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    if axis=="Y": o.rotation_euler[0]=math.pi/2
    elif axis=="X": o.rotation_euler[1]=math.pi/2
    bevel=o.modifiers.new("Machined edges","BEVEL"); bevel.width=0.025; bevel.segments=2
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def link_between(name, a, b, radius, material):
    mid=(Vector(a)+Vector(b))*0.5
    vec=Vector(b)-Vector(a)
    o=cylinder(name, mid, radius, vec.length, material)
    o.rotation_mode="QUATERNION"
    o.rotation_quaternion=vec.to_track_quat("Z","Y")
    return o

# Engine block and cutaway structure
cube("Lower crankcase", (0,0,-1.45), (3.4,1.5,1.0), dark, .12)
cube("Left block rail", (-1.35,0,0.15), (.45,1.35,3.0), dark)
cube("Right block rail", (1.35,0,0.15), (.45,1.35,3.0), dark)
cube("Rear block wall", (0,.52,.1), (2.35,.22,2.75), dark)
cube("Cylinder head", (0,0,1.82), (2.65,1.45,.52), steel, .1)
# Cylinder liner
liner=cylinder("Cylinder liner", (0,0,.25), .79, 2.45, alum)
liner.scale.y=0.78
# Piston body and rings
piston=cylinder("Moving piston", (0,0,.25), .68,.48, alum)
piston.scale.y=.78
rings=[]
for z in (.39,.47,.55):
    r=cylinder("Piston compression ring", (0,0,z), .69,.035, copper)
    r.scale.y=.78
    rings.append((r, z-.25))
# Crankshaft and crank webs
crank_center=Vector((0,0,-1.72))
mainshaft=cylinder("Crankshaft main journal", (0,0,-1.72), .19,2.7,steel,"Y")
web1=cylinder("Crank web near", (-.48,0,-1.72), .42,.16,steel,"Y")
web2=cylinder("Crank web far", (.48,0,-1.72), .42,.16,steel,"Y")
# Crankpin and connecting rod animated around the shaft axis (Y)
crankpin=cylinder("Crankpin", (0,0,-1.72), .15,.95,copper,"Y")
rod=link_between("Connecting rod", (0,0,.05),(0,0,-1.72),.105,steel)
small_end=cylinder("Wrist pin", (0,0,.05), .16,.95,copper,"Y")
big_end=cylinder("Big end bearing", (0,0,-1.72), .22,.95,alum,"Y")
# Valve guides and two valves
valves=[]
for x in (-.48,.48):
    guide=cylinder("Valve guide", (x,0,2.08), .13,.52, dark)
    stem=cylinder("Intake/exhaust valve stem", (x,0,1.92), .065,.75,alum)
    head=cylinder("Valve head", (x,0,1.53), .19,.09,copper)
    valves.append((stem,head))
# Camshaft across head with lobes
cam=cylinder("Camshaft", (0,.0,2.45), .13,2.2,steel,"Y")
for x in (-.48,.48):
    lobe=cylinder("Cam lobe", (x,0,2.45), .23,.18,copper,"Y")
    lobe.rotation_euler[1]=math.radians(25)

# Flywheel
flywheel=cylinder("Flywheel", (0,.0,-1.72), .68,.22,steel,"Y")
# Front-facing detail bolts
for i in range(12):
    ang=2*math.pi*i/12
    cylinder("Flywheel bolt", (.52*math.cos(ang),-.14,-1.72+.52*math.sin(ang)),.035,.035,alum,"Y",16)

# Small combustion visualization dome
comb=cylinder("Combustion pulse", (0,0,1.12), .48,.08,red)
comb.scale.y=.75
comb.hide_render=True
comb.keyframe_insert(data_path="hide_render",frame=1)
comb.hide_render=False
comb.keyframe_insert(data_path="hide_render",frame=25)
comb.hide_render=True
comb.keyframe_insert(data_path="hide_render",frame=42)

# Animate a complete four-stroke cycle over 2 crankshaft revolutions.
# Piston displacement follows slider-crank kinematics.
r=0.62; L=1.62; z_top=.85
for f in range(1,FRAMES+1,2):
    theta=2*math.pi*2*(f-1)/(FRAMES-1)
    z=z_top-r*(1-math.cos(theta)) - (L-math.sqrt(max(.001,L*L-(r*math.sin(theta))**2)))
    piston.location=(0,0,z)
    piston.keyframe_insert(data_path="location",frame=f)
    for ring, ring_offset in rings:
        ring.location.z=z+ring_offset
        ring.keyframe_insert(data_path="location",frame=f)
    pin=(r*math.sin(theta),0,-1.72+r*math.cos(theta))
    crankpin.location=pin; crankpin.keyframe_insert(data_path="location",frame=f)
    big_end.location=pin; big_end.keyframe_insert(data_path="location",frame=f)
    small=(0,0,z-.23)
    small_end.location=small; small_end.keyframe_insert(data_path="location",frame=f)
    vec=Vector(pin)-Vector(small)
    rod.location=(Vector(pin)+Vector(small))*0.5
    rod.rotation_mode="QUATERNION"; rod.rotation_quaternion=vec.to_track_quat("Z","Y")
    rod.keyframe_insert(data_path="location",frame=f)
    rod.keyframe_insert(data_path="rotation_quaternion",frame=f)
    crankshaft_angle=theta
    for ob in (web1,web2,flywheel):
        ob.rotation_euler[1]=theta
        ob.keyframe_insert(data_path="rotation_euler",frame=f)
    # Valve timing: intake open during first quarter, exhaust near final quarter.
    phase=(theta%(2*math.pi))/(2*math.pi)
    intake_open=0.12 <= phase <= 0.36
    exhaust_open=0.64 <= phase <= 0.88
    for idx,(stem,head) in enumerate(valves):
        opened=intake_open if idx==0 else exhaust_open
        dz=-.18 if opened else 0.0
        stem.location.z=1.92+dz; stem.keyframe_insert(data_path="location",frame=f)
        head.location.z=1.53+dz; head.keyframe_insert(data_path="location",frame=f)

# Smooth interpolation
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation="BEZIER"

# Labels are intentionally omitted: the render is clean technical CGI.
# Ground plane and studio environment
cube("Studio plinth", (0,0,-2.32),(5.2,3.0,.18),dark,.08)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-2.43))
floor=bpy.context.object; floor.name="Studio floor"; floor.data.materials.append(mat("Floor",(0.018,.027,.04),.25,.42))
# Camera
bpy.ops.object.camera_add(location=(5.5,-10.5,3.1))
camobj=bpy.context.object; camobj.name="Hero camera"
target=Vector((0,0,.1)); camobj.rotation_euler=(target-camobj.location).to_track_quat("-Z","Y").to_euler()
camobj.data.type="ORTHO"; camobj.data.ortho_scale=6.6
bpy.context.scene.camera=camobj
# Subtle camera push-in
camobj.data.keyframe_insert(data_path="ortho_scale",frame=1)
camobj.data.ortho_scale=5.9; camobj.data.keyframe_insert(data_path="ortho_scale",frame=FRAMES)
# Lighting
def area(name, loc, power, size, color, target):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o=bpy.context.object; o.name=name; o.data.energy=power; o.data.shape="DISK"; o.data.size=size; o.data.color=color
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
area("Key softbox",(4,-5,7),1500,5,(.72,.84,1),(0,0,0))
area("Warm rim",(-4,2,4),1900,4,(1,.48,.24),(0,0,0))
area("Front fill",(0,-4,1),700,3,(.45,.68,1),(0,0,0))

scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if bpy.app.version >= (4,2,0) else "BLENDER_EEVEE"
scene.render.resolution_x=720
scene.render.resolution_y=1280
scene.render.resolution_percentage=100
scene.render.fps=FPS
scene.frame_start=1; scene.frame_end=FRAMES
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.render.film_transparent=False
scene.view_settings.view_transform="AgX"
scene.world.color=(.025,.025,.025)
scene.camera.data.lens=50
scene.render.filepath=str(OUT/"frame_")
scene.render.image_settings.color_depth="8"
# GPU preference where available; Eevee benchmark records actual runtime.
try:
    prefs=bpy.context.preferences
    prefs.addons["cycles"].preferences.get_devices()
except Exception:
    pass

def encode_sequence(prefix, output_name):
    frames=sorted(OUT.glob(f"{prefix}_*.png"))
    print(f"{prefix}: found {len(frames)} rendered frames")
    if not frames:
        return False
    # Encode immediately after each pass so a later optional pass cannot
    # prevent the already-rendered primary video from being created.
    pattern=str(OUT/(prefix+"_%04d.png"))
    target=OUT/output_name
    cmd=["ffmpeg","-y","-framerate",str(FPS),"-start_number","1","-i",pattern,
         "-frames:v",str(len(frames)),"-c:v","libx264","-preset","fast",
         "-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
    try:
        subprocess.run(cmd,check=True)
        if target.exists() and target.stat().st_size > 10000:
            print(f"VIDEO_READY {target} ({target.stat().st_size} bytes)")
            return True
        print(f"ERROR: encoded video missing or too small: {target}")
    except Exception as e:
        print(f"VIDEO_ENCODING_ERROR {output_name}: {e!r}")
    return False

def render_engine(engine_name, gpu=False):
    scene.render.engine=engine_name
    if engine_name=="CYCLES":
        scene.cycles.samples=24
        scene.cycles.use_denoising=True
        scene.cycles.device="GPU" if gpu else "CPU"
        try:
            cprefs=bpy.context.preferences.addons["cycles"].preferences
            cprefs.compute_device_type="OPTIX"
            cprefs.get_devices()
            for device in cprefs.devices: device.use=True
        except Exception as e:
            print("Cycles GPU setup note:",e)
    start=time.time()
    scene.frame_set(1)
    prefix="eevee" if engine_name.startswith("BLENDER_EEVEE") else "cycles"
    scene.render.filepath=str(OUT/(prefix+"_"))
    bpy.ops.render.render(animation=True)
    elapsed=time.time()-start
    encoded=encode_sequence(prefix, f"blender_engine_{prefix}.mp4")
    return elapsed, encoded

results={"blender_version":bpy.app.version_string,"gpu":os.getenv("NVIDIA_VISIBLE_DEVICES","unknown"),"frames":FRAMES,"resolution":"720x1280","fps":FPS}
# Eevee is the primary render. Encode it immediately before attempting Cycles.
try:
    results["eevee_seconds"], results["eevee_video_created"] = render_engine(
        "BLENDER_EEVEE_NEXT" if bpy.app.version >= (4,2,0) else "BLENDER_EEVEE")
except Exception as e:
    results["eevee_error"]=repr(e)
    print("EEVEE_RENDER_ERROR",repr(e))

# Cycles GPU remains an optional benchmark; it cannot erase the Eevee MP4.
try:
    results["cycles_gpu_seconds"], results["cycles_video_created"] = render_engine("CYCLES",gpu=True)
except Exception as e:
    results["cycles_gpu_error"]=repr(e)
    print("CYCLES_RENDER_ERROR",repr(e))

# Always write a result manifest, even when one or both render passes fail.
results["files"]=[{"name":p.name,"bytes":p.stat().st_size} for p in sorted(OUT.iterdir()) if p.is_file()]
(OUT/"benchmark.json").write_text(json.dumps(results,indent=2))
print("BLENDER_POC_RESULTS",json.dumps(results))
print("OUTPUT_DIR",OUT)
print("OUTPUT_FILES",json.dumps(results["files"]))
