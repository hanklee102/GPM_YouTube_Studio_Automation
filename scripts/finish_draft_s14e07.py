#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finish & publish the already-uploaded S14E07 draft on Deadly Women Vault 2026."""
import asyncio
import datetime
import json
import os
import sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from core.cdp_helper import attach_large_file_via_cdp, dismiss_studio_overlays, fill_textbox

QUEUE_JSON = ROOT / "branding_proposals" / "niche_1_deadly_women" / "upload_queue_6_episodes.json"
PROOF_PNG = ROOT / "branding_proposals" / "niche_1_deadly_women" / "publish_proofs" / "published_01_S14E07.png"
CDP_URL = "http://127.0.0.1:57540"


async def main():
    data = json.loads(QUEUE_JSON.read_text(encoding="utf-8"))
    ep = data["episodes"][0]
    assert ep["episode_id"] == "S14E07"
    PROOF_PNG.parent.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(CDP_URL)
        context = browser.contexts[0]
        page = None
        for pg in context.pages:
            if "UCELg_XYnrkj-2i7WcyYtWMA" in pg.url:
                page = pg
                break
        if page is None:
            page = context.pages[0]
        await page.bring_to_front()

        # Click "Chỉnh sửa bản nháp" / "Edit draft"
        edit_btn = page.locator("ytcp-button:has-text('Chỉnh sửa bản nháp'), ytcp-button:has-text('Edit draft'), button:has-text('Chỉnh sửa bản nháp')").first
        await edit_btn.wait_for(state="visible", timeout=20000)
        await edit_btn.click()
        await page.wait_for_timeout(3000)

        for _ in range(8):
            await dismiss_studio_overlays(page)
            tb = page.locator("ytcp-social-suggestions-textbox#title-textarea div#textbox").first
            if await tb.count() > 0 and await tb.is_visible():
                break
            await page.wait_for_timeout(1500)

        title_box = page.locator("ytcp-social-suggestions-textbox#title-textarea div#textbox").first
        await title_box.wait_for(state="visible", timeout=30000)

        # Detect video URL
        video_url = ""
        link_el = page.locator("a.ytcp-video-info, a[href*='youtu.be']").first
        if await link_el.count() > 0:
            video_url = await link_el.get_attribute("href") or ""
        print(f"[Draft] Video URL: {video_url}", flush=True)

        # Fill Title
        print(f"[Draft] Filling Title ({len(ep['title'])} chars)...", flush=True)
        await fill_textbox(page, title_box, ep["title"])

        # Fill Description
        print("[Draft] Filling Description...", flush=True)
        desc_box = page.locator("ytcp-social-suggestions-textbox#description-textarea div#textbox").first
        await fill_textbox(page, desc_box, ep["description"])

        # Attach Custom Thumbnail
        print(f"[Draft] Attaching Thumbnail: {ep['thumbnail_path']}", flush=True)
        thumb_set = False
        try:
            thumb_input = page.locator("ytcp-thumbnails-compact-editor-uploader input[type='file'], ytcp-thumbnail-uploader input[type='file'], input#file-loader").first
            if await thumb_input.count() > 0:
                await thumb_input.set_input_files(os.path.abspath(ep["thumbnail_path"]))
                thumb_set = True
        except Exception as e:
            print(f"[Draft] Standard thumb input fallback: {e}", flush=True)
        if not thumb_set:
            await attach_large_file_via_cdp(context, page, os.path.abspath(ep["thumbnail_path"]), is_image=True)
        await page.wait_for_timeout(3000)

        # NOT_MADE_FOR_KIDS
        not_mfk = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']").first
        await not_mfk.scroll_into_view_if_needed()
        await not_mfk.click()
        await page.wait_for_timeout(1000)

        # Show more -> Tags
        toggle_btn = page.locator("ytcp-button#toggle-button, ytcp-button:has-text('Hiện thêm'), ytcp-button:has-text('Show more')").first
        await toggle_btn.scroll_into_view_if_needed()
        await toggle_btn.click()
        await page.wait_for_timeout(2000)

        tags_input = page.locator("ytcp-form-input-container#tags-container input#text-input").first
        await tags_input.scroll_into_view_if_needed()
        await tags_input.click()
        await page.wait_for_timeout(400)
        clear_btn = page.locator("ytcp-form-input-container#tags-container ytcp-icon-button#clear-button, ytcp-form-input-container#tags-container button[aria-label='Xoá tất cả'], ytcp-form-input-container#tags-container button[aria-label='Clear all']").first
        if await clear_btn.count() > 0 and await clear_btn.is_visible():
            await clear_btn.click()
            await page.wait_for_timeout(500)
        tag_str = ", ".join(ep["tags"]) + ","
        print(f"[Draft] Inserting {len(ep['tags'])} tags ({len(tag_str)} chars)...", flush=True)
        await page.keyboard.insert_text(tag_str)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(1500)

        # Next x3 -> Visibility
        next_btn = page.locator("ytcp-button#next-button").first
        for step in range(3):
            await next_btn.wait_for(state="visible", timeout=15000)
            await next_btn.click()
            await page.wait_for_timeout(2000)

        # Select PUBLIC
        pub_radio = page.locator("tp-yt-paper-radio-button[name='PUBLIC']").first
        await pub_radio.wait_for(state="visible", timeout=15000)
        await pub_radio.click()
        await page.wait_for_timeout(1500)

        # Check progress status before clicking Publish
        prog = page.locator("ytcp-video-upload-progress").first
        if await prog.count() > 0:
            print(f"[Draft] Upload progress text: {(await prog.inner_text()).strip()}", flush=True)

        done_btn = page.locator("ytcp-button#done-button").first
        await done_btn.wait_for(state="visible", timeout=15000)
        await done_btn.click()
        print("[Draft] Clicked Publish (#done-button)!", flush=True)
        await page.wait_for_timeout(6000)
        await page.screenshot(path=str(PROOF_PNG))
        print(f"[Draft] Saved proof screenshot: {PROOF_PNG}", flush=True)

    ep["status"] = "published"
    ep["published_url"] = video_url
    ep["published_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    ep["proof_screenshot"] = str(PROOF_PNG)
    QUEUE_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[SUCCESS] S14E07 published PUBLIC -> {video_url}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
