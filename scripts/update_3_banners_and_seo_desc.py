#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Upload cinematic safe-zone 2560x1440 Banners and rich US-SEO Channel Descriptions
to the 3 newly created niche True Crime channels on bt39@ichhieu.com.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from playwright.async_api import async_playwright
from core.cdp_helper import dismiss_studio_overlays, fill_textbox
from core.channel_manager import click_visible_done_button

CDP_URL = "http://127.0.0.1:55819"

TARGETS = [
    {
        "channel_id": "UCELg_XYnrkj-2i7WcyYtWMA",
        "name": "Deadly Women Vault 2026",
        "banner": str(ROOT / "branding_proposals" / "niche_1_deadly_women" / "banner_cinematic.png"),
        "description": (
            "Welcome to Deadly Women Vault 2026 — your late-night archive of gripping true crime "
            "documentaries exploring real cases of female killers, black widows, and calculated "
            "crimes of greed, jealousy, and obsession.\n\n"
            "WHAT YOU WILL WATCH HERE:\n"
            "• Full-length forensic documentaries & 2-hour true crime marathons\n"
            "• Real detective breakthroughs, DNA evidence & courtroom confessions\n"
            "• Deep psychological profiles of America's most notorious female perpetrators\n\n"
            "Every episode is researched from public court records and forensic case files, "
            "crafted for fans of Forensic Files, Deadly Women, and late-night true crime storytelling.\n\n"
            "Subscribe & turn on notifications for new full-length cases every week.\n\n"
            "#DeadlyWomen #TrueCrimeDocumentary #FemaleKillers #ForensicFiles2026 #BlackWidow"
        ),
    },
    {
        "channel_id": "UCGs3bvUsaNxdTy08IlfN6xA",
        "name": "Stolen Innocence Files TV",
        "banner": str(ROOT / "branding_proposals" / "niche_2_stolen_innocence" / "banner_cinematic.png"),
        "description": (
            "Stolen Innocence Files TV is a respectful, fact-driven investigative documentary channel "
            "dedicated to unsolved missing child cold cases, tireless searches for justice, and the "
            "forensic breakthroughs that finally brought answers to grieving families.\n\n"
            "WHAT YOU WILL WATCH HERE:\n"
            "• Full-length cold case documentaries & investigative archives\n"
            "• How modern DNA genealogy, trace forensics, and dedicated detectives solved decades-old mysteries\n"
            "• Factual, dignified storytelling honoring the memory of every innocent victim\n\n"
            "All documentaries are presented strictly for educational, historical, and public-awareness "
            "purposes based on verified court and investigative records.\n\n"
            "Subscribe to follow new forensic justice documentaries every week.\n\n"
            "#StolenInnocence #ColdCaseSolved #TrueCrimeDocumentary #MissingPersons #ForensicJustice"
        ),
    },
    {
        "channel_id": "UCMj6VGrcryfva5qwMmxwsfA",
        "name": "Fatal Betrayal Files 2026",
        "banner": str(ROOT / "branding_proposals" / "niche_3_fatal_betrayal" / "banner_cinematic.png"),
        "description": (
            "Enter Fatal Betrayal Files 2026 — your late-night true crime archive uncovering secret "
            "affairs, toxic love triangles, and shocking betrayals behind closed doors that ended in tragedy.\n\n"
            "WHAT YOU WILL WATCH HERE:\n"
            "• Full-length true crime documentaries & 2-hour forensic marathons\n"
            "• Hidden text messages, life-insurance plots, double lives & deadly affairs exposed\n"
            "• Real police interrogations, forensic lab evidence & dramatic courtroom twists\n\n"
            "Built for fans of Deadly Affairs, Dateline, and Forensic Files who love gripping, "
            "cinematic true crime investigations.\n\n"
            "Subscribe & hit the bell for new true crime documentaries every week.\n\n"
            "#FatalBetrayal #DeadlyAffairs #LoveTriangle #TrueCrimeDocumentary #ForensicFiles2026"
        ),
    },
]


async def update_one(page, t: dict) -> dict:
    cid = t["channel_id"]
    name = t["name"]
    banner = t["banner"]
    desc = t["description"].strip()
    assert len(desc) <= 950, f"Description too long ({len(desc)} > 950) for {name}"
    assert os.path.isfile(banner), f"Banner not found: {banner}"

    print(f"\n=== Updating {name} ({cid}) | desc={len(desc)} chars ===", flush=True)

    # 1. Bind Brand Account session via channel_switcher
    await page.goto("https://www.youtube.com/channel_switcher", wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(4.0)
    items = page.locator("ytd-account-item-renderer")
    for i in range(await items.count()):
        txt = (await items.nth(i).inner_text()).strip()
        if name.lower() in txt.lower():
            await items.nth(i).click()
            await asyncio.sleep(5.0)
            break

    # 2. Go explicitly to editing/profile and hard-verify channel ID + sidebar name
    edit_url = f"https://studio.youtube.com/channel/{cid}/editing/profile"
    await page.goto(edit_url, wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(6.0)
    await dismiss_studio_overlays(page)

    if cid not in page.url:
        raise RuntimeError(f"Safety abort: expected {cid} in URL, got {page.url}")

    en = page.locator("#entity-name").first
    entity_name = (await en.inner_text()).strip() if await en.count() > 0 else ""
    print(f"[Verify] Sidebar channel name: {entity_name!r}", flush=True)
    if not entity_name or name.lower() not in entity_name.lower():
        raise RuntimeError(f"Safety abort: sidebar name {entity_name!r} != {name!r}")

    # 3. Upload cinematic safe-zone Banner (nth 0)
    file_inputs = page.locator("input[type='file']#file-selector")
    if await file_inputs.count() < 1:
        file_inputs = page.locator("input[type='file']")
    print(f"[Banner] Uploading {banner}...", flush=True)
    await file_inputs.nth(0).set_input_files(banner)
    await asyncio.sleep(2.5)
    await click_visible_done_button(page)
    await asyncio.sleep(2.5)

    # 4. Update SEO Channel Description
    desc_updated = False
    desc_boxes = page.locator(
        "#description-container #textbox[contenteditable='true'], "
        "ytcp-channel-editing-profile-description #textbox, "
        "#textbox[contenteditable='true']"
    )
    for i in range(await desc_boxes.count()):
        tb = desc_boxes.nth(i)
        if await tb.is_visible():
            await fill_textbox(page, tb, desc)
            desc_updated = True
            print(f"[Desc] Updated description ({len(desc)} chars).", flush=True)
            break

    await asyncio.sleep(2.0)

    # 5. Publish and verify aria-disabled == "true"
    published = False
    pub_btn = page.locator("ytcp-button#publish-button, button:has-text('Xuất bản'), button:has-text('Publish')").first
    if await pub_btn.count() > 0 and await pub_btn.get_attribute("aria-disabled") != "true":
        print("[Publish] Clicking Publish...", flush=True)
        await pub_btn.click()
        for _ in range(25):
            await asyncio.sleep(1.0)
            if await pub_btn.get_attribute("aria-disabled") == "true":
                published = True
                print("[Publish] Verified published (aria-disabled=true)!", flush=True)
                break
    else:
        print("[Publish] Publish button disabled/unchanged.", flush=True)

    return {
        "channel_id": cid,
        "name": name,
        "banner_uploaded": True,
        "desc_chars": len(desc),
        "desc_updated": desc_updated,
        "published": published,
    }


async def main():
    out = []
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(CDP_URL)
        ctx = browser.contexts[0]
        page = await ctx.new_page()
        try:
            for t in TARGETS:
                res = await update_one(page, t)
                out.append(res)
        finally:
            await page.close()
    print("\n=== ALL 3 BANNERS & SEO DESCRIPTIONS UPDATED ===", flush=True)
    print(json.dumps(out, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
