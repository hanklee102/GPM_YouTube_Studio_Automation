#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds the 30-episode True Crime Dossier TV (4-episode ~80m compilation) SEO plan
and renders custom channel-specific thumbnails for Group 2 flagship videos (#1-#3).
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"D:\GPM_YouTube_Studio_Automation")
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from core.thumbnail_engine import load_font, FONT_IMPACT, validate_youtube_title

EP_ROOT = Path(r"D:\True_Crime_Documentary_Full_Package\episodes")
OUT_BASE = ROOT / "branding_proposals" / "rebrand_true_crime_proposals" / "option_1_true_crime_dossier_tv"
THUMB_DIR = OUT_BASE / "thumbnails"
THUMB_DIR.mkdir(parents=True, exist_ok=True)
PLANS_DIR = ROOT / "plans"
PLANS_DIR.mkdir(parents=True, exist_ok=True)

# 30 Lead episodes ordered by strategic theme priority:
# Group 2 (3) -> Group 1 (8) -> Group 3 (8) -> Group 4 (7) -> Group 5 (4)
ORDERED_LEADS = [
    # Group 2: Family Betrayal / Parricide (Flagship Opening 3)
    ("S13E25", "Group 2: Family Betrayal"),
    ("S13E43", "Group 2: Family Betrayal"),
    ("S13E44", "Group 2: Family Betrayal"),
    # Group 1: Spousal Betrayal, Poison & Insurance (8)
    ("S13E31", "Group 1: Spousal Betrayal & Poison"),
    ("S13E22", "Group 1: Spousal Betrayal & Poison"),
    ("S13E23", "Group 1: Spousal Betrayal & Poison"),
    ("S13E28", "Group 1: Spousal Betrayal & Poison"),
    ("S13E38", "Group 1: Spousal Betrayal & Poison"),
    ("S13E39", "Group 1: Spousal Betrayal & Poison"),
    ("S13E50", "Group 1: Spousal Betrayal & Poison"),
    ("S13E46", "Group 1: Spousal Betrayal & Poison"),
    # Group 3: Predators, Abduction & Thrill Killers (8)
    ("S13E47", "Group 3: Predators & Abduction"),
    ("S13E32", "Group 3: Predators & Abduction"),
    ("S13E33", "Group 3: Predators & Abduction"),
    ("S13E34", "Group 3: Predators & Abduction"),
    ("S13E35", "Group 3: Predators & Abduction"),
    ("S13E24", "Group 3: Predators & Abduction"),
    ("S13E29", "Group 3: Predators & Abduction"),
    ("S13E45", "Group 3: Predators & Abduction"),
    # Group 4: Home Invasion & Robbery Homicides (7)
    ("S13E36", "Group 4: Home Invasion & Robbery"),
    ("S13E21", "Group 4: Home Invasion & Robbery"),
    ("S13E37", "Group 4: Home Invasion & Robbery"),
    ("S13E41", "Group 4: Home Invasion & Robbery"),
    ("S13E42", "Group 4: Home Invasion & Robbery"),
    ("S13E48", "Group 4: Home Invasion & Robbery"),
    ("S13E26", "Group 4: Home Invasion & Robbery"),
    # Group 5: Workplace Rivalry, Debt & Fraud (4)
    ("S13E40", "Group 5: Workplace Rivalry & Fraud"),
    ("S13E27", "Group 5: Workplace Rivalry & Fraud"),
    ("S13E30", "Group 5: Workplace Rivalry & Fraud"),
    ("S13E49", "Group 5: Workplace Rivalry & Fraud"),
]

# 41 External Tail Pool (strictly outside S13E21..S13E50)
TAIL_POOL = [f"S13E{i:02d}" for i in range(1, 21)] + [f"S14E{i:02d}" for i in range(1, 22)]

# Hand-crafted flagship SEO packaging for Group 2 (#1-#3): monetization-safe, <= 96 chars, 0% timestamps
FLAGSHIP_META = {
    "S13E25": {
        "hook": "SON'S DEADLY LIE",
        "hook_mode": "center",
        "cx": 640,
        "cy": 496,
        "font_size": 60,
        "title": "Forensic Files 2026 💀 The Son's Deadly Lie — Thruway Camera Trap 🆘 True Crime Documentary",
        "description": (
            "Forensic Files 2026 💀 The Son's Deadly Lie — Thruway Camera Trap 🆘 True Crime Documentary\n\n"
            "🔴 True Crime Dossier TV Official Presentation! When a respected New York court clerk and his wife "
            "were attacked inside their quiet suburban home in Delmar, their 21-year-old college son insisted he "
            "was asleep miles away at university. But a glowing yellow Jeep caught on a midnight tollbooth camera "
            "and a trail of forged financial documents unraveled one of America's most chilling family betrayals.\n\n"
            "🔍 CASE DOSSIER — PETER & JOAN PORCO INVESTIGATION:\n"
            "Investigators pieced together New York State Thruway EZ-Pass records, overnight tollbooth surveillance "
            "footage, home security alarm logs, and mitochondrial DNA evidence to dismantle an elaborate college "
            "alibi and expose a shocking motive hidden behind a seemingly picture-perfect family.\n\n"
            "⚖️ FORENSIC DISCIPLINES FEATURED:\n"
            "• Highway Tollbooth CCTV & Electronic EZ-Pass Timeline Reconstruction\n"
            "• Mitochondrial DNA (mtDNA) Trace Analysis & Alarm System Forensics\n"
            "• Questioned Document & Forged Loan Signature Examination\n\n"
            "🔔 SUBSCRIBE to True Crime Dossier TV for full-length forensic documentaries, cold case files, "
            "and gripping true crime marathons every week!\n\n"
            "#TrueCrimeDossierTV #ForensicFiles2026 #TrueCrimeDocumentary #FamilyBetrayal #ForensicScience #ColdCase"
        ),
        "tags": [
            "Forensic Files", "Forensic Files 2026", "true crime documentary", "True Crime Dossier TV",
            "family betrayal true crime", "Christopher Porco", "Peter Porco case", "forensic investigation",
            "forensic evidence", "true crime marathon", "crime documentary", "real crime stories",
            "detective investigation", "homicide investigation", "tollbooth CCTV forensics",
            "alibi exposed true crime", "cold case documentary", "criminal forensics",
            "true crime stories", "crime TV shows", "american true crime", "Forensic Files episodes"
        ],
    },
    "S13E43": {
        "hook": "STAGED BREAK-IN",
        "hook_mode": "left",
        "bx": 40,
        "by": 456,
        "font_size": 62,
        "title": "Forensic Files 2026 💀 The Staged Break-In — Surviving Son Exposed 🆘 True Crime Documentary",
        "description": (
            "Forensic Files 2026 💀 The Staged Break-In — Surviving Son Exposed 🆘 True Crime Documentary\n\n"
            "🔴 True Crime Dossier TV Official Presentation! After a celebratory family dinner in Sugar Land, "
            "Texas, a quiet suburban home turned into a nightmare when an intruder ambushed the Whitaker family. "
            "The surviving son claimed he barely escaped with his life — until a discarded latex glove, cell phone "
            "records, and a web of college deceptions revealed the ambush was an inside job.\n\n"
            "🔍 CASE DOSSIER — THE WHITAKER FAMILY INVESTIGATION:\n"
            "Detectives noticed subtle inconsistencies in the staged burglary scene before forensic scientists "
            "recovered DNA from a latex glove left along the escape route. Combined with accomplice phone logs "
            "and financial records, investigators exposed a ruthless plot orchestrated from within the family.\n\n"
            "⚖️ FORENSIC DISCIPLINES FEATURED:\n"
            "• Trace DNA & Saliva Profiling from Escape-Route Evidence\n"
            "• Staged Crime Scene & Ballistic Trajectory Reconstruction\n"
            "• Digital Call-Detail Record & Conspiracy Timeline Mapping\n\n"
            "🔔 SUBSCRIBE to True Crime Dossier TV for full-length forensic documentaries, cold case files, "
            "and gripping true crime marathons every week!\n\n"
            "#TrueCrimeDossierTV #ForensicFiles2026 #TrueCrimeDocumentary #StagedCrimeScene #ForensicScience #TexasTrueCrime"
        ),
        "tags": [
            "Forensic Files", "Forensic Files 2026", "true crime documentary", "True Crime Dossier TV",
            "staged break in true crime", "Bart Whitaker case", "Sugar Land true crime", "forensic investigation",
            "forensic evidence", "true crime marathon", "crime documentary", "real crime stories",
            "detective investigation", "homicide investigation", "family betrayal documentary",
            "DNA evidence solved", "cold case documentary", "criminal forensics",
            "true crime stories", "crime TV shows", "american true crime", "Forensic Files episodes"
        ],
    },
    "S13E44": {
        "hook": "BETRAYED BY BLOOD",
        "hook_mode": "center",
        "cx": 642,
        "cy": 496,
        "font_size": 58,
        "title": "Forensic Files 2026 💀 Betrayed By Blood — Harbor Mystery Solved 🆘 True Crime Documentary",
        "description": (
            "Forensic Files 2026 💀 Betrayed By Blood — Harbor Mystery Solved 🆘 True Crime Documentary\n\n"
            "🔴 True Crime Dossier TV Official Presentation! When an unidentified woman was discovered near an "
            "exclusive Southern California yacht harbor, investigators had no immediate leads. Forensic dental "
            "records soon identified her as devoted mother Barbara Mullenix — and the trail of evidence led "
            "detectives straight back to her own home and a shocking teenage betrayal.\n\n"
            "🔍 CASE DOSSIER — THE BARBARA MULLENIX INVESTIGATION:\n"
            "Through forensic odontology, trace evidence recovered from the family residence, and witness "
            "statements pieced together across Orange County, detectives uncovered how a bitter custody conflict "
            "and a secret teenage pact spiraled into a calculated plot.\n\n"
            "⚖️ FORENSIC DISCIPLINES FEATURED:\n"
            "• Forensic Odontology & Dental Chart Victim Identification\n"
            "• Luminol & Trace Evidence Analysis Inside the Family Home\n"
            "• Marine Drift & Harbor Recovery Scene Reconstruction\n\n"
            "🔔 SUBSCRIBE to True Crime Dossier TV for full-length forensic documentaries, cold case files, "
            "and gripping true crime marathons every week!\n\n"
            "#TrueCrimeDossierTV #ForensicFiles2026 #TrueCrimeDocumentary #BetrayedByBlood #ForensicScience #CaliforniaCrime"
        ),
        "tags": [
            "Forensic Files", "Forensic Files 2026", "true crime documentary", "True Crime Dossier TV",
            "Barbara Mullenix case", "Rachael Mullenix", "family betrayal true crime", "forensic investigation",
            "forensic evidence", "true crime marathon", "crime documentary", "real crime stories",
            "detective investigation", "homicide investigation", "harbor mystery solved",
            "forensic odontology", "cold case documentary", "criminal forensics",
            "true crime stories", "crime TV shows", "american true crime", "Forensic Files episodes"
        ],
    },
}


def render_custom_hook_over_thumb(src_thumb: Path, dst_thumb: Path, cfg: dict):
    """Overlays a wider, clean angled crimson slash banner (#D60C1A) + gold accent (#FFD626) over old red pill."""
    base = Image.open(src_thumb).convert("RGBA")
    font = load_font(FONT_IMPACT, cfg["font_size"])
    hook_text = cfg["hook"]
    dummy = ImageDraw.Draw(base)
    bbox = dummy.textbbox((0, 0), hook_text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    # Ensure banner comfortably covers previous red pill width (~460px for center, ~410px for left)
    min_bw = 480 if cfg["hook_mode"] == "center" else 425
    pad_x = max(34, (min_bw - tw) // 2)
    pad_y = 18
    bw = tw + pad_x * 2 + 16
    bh = max(th + pad_y * 2, 84)

    banner = Image.new("RGBA", (bw + 24, bh + 24), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(banner)

    # Outer dark border / crimson polygon
    poly = [(14, 0), (bw, 0), (bw - 14, bh), (0, bh)]
    bdraw.polygon(poly, fill=(214, 12, 26, 255))
    # Gold left slash accent
    bdraw.polygon([(14, 0), (28, 0), (14, bh), (0, bh)], fill=(255, 214, 38, 255))

    parts = hook_text.split()
    total_text_w = sum(bdraw.textlength(p + (" " if idx < len(parts) - 1 else ""), font=font) for idx, p in enumerate(parts))
    tx = (bw - total_text_w) / 2 + 6
    ty = (bh - th) / 2 - bbox[1] - 1

    for i, p in enumerate(parts):
        for dx, dy in [(2, 3), (0, 3), (-2, 2)]:
            bdraw.text((tx + dx, ty + dy), p, fill=(0, 0, 0, 225), font=font)
        color = (255, 224, 52, 255) if (i == 0 and len(parts) > 1) else (255, 255, 255, 255)
        bdraw.text((tx, ty), p, fill=color, font=font)
        tx += bdraw.textlength(p + " ", font=font)

    rotated = banner.rotate(1.2, expand=True, resample=Image.Resampling.BICUBIC)
    sh_mask = Image.new("RGBA", rotated.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh_mask).bitmap((0, 0), rotated.split()[3], fill=(0, 0, 0, 195))
    sh_mask = sh_mask.filter(ImageFilter.GaussianBlur(7))

    if cfg["hook_mode"] == "center":
        bx = int(cfg["cx"] - rotated.width // 2)
        by = int(cfg["cy"] - rotated.height // 2)
    else:
        bx = cfg["bx"]
        by = cfg["by"]

    base.alpha_composite(sh_mask, (bx - 2, by + 5))
    base.alpha_composite(rotated, (bx, by))
    base.convert("RGB").save(dst_thumb, "JPEG", quality=95)


def parse_season_ep(ep_id: str) -> tuple[int, int]:
    return int(ep_id[1:3]), int(ep_id[4:6])


def is_far_enough(ep_a: str, ep_b: str, min_gap: int = 4) -> bool:
    sa, ea = parse_season_ep(ep_a)
    sb, eb = parse_season_ep(ep_b)
    if sa != sb:
        return True
    return abs(ea - eb) >= min_gap


def assign_tails_zero_edge_repeat(leads: list[tuple[str, str]], pool: list[str]) -> list[list[str]]:
    """
    Assigns 3 distinct tail episodes from `pool` (41 external episodes: S13E01..20 + S14E01..21)
    to each of the 30 videos with strict anti-proximity & cross-season mixing:
      - Mixes S13 and S14 in EVERY video (pattern alternates S14-S13-S14 or S13-S14-S13)
      - Minimum episode gap >= 4 between ANY two episodes of the same season in the same 4-ep video
      - First 3 flagship videos use 9 completely distinct tail episodes (12 unique eps total)
      - Zero repeated consecutive directed edges (A -> B) across all 30 videos (90/90 unique)
    """
    s13_pool = [e for e in pool if e.startswith("S13")]
    s14_pool = [e for e in pool if e.startswith("S14")]
    used_edges = set()
    usage_count = {ep: 0 for ep in pool}
    first3_used = set()
    assignments = []

    for v_idx, (lead_ep, _) in enumerate(leads):
        # Alternate season pattern so no two adjacent tail episodes share a season
        pattern = [s14_pool, s13_pool, s14_pool] if v_idx % 2 == 0 else [s14_pool, s13_pool, s14_pool]
        if v_idx % 3 == 1:
            pattern = [s13_pool, s14_pool, s13_pool]

        chosen = []
        for slot_i, sub_pool in enumerate(pattern):
            # Deterministic spread across pool indices + least-used priority
            candidates = sorted(
                sub_pool,
                key=lambda e: (
                    1 if (v_idx < 3 and e in first3_used) else 0,
                    usage_count[e],
                    (sub_pool.index(e) * 7 + v_idx * 5 + slot_i * 11) % len(sub_pool),
                ),
            )
            picked = None
            prev_ep = lead_ep if not chosen else chosen[-1]
            for c in candidates:
                if c in chosen or c == lead_ep:
                    continue
                if v_idx < 3 and c in first3_used:
                    continue
                if (prev_ep, c) in used_edges:
                    continue
                # Enforce minimum gap >= 4 against lead and all already-chosen tails in same season
                if not all(is_far_enough(x, c, min_gap=4) for x in [lead_ep] + chosen):
                    continue
                picked = c
                break
            assert picked is not None, f"Could not pick slot {slot_i} for video {v_idx+1} ({lead_ep})"
            chosen.append(picked)

        seq = [lead_ep] + chosen
        for a, b in zip(seq, seq[1:]):
            used_edges.add((a, b))
        for e in chosen:
            usage_count[e] += 1
            if v_idx < 3:
                first3_used.add(e)
        assignments.append(chosen)

    return assignments


def main():
    tails_list = assign_tails_zero_edge_repeat(ORDERED_LEADS, TAIL_POOL)

    # Verify zero overlap & zero duplicate consecutive edges across all 30 videos
    all_edges = set()
    episodes_plan = []

    for idx, ((lead_ep, theme), tails) in enumerate(zip(ORDERED_LEADS, tails_list), start=1):
        seq = [lead_ep] + tails
        assert len(set(seq)) == 4, f"Duplicate ep in video {idx}: {seq}"
        for a, b in zip(seq, seq[1:]):
            assert (a, b) not in all_edges, f"Repeated edge {(a, b)} at video {idx}"
            all_edges.add((a, b))

        d_path = EP_ROOT / lead_ep / "ho_so_tai_lieu" / "case_dossier.json"
        dossier = json.loads(d_path.read_text(encoding="utf-8"))
        case_name = dossier.get("case_name", lead_ep)
        src_thumb = EP_ROOT / lead_ep / "thanh_pham_kiem_dinh" / f"{lead_ep.lower()}_youtube_thumbnail_1280x720.jpg"
        custom_thumb = THUMB_DIR / f"TCD_{idx:02d}_{lead_ep}_1280x720.jpg"

        if lead_ep in FLAGSHIP_META:
            fm = FLAGSHIP_META[lead_ep]
            render_custom_hook_over_thumb(src_thumb, custom_thumb, fm)
            ok, c_len, u_len, msg = validate_youtube_title(fm["title"])
            assert ok and c_len <= 96 and u_len <= 98, f"Title invalid for {lead_ep}: {msg}"
            tags_str = ", ".join(fm["tags"])
            assert len(tags_str) <= 500, f"Tags > 500 chars for {lead_ep}: {len(tags_str)}"
            title = fm["title"]
            description = fm["description"]
            tags = fm["tags"]
            hook = fm["hook"]
            thumb_ready = True
            print(f"[FLAGSHIP #{idx}] {lead_ep} + {tails} | Title({c_len}c/{u_len}u16)={title}", flush=True)
        else:
            title = ""
            description = ""
            tags = []
            hook = ""
            thumb_ready = False

        episodes_plan.append({
            "order": idx,
            "theme": theme,
            "lead_episode_id": lead_ep,
            "tail_episode_ids": tails,
            "sequence_4ep": seq,
            "source_mp4s": [str(EP_ROOT / e / "video_xuat" / f"Forensic_Files_{e}_Remotion_NVENC.mp4") for e in seq],
            "case_label": case_name,
            "source_thumbnail_path": str(src_thumb),
            "thumbnail_path": str(custom_thumb),
            "thumbnail_hook": hook,
            "thumbnail_ready": thumb_ready,
            "title": title,
            "description": description,
            "tags": tags,
        })

    plan = {
        "channel": {
            "name": "True Crime Dossier TV",
            "handle": "@TrueCrimeDossierTV",
            "channel_id": "UCsCMHptp7f2uooYMT__5OXA",
            "gpm_profile": "canglonghuuhoi@gmail.com",
            "gpm_profile_id": "e7b93037-d390-4db0-92ad-abfa7fa6aabb",
            "video_format": "4-episode Forensic Files compilation (~80-85m, ffmpeg -c copy, no bumper; Lead #1 = Title/Thumbnail/SEO; 0% timestamps)",
            "lead_pool": "S13E21..S13E50 (30 episodes, 0% overlap with bt39)",
            "tail_pool": "S13E01..S13E20 + S14E01..S14E21 (41 external episodes)",
            "unique_consecutive_edges": f"{len(all_edges)}/{len(ORDERED_LEADS) * 3}",
            "temp_output_dir": r"D:\True_Crime_Dossier_TV_80M_Queue",
            "cleanup_merged_mp4_after_publish": True,
            "preferred_publish_time_local": "09:00",
            "visibility": "PUBLIC",
        },
        "episodes": episodes_plan,
    }

    plan_path = PLANS_DIR / "true_crime_dossier_tv_seo_plan.json"
    plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

    state_path = PLANS_DIR / "true_crime_dossier_tv_publish_state.json"
    if not state_path.exists():
        state_path.write_text(json.dumps({"published_orders": [], "history": []}, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nSaved 30-episode plan: {plan_path}", flush=True)
    print(f"Unique consecutive edges verified: {len(all_edges)}/90", flush=True)


if __name__ == "__main__":
    main()
