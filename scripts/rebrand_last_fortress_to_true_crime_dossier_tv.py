#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rebrand & SEO existing channel LAST FORTRESS (UCsCMHptp7f2uooYMT__5OXA) on canglonghuuhoi@gmail.com
to True Crime Dossier TV (@TrueCrimeDossierTV).
"""
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from playwright.async_api import async_playwright, Page

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from core.cdp_helper import dismiss_studio_overlays, fill_textbox, select_dropdown_option
from core.channel_manager import click_visible_done_button

CDP_URL = "http://127.0.0.1:54448"
CHANNEL_ID = "UCsCMHptp7f2uooYMT__5OXA"

ASSET_DIR = ROOT / "branding_proposals" / "rebrand_true_crime_proposals" / "option_1_true_crime_dossier_tv"
AVATAR_PATH = str(ASSET_DIR / "avatar.png")
BANNER_PATH = str(ASSET_DIR / "banner.png")

TARGET_NAME = "True Crime Dossier TV"
FALLBACK_NAME = "True Crime Dossier 2026"
HANDLE_CANDIDATES = ["TrueCrimeDossierTV", "TrueCrimeDossier2026", "TrueCrimeDossierTV26"]

DESCRIPTION = (
    "Welcome to True Crime Dossier TV — your investigative archive of real criminal cases, "
    "forensic breakthroughs, and unsolved mysteries. Every documentary examines the evidence, "
    "detective interviews, and courtroom twists that uncovered the truth behind shocking "
    "real-world crimes. Subscribe for full-length true crime documentaries, cold case "
    "investigations, and 2-hour forensic marathons every week."
)

CHANNEL_KEYWORDS = (
    "true crime documentary, true crime dossier, forensic files, forensic files 2026, "
    "2 hour true crime documentary, full episode true crime, cold case documentary, "
    "crime documentary, real crime stories, detective investigation, unsolved mysteries, "
    "homicide investigation, forensic investigation, crime scene investigation, "
    "true crime marathon"
)

DEFAULT_UPLOAD_TAGS = (
    "Forensic Files, Forensic Files full episodes, Forensic Files 2026, "
    "Forensic Files true crime, Forensic Files documentary, true crime, "
    "true crime documentary, forensic investigation, forensic evidence, "
    "criminal investigation, murder investigation, real murder cases, cold cases, "
    "criminal forensics, true crime stories, famous murder cases, forensic detective, "
    "investigation documentary, true crime series, medical investigation, "
    "crime TV shows, True Crime Dossier TV"
)


async def clear_chip_bar(container, inp):
    """Removes existing chips inside the same ytcp-chip-bar as `inp`."""
    try:
        chip_bar = inp.locator("xpath=ancestor::ytcp-chip-bar[1]")
        if await chip_bar.count() > 0:
            for _ in range(60):
                del_btns = chip_bar.locator("ytcp-chip #delete-icon, ytcp-chip iron-icon#delete-icon, ytcp-chip tp-yt-iron-icon#delete-icon, ytcp-chip button")
                cnt = await del_btns.count()
                if cnt == 0:
                    break
                clicked = False
                for i in range(cnt):
                    b = del_btns.nth(i)
                    if await b.is_visible():
                        await b.click()
                        await asyncio.sleep(0.08)
                        clicked = True
                        break
                if not clicked:
                    break
    except Exception as e:
        print(f"[Warn] clear_chip_bar error: {e}", flush=True)


async def get_studio_page(ctx) -> Page:
    for pg in ctx.pages:
        if f"studio.youtube.com/channel/{CHANNEL_ID}" in pg.url:
            return pg
    for pg in ctx.pages:
        if "studio.youtube.com" in pg.url:
            return pg
    return await ctx.new_page()


async def update_profile(page: Page) -> dict:
    edit_url = f"https://studio.youtube.com/channel/{CHANNEL_ID}/editing/profile"
    print(f"[Profile] Navigating to {edit_url}", flush=True)
    await page.goto(edit_url, wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(6.0)
    await dismiss_studio_overlays(page)

    assert CHANNEL_ID in page.url, f"Wrong channel URL! Expected {CHANNEL_ID}, got {page.url}"

    # 1. Upload Banner (file-selector nth 0)
    file_inputs = page.locator("input[type='file']#file-selector")
    assert await file_inputs.count() >= 2, f"Expected >=2 file inputs, found {await file_inputs.count()}"

    print(f"[Profile] Uploading Banner: {BANNER_PATH}", flush=True)
    await file_inputs.nth(0).set_input_files(BANNER_PATH)
    await asyncio.sleep(3.0)
    ok_banner = await click_visible_done_button(page)
    print(f"[Profile] Banner Done clicked: {ok_banner}", flush=True)
    await asyncio.sleep(2.5)

    # 2. Upload Avatar (file-selector nth 1)
    print(f"[Profile] Uploading Avatar: {AVATAR_PATH}", flush=True)
    await file_inputs.nth(1).set_input_files(AVATAR_PATH)
    await asyncio.sleep(3.0)
    ok_avatar = await click_visible_done_button(page)
    print(f"[Profile] Avatar Done clicked: {ok_avatar}", flush=True)
    await asyncio.sleep(2.5)

    # 3. Update Name & Handle
    # Locate Name input (currently LAST FORTRESS or True Crime Dossier) & Handle input (type=text)
    all_inputs = page.locator("input")
    name_inp = None
    handle_inp = None
    for i in range(await all_inputs.count()):
        el = all_inputs.nth(i)
        if not await el.is_visible():
            continue
        eid = await el.get_attribute("id")
        if eid in ("query-input", "text-input"):
            continue
        try:
            val = await el.input_value()
        except Exception:
            continue
        if "youtube.com/" in val:
            continue
        if name_inp is None:
            name_inp = el
            print(f"[Profile] Found Name input[{i}] current={val!r}", flush=True)
        elif handle_inp is None:
            handle_inp = el
            print(f"[Profile] Found Handle input[{i}] current={val!r}", flush=True)
            break

    assert name_inp is not None, "Could not locate Channel Name input!"
    await name_inp.scroll_into_view_if_needed()
    await name_inp.click()
    await page.keyboard.press("Control+A")
    await page.keyboard.press("Backspace")
    await name_inp.fill(TARGET_NAME)
    await asyncio.sleep(1.5)

    chosen_handle = ""
    if handle_inp is not None:
        for cand in HANDLE_CANDIDATES:
            await handle_inp.scroll_into_view_if_needed()
            await handle_inp.click()
            await page.keyboard.press("Control+A")
            await page.keyboard.press("Backspace")
            await handle_inp.fill(cand)
            await asyncio.sleep(2.5)
            # Check if an error message is visible near handle
            err_check = page.locator("ytcp-social-handle-input .error, ytcp-channel-editing-profile-tab .invalid-input")
            has_err = False
            for k in range(await err_check.count()):
                if await err_check.nth(k).is_visible():
                    txt_e = (await err_check.nth(k).inner_text()).strip()
                    if txt_e:
                        has_err = True
                        print(f"[Profile] Handle @{cand} error: {txt_e}", flush=True)
                        break
            if not has_err:
                chosen_handle = f"@{cand}"
                print(f"[Profile] Handle set to: {chosen_handle}", flush=True)
                break

    # 4. Update Description
    tb = page.locator('#textbox[contenteditable="true"]').first
    await tb.scroll_into_view_if_needed()
    await fill_textbox(page, tb, DESCRIPTION[:950])
    print("[Profile] Description updated.", flush=True)
    await asyncio.sleep(2.0)

    # 5. Click Publish
    pub_btn = page.locator("ytcp-button#publish-button").first
    pub_disabled = await pub_btn.get_attribute("aria-disabled")
    print(f"[Profile] Publish button aria-disabled before click: {pub_disabled}", flush=True)

    # If Publish is disabled, maybe name was rejected -> try fallback name
    if pub_disabled == "true":
        print(f"[Profile] Publish disabled — trying fallback name {FALLBACK_NAME}", flush=True)
        await name_inp.click()
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await name_inp.fill(FALLBACK_NAME)
        await asyncio.sleep(2.0)
        pub_disabled = await pub_btn.get_attribute("aria-disabled")

    published = False
    if pub_disabled != "true":
        await pub_btn.click()
        print("[Profile] Clicked Publish, waiting for completion...", flush=True)
        for _ in range(25):
            await asyncio.sleep(1.0)
            if await pub_btn.get_attribute("aria-disabled") == "true":
                published = True
                print("[Profile] Published successfully! (aria-disabled == true)", flush=True)
                break
    else:
        print("[Profile] WARNING: Publish button remained disabled!", flush=True)

    await page.screenshot(path=str(ASSET_DIR / "proof_profile_published.png"))
    return {
        "banner_done": ok_banner,
        "avatar_done": ok_avatar,
        "handle": chosen_handle,
        "published": published,
    }


async def update_seo_settings(page: Page) -> dict:
    studio_url = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
    print(f"[SEO] Navigating to {studio_url}", flush=True)
    await page.goto(studio_url, wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(5.0)
    await dismiss_studio_overlays(page)
    assert CHANNEL_ID in page.url, f"Wrong channel URL! Expected {CHANNEL_ID}, got {page.url}"

    settings_btn = page.locator("#settings-item, tp-yt-paper-icon-item#settings-item").first
    await settings_btn.click()
    await asyncio.sleep(2.5)

    dlg = page.locator("ytcp-channel-settings-dialog")

    # 1. Channel -> Basic info -> Country (US) + Keywords
    await dlg.get_by_text(re.compile(r"^Channel$|^Kênh$", re.I)).first.click()
    await asyncio.sleep(1.5)
    basic_tab = dlg.locator("tp-yt-paper-tab").filter(has_text=re.compile(r"Basic info|Thông tin cơ bản", re.I)).first
    if await basic_tab.is_visible():
        await basic_tab.click()
        await asyncio.sleep(1.0)

    country_ok = False
    triggers = dlg.locator("ytcp-select #trigger")
    for i in range(await triggers.count()):
        tr = triggers.nth(i)
        if await tr.is_visible():
            country_ok = await select_dropdown_option(page, tr, ["United States", "Hoa Kỳ"])
            print(f"[SEO] Country United States selected: {country_ok}", flush=True)
            break

    kw_ok = False
    kw_inputs = dlg.locator("input#text-input")
    for i in range(await kw_inputs.count()):
        inp = kw_inputs.nth(i)
        if await inp.is_visible():
            await clear_chip_bar(dlg, inp)
            await inp.click()
            await inp.fill(CHANNEL_KEYWORDS)
            await inp.press("Enter")
            await asyncio.sleep(1.0)
            kw_ok = True
            print("[SEO] Channel keywords updated.", flush=True)
            break

    # 2. Channel -> Advanced settings -> NOT_MADE_FOR_KIDS
    adv_tab = dlg.locator("tp-yt-paper-tab").filter(has_text=re.compile(r"Advanced settings|Cài đặt nâng cao", re.I)).first
    await adv_tab.click()
    await asyncio.sleep(1.5)
    not_kids = dlg.locator('tp-yt-paper-radio-button[name="NOT_MADE_FOR_KIDS"]').first
    not_kids_ok = False
    if await not_kids.is_visible():
        await not_kids.click()
        await asyncio.sleep(1.0)
        not_kids_ok = True
        print("[SEO] NOT_MADE_FOR_KIDS selected.", flush=True)

    # 3. Upload defaults -> Basic info -> Visibility (Unlisted) + 22 Default Tags
    await dlg.get_by_text(re.compile(r"Upload defaults|Chế độ mặc định cho video tải lên", re.I)).first.click()
    await asyncio.sleep(1.5)
    basic_tab2 = dlg.locator("tp-yt-paper-tab").filter(has_text=re.compile(r"Basic info|Thông tin cơ bản", re.I)).first
    if await basic_tab2.is_visible():
        await basic_tab2.click()
        await asyncio.sleep(1.0)

    vis_ok = False
    vis_triggers = dlg.locator("ytcp-select #trigger")
    for i in range(await vis_triggers.count()):
        tr = vis_triggers.nth(i)
        if await tr.is_visible():
            vis_ok = await select_dropdown_option(page, tr, ["Unlisted", "Không công khai"])
            print(f"[SEO] Default Visibility Unlisted selected: {vis_ok}", flush=True)
            break

    tags_ok = False
    tag_inputs = dlg.locator("input#text-input")
    for i in range(await tag_inputs.count()):
        inp = tag_inputs.nth(i)
        if await inp.is_visible():
            await inp.scroll_into_view_if_needed()
            await clear_chip_bar(dlg, inp)
            await inp.click()
            await inp.fill(DEFAULT_UPLOAD_TAGS)
            await inp.press("Enter")
            await asyncio.sleep(1.0)
            tags_ok = True
            print("[SEO] Default upload tags (22 tags) updated.", flush=True)
            break

    # 4. Upload defaults -> Advanced settings -> English (United States)
    adv_tab2 = dlg.locator("tp-yt-paper-tab").filter(has_text=re.compile(r"Advanced settings|Cài đặt nâng cao", re.I)).first
    await adv_tab2.click()
    await asyncio.sleep(1.5)

    lang_count = 0
    adv_selects = dlg.locator("ytcp-select")
    for i in range(await adv_selects.count()):
        sel = adv_selects.nth(i)
        if await sel.is_visible():
            txt = (await sel.inner_text()).strip().lower()
            if any(k in txt for k in ("language", "ngôn ngữ", "english", "tiếng anh", "không áp dụng", "chọn")):
                # Check nearby label to be sure it's language dropdown
                ok_l = await select_dropdown_option(
                    page,
                    sel.locator("#trigger").first,
                    ["English (United States)", "Tiếng Anh (Hoa Kỳ)"],
                )
                if ok_l:
                    lang_count += 1
                    print(f"[SEO] Language dropdown #{lang_count} set to English (United States).", flush=True)

    await page.screenshot(path=str(ASSET_DIR / "proof_seo_before_save.png"))

    # 5. Save
    saved = False
    save_btns = dlg.locator("ytcp-button#save-button, ytcp-button#save, ytcp-button:has-text('Lưu'), ytcp-button:has-text('Save')")
    for i in range(await save_btns.count()):
        sb = save_btns.nth(i)
        if await sb.is_visible():
            dis = await sb.get_attribute("aria-disabled")
            print(f"[SEO] Save button visible, aria-disabled={dis}", flush=True)
            if dis != "true":
                await sb.click()
                await asyncio.sleep(5.0)
                saved = True
            else:
                saved = True
            break

    await page.screenshot(path=str(ASSET_DIR / "proof_seo_saved.png"))
    return {
        "country_us": country_ok,
        "keywords": kw_ok,
        "not_made_for_kids": not_kids_ok,
        "default_visibility_unlisted": vis_ok,
        "default_tags": tags_ok,
        "language_dropdowns_set": lang_count,
        "saved": saved,
    }


async def verify_live_profile(page: Page) -> dict:
    edit_url = f"https://studio.youtube.com/channel/{CHANNEL_ID}/editing/profile"
    await page.goto(edit_url, wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(6.0)
    await dismiss_studio_overlays(page)

    all_inputs = page.locator("input")
    live_name = ""
    live_handle = ""
    for i in range(await all_inputs.count()):
        el = all_inputs.nth(i)
        if not await el.is_visible():
            continue
        eid = await el.get_attribute("id")
        if eid in ("query-input", "text-input"):
            continue
        try:
            val = await el.input_value()
        except Exception:
            continue
        if "youtube.com/" in val:
            continue
        if not live_name:
            live_name = val
        elif not live_handle:
            live_handle = val
            break

    live_desc = (await page.locator('#textbox[contenteditable="true"]').first.inner_text()).strip()
    await page.screenshot(path=str(ASSET_DIR / "proof_profile_verified.png"))
    return {
        "channel_id": CHANNEL_ID,
        "live_name": live_name,
        "live_handle": f"@{live_handle.lstrip('@')}",
        "live_description_preview": live_desc[:120],
        "studio_url": f"https://studio.youtube.com/channel/{CHANNEL_ID}",
        "channel_url": f"https://www.youtube.com/channel/{CHANNEL_ID}",
    }


async def main():
    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp(CDP_URL)
        ctx = b.contexts[0]
        page = await get_studio_page(ctx)

        prof_res = await update_profile(page)
        seo_res = await update_seo_settings(page)
        ver_res = await verify_live_profile(page)

        report = {
            "profile_update": prof_res,
            "seo_settings": seo_res,
            "live_verification": ver_res,
        }
        report_path = ASSET_DIR / "rebrand_report.json"
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("\n=== FINAL REPORT ===", flush=True)
        print(json.dumps(report, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
