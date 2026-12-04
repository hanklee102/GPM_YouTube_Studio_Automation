#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch-create 3 niche True Crime Brand Account channels on bt40@ichhieu.com,
upload circular-safe Avatars & safe-zone Banners, set Channel Descriptions,
and configure US SEO settings (Country: US, Keywords, NOT_MADE_FOR_KIDS,
Upload Defaults: Unlisted + Niche Tags + English US).
"""
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from playwright.async_api import async_playwright, Page
from core.cdp_helper import dismiss_studio_overlays, fill_textbox
from core.channel_manager import click_visible_done_button, upload_branding
from core.seo_manager import configure_channel_seo

CDP_URL = "http://127.0.0.1:55819"
REPORT_PATH = ROOT / "branding_proposals" / "created_3_channels_report.json"

CHANNELS = [
    {
        "key": "niche_1_deadly_women",
        "name": "Deadly Women Vault 2026",
        "fallback_name": "Crimson Widows Case Files",
        "handle": "DeadlyWomenVault2026",
        "avatar": str(ROOT / "branding_proposals" / "niche_1_deadly_women" / "avatar.png"),
        "banner": str(ROOT / "branding_proposals" / "niche_1_deadly_women" / "banner.png"),
        "description": (
            "Welcome to Deadly Women Vault 2026 — a gripping true crime documentary archive "
            "exploring real cases of female perpetrators, black widows, and calculated crimes "
            "of greed and obsession. Each episode examines the forensic evidence, psychological "
            "motives, and detective breakthroughs that exposed the truth behind the facade. "
            "Subscribe for full-length documentaries and 2-hour true crime marathons every week."
        ),
        "keywords": (
            "deadly women documentary, female killers true crime, black widow murder cases, "
            "women who kill documentary, true crime female perpetrators, fatal attraction true crime, "
            "forensic files female killers, true crime 2026, real crime documentary, deadly women full episodes"
        ),
        "default_tags": (
            "deadly women, female killers, black widow true crime, women who kill, "
            "true crime documentary, forensic files 2026, female perpetrators, real murder cases, "
            "true crime marathon, forensic investigation, criminal psychology, homicide investigation, "
            "true crime stories, murder mystery documentary, american true crime, cold cases"
        ),
    },
    {
        "key": "niche_2_stolen_innocence",
        "name": "Stolen Innocence Files TV",
        "fallback_name": "Vanished Youth Case Files",
        "handle": "StolenInnocenceFilesTV",
        "avatar": str(ROOT / "branding_proposals" / "niche_2_stolen_innocence" / "avatar.png"),
        "banner": str(ROOT / "branding_proposals" / "niche_2_stolen_innocence" / "banner.png"),
        "description": (
            "Stolen Innocence Files TV is a respectful investigative documentary channel dedicated "
            "to unsolved missing child cold cases, tireless searches for justice, and the forensic "
            "breakthroughs that finally brought answers to grieving families. Every story is told "
            "with factual rigor and deep respect for the innocent. Subscribe for full-length cold "
            "case documentaries and investigative archives."
        ),
        "keywords": (
            "stolen innocence true crime, missing children cold cases, justice for the innocent documentary, "
            "vanished kids investigation, true crime cold cases solved, amber alert true crime stories, "
            "detective investigation documentary, unsolved child cold cases, forensic justice documentary, "
            "true crime files tv"
        ),
        "default_tags": (
            "stolen innocence, missing children cold cases, true crime documentary, cold case solved, "
            "justice for the innocent, forensic files 2026, vanished investigation, detective case files, "
            "unsolved mysteries solved, forensic justice, real investigation documentary, true crime marathon, "
            "cold case archives, missing persons documentary, american true crime"
        ),
    },
    {
        "key": "niche_3_fatal_betrayal",
        "name": "Fatal Betrayal Files 2026",
        "fallback_name": "Deadly Affairs Archive TV",
        "handle": "FatalBetrayalFiles2026",
        "avatar": str(ROOT / "branding_proposals" / "niche_3_fatal_betrayal" / "avatar.png"),
        "banner": str(ROOT / "branding_proposals" / "niche_3_fatal_betrayal" / "banner.png"),
        "description": (
            "Enter Fatal Betrayal Files 2026 — your late-night true crime archive uncovering secret "
            "affairs, toxic love triangles, and shocking betrayals that ended in tragedy. From hidden "
            "text messages and life-insurance plots to courtroom confessions, every documentary unpacks "
            "the real forensic investigation step by step. Subscribe for gripping true crime documentaries "
            "and 2-hour marathons."
        ),
        "keywords": (
            "fatal betrayal true crime, deadly affairs documentary, love triangle murder cases, "
            "cheating spouse true crime, crimes of passion documentary, secret affair cold case, "
            "true crime betrayal stories, forensic files love triangle, marriage murder documentary, "
            "true crime 2026"
        ),
        "default_tags": (
            "fatal betrayal, deadly affairs, love triangle true crime, cheating spouse murder, "
            "crimes of passion, true crime documentary, forensic files 2026, secret affair cold case, "
            "marriage betrayal documentary, true crime marathon, forensic investigation, real murder cases, "
            "courtroom confession, true crime stories, american true crime"
        ),
    },
]


async def create_single_brand_channel(
    page: Page,
    name: str,
    fallback_name: str,
    handle: str,
    known_ids: set[str],
) -> tuple[str, str]:
    """Creates a new Brand Account channel and returns (channel_id, final_name)."""
    final_name = name
    print(f"\n=== Creating Brand Channel: {name} ===", flush=True)
    await page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(5.0)

    # Check if channel already exists on this account (idempotency)
    items = page.locator("ytd-account-item-renderer")
    for i in range(await items.count()):
        txt = (await items.nth(i).inner_text()).strip()
        if name.lower() in txt.lower() or (fallback_name and fallback_name.lower() in txt.lower()):
            print(f"[Create] Channel already exists in switcher: {txt.splitlines()[0]} -> clicking to switch", flush=True)
            await items.nth(i).click()
            await asyncio.sleep(5.0)
            await page.goto("https://studio.youtube.com", wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(6.0)
            await dismiss_studio_overlays(page)
            m = re.search(r"/channel/(UC[a-zA-Z0-9_-]+)", unquote(page.url))
            if m and m.group(1) not in known_ids:
                return m.group(1), name

    # Click the VISIBLE "Tạo kênh" / "Create a channel" button (avoid hidden DOM duplicates)
    create_candidates = page.locator(
        "ytd-button-renderer:has-text('Tạo kênh'), a:has-text('Tạo kênh'), button:has-text('Tạo kênh'), "
        "ytd-button-renderer:has-text('Create a channel'), a:has-text('Create a channel'), button:has-text('Create a channel')"
    )
    clicked_create = False
    for i in range(await create_candidates.count()):
        cand = create_candidates.nth(i)
        if await cand.is_visible():
            print(f"[Create] Clicking visible create button [{i}]: {(await cand.inner_text()).strip()!r}", flush=True)
            await cand.click()
            clicked_create = True
            break
    if not clicked_create:
        raise RuntimeError(f"No visible 'Tạo kênh'/'Create a channel' button found on {page.url}")
    await asyncio.sleep(4.0)
    print(f"[Create] After clicking create button, URL = {page.url}", flush=True)

    # Flow A: Brand Account dedicated page (create_channel / Google Brand Account form)
    # Flow B: Modal dialog (ytd-channel-creation-dialog-renderer)
    dialog = page.locator("ytd-channel-creation-dialog-renderer, tp-yt-paper-dialog")
    if await dialog.count() > 0 and await dialog.first.is_visible():
        print("[Create] Detected modal channel creation dialog", flush=True)
        inputs = dialog.locator("input")
        vis_inputs = []
        for i in range(await inputs.count()):
            inp = inputs.nth(i)
            if await inp.is_visible():
                vis_inputs.append(inp)
        if len(vis_inputs) >= 1:
            await vis_inputs[0].click()
            await vis_inputs[0].fill(final_name)
            await asyncio.sleep(1.5)
        if len(vis_inputs) >= 2 and handle:
            await vis_inputs[1].click()
            await vis_inputs[1].fill(handle.lstrip("@"))
            await asyncio.sleep(2.0)

        submit_btn = dialog.locator(
            "#create-channel-button button, button:has-text('Tạo kênh'), button:has-text('Create channel'), button:has-text('Tạo'), button:has-text('Create')"
        ).first
        if await submit_btn.is_disabled() and fallback_name and len(vis_inputs) >= 1:
            print(f"[Create] Primary name disabled, switching to fallback: {fallback_name}", flush=True)
            final_name = fallback_name
            await vis_inputs[0].click()
            await vis_inputs[0].fill(final_name)
            await asyncio.sleep(2.5)
        await submit_btn.click()
    else:
        print("[Create] Detected full-page Brand Account creation form", flush=True)
        # Find visible text input
        inputs = page.locator("input:not([type='checkbox']):not([type='hidden']):not([type='submit'])")
        target_inp = None
        for i in range(await inputs.count()):
            inp = inputs.nth(i)
            if await inp.is_visible():
                target_inp = inp
                break
        if target_inp is None:
            raise RuntimeError(f"Could not find channel name input on {page.url}")
        await target_inp.click()
        await target_inp.fill(final_name)
        await asyncio.sleep(1.5)

        # Check consent checkbox if present
        cbs = page.locator("tp-yt-paper-checkbox, input[type='checkbox'], [role='checkbox']")
        for i in range(await cbs.count()):
            cb = cbs.nth(i)
            if await cb.is_visible():
                aria = await cb.get_attribute("aria-checked")
                if aria != "true":
                    await cb.click()
                    await asyncio.sleep(1.0)

        # Click Create / Tạo button
        submit_btn = page.locator(
            "#create-channel-button button, button:has-text('Tạo'), button:has-text('Create'), input[type='submit']"
        )
        clicked = False
        for i in range(await submit_btn.count()):
            b = submit_btn.nth(i)
            if await b.is_visible():
                txt = (await b.inner_text()).strip()
                if txt.lower() in ("tạo", "tạo kênh", "create", "create channel"):
                    if await b.is_disabled() and fallback_name:
                        print(f"[Create] Button disabled for {final_name}, using fallback: {fallback_name}", flush=True)
                        final_name = fallback_name
                        await target_inp.click()
                        await target_inp.fill(final_name)
                        await asyncio.sleep(2.0)
                    await b.click()
                    clicked = True
                    break
        if not clicked:
            raise RuntimeError(f"Could not find visible Create button on {page.url}")

    print("[Create] Submitted! Waiting for redirect to new channel...", flush=True)
    await asyncio.sleep(10.0)
    decoded_url = unquote(page.url)
    print(f"[Create] Post-submit URL (decoded): {decoded_url}", flush=True)

    # Extract UC... ID from decoded URL (handles signin_prompt?next=https%3A%2F%2Fwww.youtube.com%2Fchannel%2FUC...)
    m = re.search(r"/channel/(UC[a-zA-Z0-9_-]+)", decoded_url)
    channel_id = m.group(1) if m else ""

    if not channel_id or channel_id in known_ids:
        print(f"[Create] Switching explicitly via /channel_switcher for {final_name}...", flush=True)
        await page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(4.0)
        items = page.locator("ytd-account-item-renderer")
        for i in range(await items.count()):
            txt = (await items.nth(i).inner_text()).strip()
            if final_name.lower() in txt.lower():
                await items.nth(i).click()
                await asyncio.sleep(5.0)
                break
        await page.goto("https://studio.youtube.com", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(6.0)
        await dismiss_studio_overlays(page)
        m = re.search(r"/channel/(UC[a-zA-Z0-9_-]+)", unquote(page.url))
        channel_id = m.group(1) if m else ""

    if not channel_id or channel_id in known_ids:
        raise RuntimeError(f"Failed to resolve a brand-new Channel ID for {final_name} (got: {channel_id!r}, known: {known_ids})")

    print(f"[Create] SUCCESS! New Channel ID: {channel_id} ({final_name})", flush=True)

    # Always bind active Studio session cookie via channel_switcher + Studio welcome dismissal
    print(f"[Session] Binding Studio session cookie to {final_name} ({channel_id})...", flush=True)
    await page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(4.0)
    items = page.locator("ytd-account-item-renderer")
    for i in range(await items.count()):
        txt = (await items.nth(i).inner_text()).strip()
        if final_name.lower() in txt.lower():
            await items.nth(i).click()
            await asyncio.sleep(5.0)
            break
    await page.goto(f"https://studio.youtube.com/channel/{channel_id}", wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(6.0)
    await dismiss_studio_overlays(page)
    return channel_id, final_name


async def set_handle_on_profile_if_needed(page: Page, channel_id: str, handle: str):
    """Sets custom handle on editing/profile if handle field is visible and different."""
    if not handle:
        return
    clean_handle = handle.lstrip("@")
    try:
        # Handle input on editing/profile is usually inside #handle-input or input[aria-label*='handle'/'Tên người dùng']
        handle_inp = page.locator("ytcp-social-handle-input input, input[aria-label*='handle' i], input[aria-label*='Tên người dùng' i]").first
        if await handle_inp.count() > 0 and await handle_inp.is_visible():
            cur = (await handle_inp.input_value()).strip().lstrip("@")
            if cur.lower() != clean_handle.lower():
                print(f"[Handle] Updating handle from @{cur} -> @{clean_handle}", flush=True)
                await handle_inp.click()
                await page.keyboard.press("Control+A")
                await page.keyboard.press("Backspace")
                await handle_inp.fill(clean_handle)
                await asyncio.sleep(2.5)
    except Exception as e:
        print(f"[Handle] Skipping handle update: {e}", flush=True)


async def upload_branding_safe(page: Page, channel_id: str, expected_name: str, avatar_path: str, banner_path: str, description: str, handle: str) -> bool:
    edit_url = f"https://studio.youtube.com/channel/{channel_id}/editing/profile"
    print(f"[Branding] Navigating to {edit_url}...", flush=True)
    await page.goto(edit_url, wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(6.0)
    await dismiss_studio_overlays(page)

    if channel_id not in page.url:
        raise RuntimeError(f"Multi-channel safety abort! Expected {channel_id} in URL, got {page.url}")

    # Hard-verify live channel name in Studio sidebar before mutating anything!
    entity_name = ""
    en = page.locator("#entity-name").first
    if await en.count() > 0:
        entity_name = (await en.inner_text()).strip()
    print(f"[Branding] Verified Studio sidebar channel name: {entity_name!r} (expected: {expected_name!r})", flush=True)
    if entity_name and expected_name.lower() not in entity_name.lower():
        raise RuntimeError(f"Multi-channel name mismatch! Sidebar says {entity_name!r}, expected {expected_name!r}")

    # 1. Banner (nth 0) & Avatar (nth 1) via input[type='file']#file-selector
    file_inputs = page.locator("input[type='file']#file-selector")
    if await file_inputs.count() < 2:
        file_inputs = page.locator("input[type='file']")

    if banner_path and os.path.isfile(banner_path):
        print(f"[Branding] Uploading Banner: {banner_path}", flush=True)
        await file_inputs.nth(0).set_input_files(banner_path)
        await asyncio.sleep(2.5)
        await click_visible_done_button(page)
        await asyncio.sleep(2.5)

    if avatar_path and os.path.isfile(avatar_path):
        print(f"[Branding] Uploading Avatar: {avatar_path}", flush=True)
        await file_inputs.nth(1).set_input_files(avatar_path)
        await asyncio.sleep(2.5)
        await click_visible_done_button(page)
        await asyncio.sleep(2.5)

    # 2. Handle
    await set_handle_on_profile_if_needed(page, channel_id, handle)

    # 3. Description (<= 950 chars)
    if description:
        desc_clean = description.strip()[:950]
        # Target description textbox specifically (not name/handle)
        desc_box = page.locator("#description-container #textbox[contenteditable='true'], ytcp-channel-editing-profile-description #textbox, #textbox[contenteditable='true']")
        for i in range(await desc_box.count()):
            tb = desc_box.nth(i)
            if await tb.is_visible():
                await fill_textbox(page, tb, desc_clean)
                print("[Branding] Channel description updated.", flush=True)
                break

    await asyncio.sleep(2.0)

    # 4. Publish
    pub_btn = page.locator("ytcp-button#publish-button, button:has-text('Xuất bản'), button:has-text('Publish')").first
    if await pub_btn.count() > 0 and await pub_btn.get_attribute("aria-disabled") != "true":
        print("[Branding] Clicking Publish...", flush=True)
        await pub_btn.click()
        for _ in range(20):
            await asyncio.sleep(1.0)
            if await pub_btn.get_attribute("aria-disabled") == "true":
                print("[Branding] Published successfully!", flush=True)
                return True
    else:
        print("[Branding] Publish button already disabled or not found.", flush=True)
    return False


async def main():
    # Load any already-completed channels from report so we don't redo Channel 1
    results = []
    completed_keys = set()
    if REPORT_PATH.exists():
        try:
            results = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
            completed_keys = {r["key"] for r in results if r.get("branded_published") and r.get("seo_saved")}
        except Exception:
            results = []

    # Pre-existing channel IDs on bt39@ichhieu.com so we NEVER touch them
    known_ids: set[str] = {
        "UCR4ALb6t-n27QrPPegzFg-A",  # True Crime Files 2026 Marathon
        "UCSZgFp41VBSwTq0QX1LMt4A",  # Forensic Files 2026 Documentary
    }
    for r in results:
        if r.get("channel_id"):
            known_ids.add(r["channel_id"])

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(CDP_URL)
        ctx = browser.contexts[0]
        # Always open a dedicated tab; never close user's existing tabs!
        page = await ctx.new_page()

        try:
            for idx, ch in enumerate(CHANNELS, 1):
                if ch["key"] in completed_keys:
                    print(f"\n================ CHANNEL {idx}/3: {ch['name']} (ALREADY COMPLETE - SKIPPING) ================", flush=True)
                    continue
                print(f"\n================ CHANNEL {idx}/3: {ch['name']} ================", flush=True)
                cid, final_name = await create_single_brand_channel(
                    page=page,
                    name=ch["name"],
                    fallback_name=ch["fallback_name"],
                    handle=ch["handle"],
                    known_ids=known_ids,
                )
                known_ids.add(cid)

                branded = await upload_branding_safe(
                    page=page,
                    channel_id=cid,
                    expected_name=final_name,
                    avatar_path=ch["avatar"],
                    banner_path=ch["banner"],
                    description=ch["description"],
                    handle=ch["handle"],
                )

                print(f"[SEO] Configuring US SEO for {cid} ({final_name})...", flush=True)
                seo_ok = await configure_channel_seo(
                    page=page,
                    channel_id=cid,
                    keywords=ch["keywords"],
                    default_tags=ch["default_tags"],
                    default_visibility="Unlisted",
                )
                print(f"[SEO] Result for {cid}: {seo_ok}", flush=True)

                rec = {
                    "key": ch["key"],
                    "name": final_name,
                    "handle": f"@{ch['handle']}",
                    "channel_id": cid,
                    "studio_url": f"https://studio.youtube.com/channel/{cid}",
                    "channel_url": f"https://www.youtube.com/channel/{cid}",
                    "branded_published": branded,
                    "seo_saved": seo_ok,
                }
                results.append(rec)
                REPORT_PATH.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        finally:
            await page.close()

    print("\n================ ALL 3 CHANNELS COMPLETE ================", flush=True)
    print(json.dumps(results, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
