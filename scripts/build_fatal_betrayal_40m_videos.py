#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Directly concatenate 2 ~20-minute Remotion NVENC episodes into 9x 40-minute MP4s
(no bumper in between) for Fatal Betrayal Files 2026.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PLAN_PATH = Path(r"D:\GPM_YouTube_Studio_Automation\plans\fatal_betrayal_files_2026_seo_plan.json")


def probe_video(path: str) -> dict:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels,time_base:format=duration",
        "-of", "json",
        path,
    ]
    out = json.loads(subprocess.check_output(cmd, text=True))
    v = [s for s in out["streams"] if s["codec_type"] == "video"][0]
    a = [s for s in out["streams"] if s["codec_type"] == "audio"][0]
    return {
        "duration": float(out["format"]["duration"]),
        "v_sig": (v["codec_name"], v["width"], v["height"], v["r_frame_rate"], v["pix_fmt"], v["time_base"]),
        "a_sig": (a["codec_name"], a["sample_rate"], a["channels"]),
    }


def main():
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    out_dir = Path(plan["channel"]["output_videos_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=== 1. Probing 9 source MP4s ===", flush=True)
    sigs = {}
    for ep in plan["episodes"]:
        p = ep["lead_source_mp4"]
        info = probe_video(p)
        sigs[ep["episode_id"]] = info
        print(
            f"  {ep['episode_id']}: {info['duration']/60:.2f}m | V={info['v_sig']} | A={info['a_sig']}",
            flush=True,
        )

    print("\n=== 2. Concatenating 9x 40-minute MP4s (direct join, no bumper) ===", flush=True)
    results = []
    for ep in plan["episodes"]:
        eid = ep["episode_id"]
        tid = ep["tail_episode_id"]
        lead = ep["lead_source_mp4"]
        tail = ep["tail_source_mp4"]
        out_path = Path(ep["video_path"])

        same_sig = (sigs[eid]["v_sig"] == sigs[tid]["v_sig"]) and (sigs[eid]["a_sig"] == sigs[tid]["a_sig"])
        if not same_sig:
            raise RuntimeError(f"Codec mismatch between {eid} and {tid}: {sigs[eid]} vs {sigs[tid]}")

        expected_dur = sigs[eid]["duration"] + sigs[tid]["duration"]
        if out_path.exists() and out_path.stat().st_size > 2_000_000_000:
            check = probe_video(str(out_path))
            if abs(check["duration"] - expected_dur) < 5.0:
                print(f"  [SKIP] {out_path.name} already exists & verified ({check['duration']/60:.2f}m)", flush=True)
                results.append({"order": ep["order"], "file": str(out_path), "duration_min": round(check["duration"]/60, 2), "size_gb": round(out_path.stat().st_size/(1024**3), 2)})
                continue

        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
            lead_esc = lead.replace("\\", "/")
            tail_esc = tail.replace("\\", "/")
            tf.write(f"file '{lead_esc}'\n")
            tf.write(f"file '{tail_esc}'\n")
            list_file = tf.name

        try:
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", list_file,
                "-c", "copy", "-movflags", "+faststart",
                str(out_path),
            ]
            print(f"  [CONCAT {ep['order']}/9] {eid} + {tid} -> {out_path.name} ...", flush=True)
            subprocess.check_call(cmd)
        finally:
            if os.path.exists(list_file):
                os.remove(list_file)

        out_info = probe_video(str(out_path))
        size_gb = round(out_path.stat().st_size / (1024**3), 2)
        dur_min = round(out_info["duration"] / 60.0, 2)
        diff_s = abs(out_info["duration"] - expected_dur)
        print(f"    -> DONE: {dur_min:.2f}m ({size_gb} GB) | diff={diff_s:.2f}s", flush=True)
        if diff_s > 5.0:
            raise RuntimeError(f"Duration mismatch for {out_path.name}: got {out_info['duration']} vs expected {expected_dur}")
        results.append({"order": ep["order"], "file": str(out_path), "duration_min": dur_min, "size_gb": size_gb})

    print("\n=== ALL 9x 40-MINUTE VIDEOS READY ===", flush=True)
    print(json.dumps(results, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
