#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
On-demand 4-episode (~80m) Forensic Files compiler + Raw CDP uploader + post-publish cleanup
for True Crime Dossier TV (UCsCMHptp7f2uooYMT__5OXA on canglonghuuhoi@gmail.com).

Usage:
  python scripts/publish_next_true_crime_dossier.py --order 1 --visibility PUBLIC
  python scripts/publish_next_true_crime_dossier.py --next --visibility PUBLIC
  python scripts/publish_next_true_crime_dossier.py --order 1 --build-only
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from playwright.async_api import async_playwright
from core.gpm_client import GPMClient
from core.channel_manager import switch_to_channel
from core.video_uploader import upload_and_publish_video
from core.thumbnail_engine import validate_youtube_title

PLAN_PATH = ROOT / "plans" / "true_crime_dossier_tv_seo_plan.json"
STATE_PATH = ROOT / "plans" / "true_crime_dossier_tv_publish_state.json"
PROOFS_DIR = ROOT / "plans" / "proofs_true_crime_dossier_tv"


def concat_4_episodes_copy(source_mp4s: list[str], out_path: Path) -> float:
    """Losslessly concatenates 4 Remotion_NVENC MP4s via ffmpeg -c copy (no bumper)."""
    for p in source_mp4s:
        if not os.path.isfile(p):
            raise FileNotFoundError(f"Missing source MP4: {p}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        for p in source_mp4s:
            tf.write(f"file '{p.replace(chr(92), '/')}'\n")
        list_file = tf.name

    try:
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", list_file,
            "-c", "copy", "-movflags", "+faststart",
            str(out_path),
        ]
        print(f"[Concat] Merging 4 episodes -> {out_path.name} ...", flush=True)
        subprocess.check_call(cmd)
    finally:
        if os.path.exists(list_file):
            os.remove(list_file)

    size_gb = out_path.stat().st_size / (1024**3)
    print(f"[Concat] Done: {out_path} ({size_gb:.2f} GB)", flush=True)
    return size_gb


async def upload_episode(plan: dict, ep: dict, mp4_path: Path, visibility: str) -> dict:
    ch = plan["channel"]
    client = GPMClient()
    ok, cdp, _ = client.start_profile(ch["gpm_profile_id"])
    if not ok or not cdp:
        raise RuntimeError(f"Failed to start GPM profile {ch['gpm_profile']}: {cdp}")

    PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    proof_shot = str(PROOFS_DIR / f"published_{ep['order']:02d}_{ep['lead_episode_id']}.png")

    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp(f"http://{cdp}")
        ctx = b.contexts[0]

        # Multi-channel safety: ensure active session is bound to True Crime Dossier TV
        page = None
        for pg in ctx.pages:
            if f"studio.youtube.com/channel/{ch['channel_id']}" in pg.url:
                page = pg
                break
        if page is None:
            page = await ctx.new_page()
            await switch_to_channel(page, target_name=ch["name"], target_id=ch["channel_id"])

        res = await upload_and_publish_video(
            ctx,
            str(mp4_path),
            ep["title"],
            ep["description"],
            ep["thumbnail_path"],
            ep["tags"],
            visibility,
            ch["channel_id"],
            proof_shot,
            max_wait_cycles=240,
        )
        return res


def main():
    parser = argparse.ArgumentParser(description="Build & publish next 4-episode True Crime Dossier TV video")
    parser.add_argument("--order", type=int, default=0, help="Specific episode order (1..30)")
    parser.add_argument("--next", action="store_true", help="Publish next unpublished episode in plan")
    parser.add_argument("--visibility", default="PUBLIC", choices=["PUBLIC", "UNLISTED", "PRIVATE"])
    parser.add_argument("--build-only", action="store_true", help="Only concatenate 4-episode MP4 without uploading")
    parser.add_argument("--keep-file", action="store_true", help="Keep merged MP4 after publish")
    args = parser.parse_args()

    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {"published_orders": [], "history": []}

    target_ep = None
    if args.order > 0:
        for ep in plan["episodes"]:
            if ep["order"] == args.order:
                target_ep = ep
                break
    elif args.next:
        done = set(state.get("published_orders", []))
        for ep in plan["episodes"]:
            if ep["order"] not in done:
                target_ep = ep
                break
    else:
        parser.error("Provide --order N or --next")

    if not target_ep:
        print("No target episode found.")
        sys.exit(1)

    if not args.build_only:
        if not target_ep.get("title") or not target_ep.get("thumbnail_ready"):
            raise RuntimeError(f"Order #{target_ep['order']} ({target_ep['lead_episode_id']}) missing SEO title or thumbnail!")
        ok_t, c_len, u_len, msg_t = validate_youtube_title(target_ep["title"])
        if not ok_t:
            raise RuntimeError(f"Invalid title: {msg_t}")
        print(f"[SEO Check] PASS ({c_len}c / {u_len}u16): {target_ep['title']}", flush=True)

    seq_tag = "_".join(target_ep["sequence_4ep"])
    out_dir = Path(plan["channel"]["temp_output_dir"])
    merged_mp4 = out_dir / f"TCD_{target_ep['order']:02d}_{seq_tag}_80M.mp4"

    if not merged_mp4.exists():
        concat_4_episodes_copy(target_ep["source_mp4s"], merged_mp4)
    else:
        print(f"[Concat] Reusing existing merged MP4: {merged_mp4}", flush=True)

    if args.build_only:
        print("[Build-Only] Stopping before upload as requested.", flush=True)
        return

    res = asyncio.run(upload_episode(plan, target_ep, merged_mp4, args.visibility))
    print("[Upload Result]", json.dumps(res, indent=2, ensure_ascii=False), flush=True)

    if res.get("video_url") or res.get("published") or res.get("success") or res.get("video_id"):
        if target_ep["order"] not in state["published_orders"]:
            state["published_orders"].append(target_ep["order"])
        state["history"].append({
            "order": target_ep["order"],
            "lead_episode_id": target_ep["lead_episode_id"],
            "sequence_4ep": target_ep["sequence_4ep"],
            "title": target_ep["title"],
            "visibility": args.visibility,
            "published_at": datetime.now().isoformat(),
            "result": res,
        })
        STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

        if plan["channel"].get("cleanup_merged_mp4_after_publish") and not args.keep_file and merged_mp4.exists():
            merged_mp4.unlink()
            print(f"[Cleanup] Deleted temporary merged MP4: {merged_mp4.name} (source episodes preserved)", flush=True)


if __name__ == "__main__":
    main()
