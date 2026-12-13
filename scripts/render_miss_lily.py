#!/usr/bin/env python3
"""Batch-render Miss Lily's idle loop and lip-synced MP4 clips on us-agents.

Uses local Kokoro TTS (af_heart, en-us) + SadTalker (ROCm GPU) + ffmpeg.
Respects the 10 GB MemAvailable floor and pauses if ~/.openclaw/logs/memwatch.pause exists.
Resumable: skips clips that already exist unless --force is passed.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = Path(os.environ.get("VIDEO_TOOLS", str(Path.home() / "video-tools")))
PAUSE_FILE = Path.home() / ".openclaw/logs/memwatch.pause"
MIN_MEM_KB = 10 * 1024 * 1024  # 10 GB floor

VOICE = "af_heart"
TTS_SPEED = "0.95"
SOURCE_IMG = ROOT / "teacher.jpg"
OUT_DIR = ROOT / "videos"

# Exact scripted lines from index.html (text -> clip id)
CLIPS = [
    ("idle", ""),
    ("welcome", "Hi Yasmine! I'm Miss Lily, your math teacher. We can practice measuring, number lines, place value, time, money, shapes, and more. Tap the microphone and tell me what you want to practice today!"),
    ("greeting", "Hi Yasmine! I'm Miss Lily. Ready to do some fun math together? Tap the button and tell me what you'd like to practice!"),
    ("help_stuck", "It's okay to feel stuck! Let's look at the problem together. Can you tell me what you think the first step is?"),
    ("heard_fallback", 'I heard you! Try saying "practice measuring", "place value", "time", or "money".'),
    ("next_topic", "What would you like to practice next?"),
    ("earned_star", "You earned a star!"),
    ("camera_ready", "Show me your work on the camera. When you are ready, tap capture."),
    ("camera_unavailable", "Camera not available. You can still tell me your answer."),
    ("camera_captured", "I can see your work. Tell me what you got."),
    ("focus_reminder", "Hey Yasmine, eyes on the work please!"),
    # Feedback lead-ins (chained seamlessly before explanations)
    ("fb_great", "Great job!"),
    ("fb_not_quite", "Not quite."),
    ("fb_correct", "Correct!"),
    ("fb_try_again", "Try again."),
    # Topic intros
    ("intro_measuring", "Let's practice measuring length! Remember, we use centimeters and inches, and we estimate first."),
    ("intro_numberline", "Number lines help us see addition and subtraction. Let's jump along the line!"),
    ("intro_barmodel", "Bar models help us see the parts and the whole. Let's draw with our minds!"),
    ("intro_addsub", "Let's practice adding and subtracting. You're getting so good at this!"),
    ("intro_wordproblems", "Word problems are like little stories with numbers. Let's solve them!"),
    ("intro_placevalue", "Place value helps us understand big numbers. Hundreds, tens, and ones!"),
    ("intro_time", "Let's learn about telling time on the clock!"),
    ("intro_money", "Money math is fun! We use dollars and cents."),
    ("intro_shapes", "Shapes are all around us. Let's learn about sides and corners!"),
    ("intro_skipcount", "Skip counting helps us count faster. By twos, fives, and tens!"),
    ("intro_default", "Let's practice!"),
    # Problem explanations (all 23 unique explanations)
    ("exp_01", "A skateboard is roughly the length of a small child standing, so about 3 feet is the best estimate!"),
    ("exp_02", "If each paper clip is 1 cm and it takes 5 of them, the sticker is 5 centimeters long!"),
    ("exp_03", "4 + 3 = 7. You land on 7!"),
    ("exp_04", "8 + 5 = 13. The whole is 13 apples."),
    ("exp_05", "23 + 15 = 38."),
    ("exp_06", "40 - 12 = 28."),
    ("exp_07", "35 + 12 = 47. Maya has 47 stickers!"),
    ("exp_08", "60 - 15 = 45. There are 45 crayons left."),
    ("exp_09", "The 4 is in the hundreds place, so its value is 400!"),
    ("exp_10", "250 has 25 tens. 25 × 10 = 250."),
    ("exp_11", "3 hundreds is 300, 5 tens is 50, 2 ones is 2. 300 + 50 + 2 = 352."),
    ("exp_12", "Both have 4 hundreds. 476 has more tens (7 > 6), so 476 is greater."),
    ("exp_13", "When the minute hand is on 12 and the hour hand is on 3, it is 3 o'clock!"),
    ("exp_14", "There are 60 minutes in one hour."),
    ("exp_15", "30 minutes after 2:00 is 2:30."),
    ("exp_16", "3 dimes = 30 cents, 2 nickels = 10 cents. Total 40 cents."),
    ("exp_17", "4 quarters = $1.00, 9 dimes = $0.90. Quarters are worth more."),
    ("exp_18", "100 cents - 75 cents = 25 cents change."),
    ("exp_19", "A triangle has 3 sides and 3 corners!"),
    ("exp_20", "A square has 4 equal sides and 4 right angles."),
    ("exp_21", "Two equal parts of a circle are called halves. You have 2 halves."),
    ("exp_22", "Skip counting by 2s: after 8 comes 10!"),
    ("exp_23", "Skip counting by 5s: after 20 comes 25!"),
    ("exp_24", "4 × 5 = 20. You can count 5, 10, 15, 20."),
]

def spoken_text(text: str) -> str:
    """Clean math symbols so Kokoro pronounces them naturally."""
    return (text
            .replace(" × ", " times ")
            .replace(" + ", " plus ")
            .replace(" - ", " minus ")
            .replace(" = ", " equals ")
            .replace("(7 > 6)", "since 7 is greater than 6")
            .replace("1 cm", "1 centimeter")
            .replace("$1.00", "one dollar")
            .replace("$0.90", "ninety cents"))

def mem_available_kb() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])
    return 0

def wait_for_ram():
    while PAUSE_FILE.exists() or mem_available_kb() < MIN_MEM_KB:
        print(f"[wait] MemAvailable={mem_available_kb()//1024} MB or pause active; sleeping 30s", flush=True)
        time.sleep(30)

def run(cmd, cwd=None, env=None):
    subprocess.run(cmd, cwd=cwd, env=env, check=True)

def synth_wav(text: str, out_wav: Path):
    if not text:
        # 4.0s silence for natural blinking/breathing idle loop
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anoisesrc=d=4.0:c=pink:r=24000:a=0.0005", "-ac", "1", "-ar", "24000", str(out_wav)])
        return
    clean = spoken_text(text)
    code = f"""
import soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro({str(TOOLS / 'models/kokoro/kokoro-v1.0.onnx')!r}, {str(TOOLS / 'models/kokoro/voices-v1.0.bin')!r})
samples, sr = k.create({clean!r}, voice={VOICE!r}, speed={float(TTS_SPEED)!r}, lang='en-us')
sf.write({str(out_wav)!r}, samples, sr)
"""
    raw_wav = out_wav.with_suffix(".raw.wav")
    run([str(TOOLS / "tts-env/bin/python"), "-c", code.replace(str(out_wav), str(raw_wav))])
    # Add tiny 0.15s lead/tail pad and normalize loudness
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_wav),
         "-af", "adelay=150|150,apad=pad_dur=0.2,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ar", "24000", "-ac", "1", str(out_wav)])

def render_clip(clip_id: str, text: str, force: bool = False):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUT_DIR / f"{clip_id}.mp4"
    if out_mp4.exists() and out_mp4.stat().st_size > 10_000 and not force:
        print(f"[skip] {clip_id}.mp4 already exists", flush=True)
        return
    wait_for_ram()
    t0 = time.time()
    print(f"[render] {clip_id} ...", flush=True)
    with tempfile.TemporaryDirectory(prefix=f"lily_{clip_id}_") as td:
        td_path = Path(td)
        wav = td_path / "audio.wav"
        synth_wav(text, wav)
        res_dir = td_path / "sadtalker"
        env = {**os.environ, "PYTORCH_ALLOC_CONF": "expandable_segments:True", "MIOPEN_FIND_MODE": "FAST"}
        run([
            str(TOOLS / "env/bin/python"), "inference.py",
            "--driven_audio", str(wav),
            "--source_image", str(SOURCE_IMG),
            "--result_dir", str(res_dir),
            "--still", "--preprocess", "full", "--size", "256", "--batch_size", "1"
        ], cwd=TOOLS / "SadTalker", env=env)
        vids = sorted(res_dir.glob("*.mp4"))
        if not vids:
            raise RuntimeError(f"SadTalker produced no mp4 for {clip_id}")
        raw_mp4 = vids[-1]
        if clip_id == "idle":
            # Silent web-optimized idle loop
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_mp4),
                 "-vf", "scale=480:480:flags=lanczos,unsharp=3:3:0.4",
                 "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "26",
                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)])
        else:
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_mp4), "-i", str(wav),
                 "-map", "0:v:0", "-map", "1:a:0",
                 "-vf", "scale=480:480:flags=lanczos,unsharp=3:3:0.4",
                 "-c:v", "libx264", "-preset", "medium", "-crf", "26",
                 "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-ar", "44100",
                 "-movflags", "+faststart", "-shortest", str(out_mp4)])
    print(f"[done] {clip_id}.mp4 ({out_mp4.stat().st_size//1024} KB) in {time.time()-t0:.1f}s", flush=True)

def write_manifest():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clips_map = {}
    ready = []
    for cid, text in CLIPS:
        mp4 = OUT_DIR / f"{cid}.mp4"
        if mp4.exists() and mp4.stat().st_size > 10_000:
            ready.append(cid)
            if text:
                clips_map[text] = f"videos/{cid}.mp4"
    manifest = {
        "voice": VOICE,
        "idle": "videos/idle.mp4" if (OUT_DIR / "idle.mp4").exists() else None,
        "clips": clips_map,
        "ready_count": len(ready),
        "total_count": len(CLIPS),
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

def git_push_progress(msg: str):
    run(["git", "add", "teacher.jpg", "index.html", "videos", "scripts", "server", "LIVE_STREAMING_SIMLI.md"], cwd=ROOT)
    st = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True)
    if not st.stdout.strip():
        return
    run(["git", "commit", "-m", msg], cwd=ROOT)
    run(["git", "push", "origin", "main"], cwd=ROOT)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="Comma-separated clip IDs to render")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--auto-push", action="store_true", help="Commit and push to origin/main when done")
    args = ap.parse_args()
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    for cid, text in CLIPS:
        if only and cid not in only:
            continue
        render_clip(cid, text, force=args.force)
        write_manifest()
    write_manifest()
    if args.auto_push:
        git_push_progress("Add pre-rendered lip-synced Miss Lily video clips")

if __name__ == "__main__":
    main()
