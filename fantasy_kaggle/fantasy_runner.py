import gc
import subprocess
import sys
from pathlib import Path

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers==0.43.0", "accelerate", "transformers", "ftfy", "imageio-ffmpeg"], check=True)

import torch
from diffusers import WanPipeline
from diffusers.utils import export_to_video

MODEL_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
OUT = Path("/kaggle/working/fantasy_kingdom_test")
OUT.mkdir(parents=True, exist_ok=True)

def run(cmd):
    subprocess.run(cmd, check=True)

def main():
    if not torch.cuda.is_available():
        raise RuntimeError("Kaggle GPU is not enabled.")
    print("GPU:", torch.cuda.get_device_name(0))
    print("VRAM_GB:", round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 2))

    print("Installing/using Wan 2.1 T2V 1.3B; this is a GPU-intensive test.")
    pipe = WanPipeline.from_pretrained(MODEL_ID, torch_dtype=torch.float16)
    pipe.enable_model_cpu_offload()

    hero = (
        "the same young fantasy adventurer in every shot, warm brown skin, "
        "large expressive dark eyes, short tousled black hair, teal-blue hooded tunic, "
        "weathered brown leather belt, small bronze pendant, dark trousers, "
        "simple leather boots, carrying a small ancient crystal"
    )
    scenes = [
        (
            "SCENE 1 — ESTABLISHING THE LOST KINGDOM. "
            "An immense ancient fantasy kingdom in a dramatic mountain valley at night, "
            "towering pale-stone castle with tall spires, clustered medieval rooftops, "
            "waterfalls descending from cliffs, distant mountains under a deep indigo sky, "
            "the sun has mysteriously vanished and the kingdom is lit only by moonlight, "
            "thousands of tiny warm windows, drifting mist, subtle magical particles. "
            "Wide aerial camera slowly glides forward toward the castle. "
            "Premium cinematic 3D animated fantasy feature-film CGI, beautifully art-directed, "
            "expressive stylized realism, detailed materials, physically based lighting, "
            "volumetric moonbeams, rich atmospheric depth, polished studio-quality rendering. "
            "Landscape composition, no text, no lettering, no logo, no watermark."
        ),
        (
            "SCENE 2 — THE HERO FINDS THE CRYSTAL. "
            + hero +
            " kneels beside ancient moss-covered stone ruins in an enchanted forest at night. "
            "He discovers a palm-sized blue crystal glowing inside a carved stone pedestal; "
            "the crystal casts moving cyan light across his face, hands, leaves and wet stones. "
            "His expression changes from fear to wonder. Camera makes a slow cinematic dolly-in "
            "from medium shot to close-up. Keep the hero's face, hairstyle and exact clothing "
            "consistent. Premium cinematic 3D animated fantasy feature-film CGI, expressive "
            "stylized realism, detailed cloth and skin shading, soft volumetric rays, "
            "beautiful depth of field, polished studio-quality rendering. "
            "Landscape composition, no text, no lettering, no logo, no watermark."
        ),
        (
            "SCENE 3 — THE SECRET PORTAL OPENS. "
            + hero +
            " stands before a gigantic ancient circular stone doorway hidden among forest ruins, "
            "holding the same glowing blue crystal at chest height. The crystal activates the "
            "doorway: concentric blue-gold runes of pure abstract light rotate, the stone rings "
            "slowly awaken, and a luminous portal opens to reveal a mysterious floating city "
            "beyond. Leaves and dust lift gently in the magical wind. Camera slowly pulls back "
            "to reveal the enormous portal and the tiny hero. Preserve the same hero design, "
            "clothing and crystal. Premium cinematic 3D animated fantasy feature-film CGI, "
            "expressive stylized realism, epic scale, volumetric light, rich atmospheric depth, "
            "polished studio-quality rendering. "
            "Landscape composition, no text, no lettering, no logo, no watermark."
        )
    ]

    clips = []
    for scene_index, prompt in enumerate(scenes, start=1):
        for part_index in range(2):
            output = OUT / f"scene_{scene_index}_part_{part_index + 1}.mp4"
            camera_note = (
                "Camera movement is slow, fluid and stable; continuous action, "
                "no sudden cuts, no morphing, no flicker."
                if part_index == 0 else
                "Continue the same moment and same scene from a slightly closer camera position; "
                "subtle natural movement, stable character design, no sudden cuts, no morphing, no flicker."
            )
            print(f"GENERATING scene {scene_index}/3 part {part_index + 1}/2")
            result = pipe(
                prompt=prompt + " " + camera_note,
                height=480,
                width=832,
                num_frames=33,
                num_inference_steps=20,
                guidance_scale=5.0,
                generator=torch.Generator(device="cuda").manual_seed(26012026 + scene_index * 100 + part_index),
            )
            export_to_video(result.frames[0], str(output), fps=16)
            if not output.exists() or output.stat().st_size < 100_000:
                raise RuntimeError(f"Generated clip is missing or too small: {output}")
            clips.append(output)
            del result
            gc.collect()
            torch.cuda.empty_cache()

    concat = OUT / "concat.txt"
    concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
    raw = OUT / "fantasy_kingdom_raw.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c", "copy", str(raw)])

    final = OUT / "fantasy_kingdom_test_1080p.mp4"
    run(["ffmpeg", "-y", "-i", str(raw),
         "-vf", "scale=1920:1080:flags=lanczos,fps=24,setsar=1",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(final)])
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration,size",
        "-of", "default=noprint_wrappers=1", str(final)
    ], text=True)
    print("FINAL_VIDEO:", final)
    print("FFPROBE:", probe)
    print("TEST_COMPLETE")
    print("No YouTube upload was performed.")

if __name__ == "__main__":
    main()
