import os, subprocess, shutil
from pathlib import Path

WORK = Path("/kaggle/working")
OUT = WORK / "blender-engine-poc"
print("BLENDER ENGINE POC - KAGGLE GPU")
print("Installing Blender and FFmpeg...")
subprocess.run(["apt-get","update","-qq"],check=True)
subprocess.run(["apt-get","install","-y","-qq","blender","ffmpeg"],check=True)
blender=shutil.which("blender")
if not blender:
    raise RuntimeError("Blender executable was not found after installation.")
subprocess.run([blender,"--version"],check=True)
print("GPU devices:")
subprocess.run(["nvidia-smi"],check=False)
script=Path(__file__).with_name("engine_test.py")
env=os.environ.copy()
env.setdefault("BLENDER_TEST_FRAMES","120")
subprocess.run([blender,"-b","-t","4","--python",str(script)],check=True,env=env)
if not OUT.exists():
    raise RuntimeError("Blender did not create the expected output folder.")
for p in sorted(OUT.rglob("*")):
    if p.is_file():
        print(f"OUTPUT: {p} ({p.stat().st_size} bytes)")
print("BLENDER POC COMPLETE")
