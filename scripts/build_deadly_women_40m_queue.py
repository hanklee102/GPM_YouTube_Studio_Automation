#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Splice 6 unique ~40-minute videos for Deadly Women Vault 2026 (UCELg_XYnrkj-2i7WcyYtWMA)
using FFmpeg stream-copy (Lead Episode ~20m + 3s bumper + Unique Tail Episode ~20m),
with 0% duplicate footage across the channel, and generate upload_queue_6_episodes.json.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PKG_ROOT = Path(r"d:\True_Crime_Documentary_Full_Package")
AUTO_ROOT = Path(r"d:\GPM_YouTube_Studio_Automation")
SEO_JSON = AUTO_ROOT / "branding_proposals" / "niche_1_deadly_women" / "seo_metadata_6_episodes.json"
QUEUE_JSON = AUTO_ROOT / "branding_proposals" / "niche_1_deadly_women" / "upload_queue_6_episodes.json"

OUT_CHANNEL = Path(r"C:\Users\hanh\Videos\Deadly_Women_Vault_2026")
VIDEOS_DIR = OUT_CHANNEL / "videos"
THUMBS_DIR = OUT_CHANNEL / "thumbnails"
BUMPER_PATH = PKG_ROOT / "channels" / "Cold_Case_Detective_TV" / "videos" / "next_case_bumper.mp4"

# 6 unique tail episodes (0% overlap with leads or each other or Cold_Case_Detective_TV)
TAIL_MAP = {
    "S14E07": "S13E02",
    "S14E16": "S13E03",
    "S14E02": "S13E04",
    "S14E12": "S13E05",
    "S13E06": "S13E07",
    "S13E13": "S13E08",
}


def get_duration(fp: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(fp),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def main():
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    THUMBS_DIR.mkdir(parents=True, exist_ok=True)
    assert BUMPER_PATH.exists(), f"Missing bumper: {BUMPER_PATH}"

    seo_data = json.loads(SEO_JSON.read_text(encoding="utf-8"))
    queue_episodes = []

    for ep in seo_data["episodes"]:
        ep_id = ep["episode_id"]
        tail_id = TAIL_MAP[ep_id]
        lead_file = Path(ep["lead_file"])
        tail_file = PKG_ROOT / "episodes" / tail_id / "video_xuat" / f"Forensic_Files_{tail_id}_Remotion_NVENC.mp4"
        src_thumb = Path(ep["existing_thumbnail"])

        assert lead_file.exists(), f"Missing lead: {lead_file}"
        assert tail_file.exists(), f"Missing tail: {tail_file}"
        assert src_thumb.exists(), f"Missing thumb: {src_thumb}"

        out_video = VIDEOS_DIR / f"Deadly_Women_0{ep['order']}_{ep_id}_{tail_id}_40m.mp4"
        out_thumb = THUMBS_DIR / f"Deadly_Women_0{ep['order']}_{ep_id}_1280x720.jpg"
        shutil.copy2(src_thumb, out_thumb)

        if not out_video.exists() or out_video.stat().st_size < 1_000_000_000:
            concat_txt = VIDEOS_DIR / f"_concat_0{ep['order']}.txt"
            concat_txt.write_text(
                f"file '{lead_file.resolve()}'\n"
                f"file '{BUMPER_PATH.resolve()}'\n"
                f"file '{tail_file.resolve()}'\n",
                encoding="utf-8",
            )
            print(f"[{ep['order']}/6] Splicing {ep_id} + {tail_id} -> {out_video.name} ...")
            res = subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "concat", "-safe", "0",
                    "-i", str(concat_txt),
                    "-c", "copy",
                    "-movflags", "+faststart",
                    str(out_video),
                ],
                capture_output=True,
                text=True,
            )
            if concat_txt.exists():
                concat_txt.unlink()
            if res.returncode != 0:
                raise RuntimeError(f"FFmpeg failed for {ep_id}: {res.stderr}")
        else:
            print(f"[{ep['order']}/6] Already exists: {out_video.name}")

        dur_s = get_duration(out_video)
        size_gb = out_video.stat().st_size / (1024 ** 3)
        print(f"    OK: {out_video.name} | {dur_s/60:.1f} min | {size_gb:.2f} GB")

        item = dict(ep)
        item["tail_episode_id"] = tail_id
        item["tail_file"] = str(tail_file.resolve())
        item["video_path"] = str(out_video.resolve())
        item["thumbnail_path"] = str(out_thumb.resolve())
        item["duration_seconds"] = round(dur_s, 1)
        item["duration_min"] = round(dur_s / 60.0, 1)
        item["size_gb"] = round(size_gb, 2)
        item["status"] = "pending"
        item["published_url"] = None
        item["published_at"] = None
        queue_episodes.append(item)

    payload = {
        "channel_name": seo_data["channel_name"],
        "channel_handle": seo_data["channel_handle"],
        "channel_id": seo_data["channel_id"],
        "gpm_profile_email": seo_data["gpm_profile_email"],
        "visibility": "PUBLIC",
        "schedule_cron": "0 21 * * *",
        "episodes": queue_episodes,
    }
    QUEUE_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDONE! Saved queue manifest: {QUEUE_JSON}")


if __name__ == "__main__":
    main()
