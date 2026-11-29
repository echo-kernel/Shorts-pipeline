# Blender Kaggle GPU Proof of Concept

This is an isolated evaluation branch. It does not modify the production Wan 2.1 pipeline.

## Test
- Procedural four-stroke single-cylinder engine cutaway.
- Animated piston, connecting rod, crankshaft, flywheel and intake/exhaust valves.
- 120 frames at 24 fps (5 seconds), 720x1280 portrait.
- Eevee render timing and optional Cycles GPU timing.
- FFmpeg MP4 output and benchmark JSON.

## Run on Kaggle
1. Create a new Kaggle notebook using the code in `engine_test.py` (or clone this branch).
2. Enable GPU and Internet.
3. Install Blender and FFmpeg:
   `!apt-get update -qq && apt-get install -y blender ffmpeg`
4. Run:
   `!blender -b -t 4 --python engine_test.py`
5. Download `/kaggle/working/blender-engine-poc/`.

This test deliberately uses a short 5-second render first. It does not submit or publish a YouTube video.
