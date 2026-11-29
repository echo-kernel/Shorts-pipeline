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
# Kaggle script kernels expose the selected code file as /kaggle/src/script.py;
# sibling repository files are not guaranteed to be mounted beside it.
# Fetch the companion scene script from this exact repository branch.
import urllib.request
script=WORK / "engine_test.py"
source_url="https://raw.githubusercontent.com/echo-kernel/Shorts-pipeline/blender-kaggle-poc/blender_poc/engine_test.py"
print("Fetching Blender scene script:", source_url)
with urllib.request.urlopen(source_url, timeout=60) as response:
    source=response.read()
if len(source) < 1000:
    raise RuntimeError(f"Downloaded Blender scene script is unexpectedly small: {len(source)} bytes")
script.write_bytes(source)
print(f"Scene script ready: {script} ({len(source)} bytes)")
env=os.environ.copy()
env.setdefault("BLENDER_TEST_FRAMES","120")
subprocess.run([blender,"-b","-t","4","--python",str(script)],check=True,env=env)
if not OUT.exists():
    raise RuntimeError("Blender did not create the expected output folder.")
for p in sorted(OUT.rglob("*")):
    if p.is_file():
        print(f"OUTPUT: {p} ({p.stat().st_size} bytes)")
print("BLENDER POC COMPLETE")
