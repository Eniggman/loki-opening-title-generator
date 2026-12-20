#!/usr/bin/env python3
"""
Gemini Neon High — Loki Opening Title Renderer (Offline CLI).
Supports three signature looks:
  - red-burn     : Pure black backdrop, crisp Loki lettering, burning red calligraphy with ember sparks & soft crimson steam.
  - clean-cinema : Black Pro-Mist 1/4 optical diffusion, 35mm split-tone LUT, chromatic dispersion, clean burning calligraphy, pure black floor.
  - loki-cosmos  : Black Pro-Mist 1/4 cinema optics framed by a static Loki Sacred Timeline deep-space backdrop.
"""
import argparse
import glob
import math
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True

MODULE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = MODULE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
DEFAULT_AUDIO = ASSETS_DIR / "score.m4a"
COSMOS_PLATE = ASSETS_DIR / "cosmos_plate.jpg"

VARIANTS = ("red-burn", "clean-cinema", "loki-cosmos")

# Exact 5-band split-tone 35mm LUT measured from the Loki opening sequence
LUT_X = np.array([0, 3, 12, 32, 78, 150, 210, 255], dtype=np.float32)
LUT_R = np.array([0.0, 0.0, 5.0, 19.0, 67.5, 155.4, 178.0, 194.0], dtype=np.float32)
LUT_G = np.array([0.0, 0.0, 6.2, 25.5, 76.7, 164.1, 187.5, 203.0], dtype=np.float32)
LUT_B = np.array([0.0, 0.0, 9.5, 28.5, 71.7, 149.1, 170.5, 186.0], dtype=np.float32)
XS_256 = np.arange(256, dtype=np.float32)
LUT_B_TBL = np.interp(XS_256, LUT_X, LUT_B).astype(np.float32)
LUT_G_TBL = np.interp(XS_256, LUT_X, LUT_G).astype(np.float32)
LUT_R_TBL = np.interp(XS_256, LUT_X, LUT_R).astype(np.float32)


def load_fonts():
    font_paths = {}
    for p in sorted(glob.glob(str(FONTS_DIR / "*.ttf"))):
        if os.path.getsize(p) > 5000:
            try:
                ImageFont.truetype(p, 80)
                font_paths[os.path.basename(p)] = p
            except Exception:
                pass
    if not font_paths:
        raise RuntimeError(f"No usable .ttf fonts found in {FONTS_DIR}")
    return font_paths


def font_supports_char(fpath: str, ch: str) -> bool:
    """Check whether a TrueType font renders a real glyph for `ch` (not missing/tofu)."""
    if ch == " ":
        return True
    try:
        fnt = ImageFont.truetype(fpath, 64)
        mask_ch = np.array(fnt.getmask(ch))
        if mask_ch.size == 0 or mask_ch.max() < 20:
            return False
        # Compare against a guaranteed unmapped private-use codepoint to detect .notdef tofu boxes
        mask_notdef = np.array(fnt.getmask("\ufffe"))
        if mask_ch.shape == mask_notdef.shape and np.array_equal(mask_ch, mask_notdef):
            return False
        return True
    except Exception:
        return False


def pick_font(font_paths, *prefs):
    for p in prefs:
        if p in font_paths:
            return p
    return sorted(font_paths.keys())[0]


def render_variant(
    title: str,
    subtitle: str,
    variant: str,
    out_path: Path,
    audio_path: Path | None,
    preview: bool = False,
    seed: int = 2026,
):
    W, H = (960, 540) if preview else (1920, 1080)
    S = W / 1920.0
    FPS = 30
    DURATION = 23.383
    TOTAL_FRAMES = int(round(FPS * DURATION))

    word = title.strip().upper()
    if not word:
        raise ValueError("Title cannot be empty.")

    font_paths = load_fonts()
    script_fonts = {"GreatVibes.ttf", "AlexBrush.ttf", "Allura.ttf"}
    exclude = {"Monoton.ttf", "SpecialElite.ttf"} | script_fonts
    all_pool = [k for k in font_paths.keys() if k not in exclude]

    # Per-character supported font pools (gracefully supports Latin, Russian & Ukrainian Cyrillic)
    char_pools = {}
    fallback_cyr = [k for k in all_pool if k.startswith(("DejaVu", "Liberation"))] or all_pool
    for ch in set(word):
        if ch == " ":
            char_pools[ch] = [all_pool[0]]
        else:
            supported = [k for k in all_pool if font_supports_char(font_paths[k], ch)]
            char_pools[ch] = supported if supported else fallback_cyr

    # Dynamic letter sizing based on word length (fits 1..18 characters cleanly)
    n_chars = len(word)
    margin_x = int(round(190 * S)) if n_chars <= 8 else int(round(115 * S))
    avail_w = W - 2 * margin_x
    slot_w = avail_w / max(n_chars, 1)
    BASE_H = int(round(min(220 * S, slot_w * 1.18)))
    MAX_W = int(round(min(175 * S, slot_w * 0.86)))

    glyph_cache = {}

    def render_glyph(ch, fkey, italic=False, soft_wear=False, height_mult=1.0, rot_deg=0.0):
        if ch == " ":
            return np.zeros((max(4, BASE_H), max(4, int(MAX_W * 0.45))), dtype=np.uint8)
        key = (ch, fkey, italic, soft_wear, round(height_mult, 2), round(rot_deg, 1))
        if key in glyph_cache:
            return glyph_cache[key]
        fpath = font_paths[fkey]
        canvas_sz = int(round(480 * S))
        img = Image.new("L", (canvas_sz, canvas_sz), 0)
        draw = ImageDraw.Draw(img)
        fsize = int(round(240 * S))
        if "PressStart2P" in fkey or "Silkscreen" in fkey:
            fsize = int(round(180 * S))
        elif "Syncopate" in fkey:
            fsize = int(round(190 * S))
        font = ImageFont.truetype(fpath, max(16, fsize))
        draw.text((canvas_sz // 2, canvas_sz // 2), ch, fill=255, font=font, anchor="mm")
        if italic:
            img = img.transform(img.size, Image.AFFINE, (1, 0.20, -40 * S, 0, 1, 0), resample=Image.BICUBIC)
        if abs(rot_deg) > 0.05:
            img = img.rotate(rot_deg, resample=Image.BICUBIC, expand=False)
        arr = np.array(img)
        ys, xs = np.where(arr > 12)
        if len(ys) == 0:
            arr = np.zeros((max(4, BASE_H), max(4, BASE_H)), dtype=np.uint8)
            glyph_cache[key] = arr
            return arr
        crop = arr[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
        ch_h, ch_w = crop.shape
        tgt_h = BASE_H * height_mult
        scale = tgt_h / max(ch_h, 1)
        if ch_w * scale > MAX_W:
            scale = MAX_W / max(ch_w, 1)
        new_w = max(1, int(round(ch_w * scale)))
        new_h = max(1, int(round(ch_h * scale)))
        interp = cv2.INTER_NEAREST if ("PressStart2P" in fkey or "Silkscreen" in fkey) else cv2.INTER_AREA
        resized = cv2.resize(crop, (new_w, new_h), interpolation=interp).astype(np.float32)
        if soft_wear:
            r_loc = np.random.default_rng(hash((ch, fkey)) & 0xFFFFFFFF)
            c1 = cv2.resize(
                r_loc.uniform(0.0, 1.0, (max(2, new_h // 16), max(2, new_w // 16))).astype(np.float32),
                (new_w, new_h),
                interpolation=cv2.INTER_CUBIC,
            )
            c2 = cv2.resize(
                r_loc.uniform(0.0, 1.0, (max(2, new_h // 6), max(2, new_w // 6))).astype(np.float32),
                (new_w, new_h),
                interpolation=cv2.INTER_CUBIC,
            )
            grad_y = np.linspace(0.95, 0.48, new_h, dtype=np.float32)[:, None]
            wear = np.clip((0.62 * c1 + 0.38 * c2) * 0.72 + grad_y * 0.50, 0.25, 1.0)
            resized = resized * wear
        out = np.clip(resized, 0, 255).astype(np.uint8)
        glyph_cache[key] = out
        return out

    # Prepare calligraphic subtitle mask (if enabled)
    SUB_Y = int(round(820 * S))
    cal_arr = None
    CAL_X0, CAL_X1 = int(W * 0.35), int(W * 0.65)
    if subtitle:
        # Pick script font that supports subtitle characters, falling back to DejaVuSerif-BoldItalic for Cyrillic
        script_candidates = ["GreatVibes.ttf", "AlexBrush.ttf", "Allura.ttf", "DejaVuSerif-BoldItalic.ttf"]
        chosen_cal = script_candidates[-1]
        for cand in script_candidates:
            if cand in font_paths and all(font_supports_char(font_paths[cand], c) for c in subtitle if c != " "):
                chosen_cal = cand
                break
        cal_img = Image.new("L", (W, H), 0)
        cal_draw = ImageDraw.Draw(cal_img)
        cal_size = int(round((134 if chosen_cal in script_fonts else 86) * S))
        cal_font = ImageFont.truetype(font_paths[chosen_cal], max(18, cal_size))
        cal_draw.text((W // 2, SUB_Y), subtitle, fill=255, font=cal_font, anchor="mm")
        cal_arr = np.array(cal_img).astype(np.float32) / 255.0
        cal_ys, cal_xs = np.where(cal_arr > 0.05)
        if len(cal_xs) > 0:
            CAL_X0, CAL_X1 = int(cal_xs.min()), int(cal_xs.max())

    rng_eb = np.random.default_rng(888)
    ember_tex = np.clip(
        0.80
        + 0.20
        * cv2.resize(
            rng_eb.uniform(0.0, 1.0, (max(2, H // 12), max(2, W // 12))).astype(np.float32),
            (W, H),
            interpolation=cv2.INTER_CUBIC,
        ),
        0.72,
        1.0,
    )

    # Optional static Loki Sacred Timeline cosmos plate
    static_bg_b = static_bg_g = static_bg_r = None
    if variant == "loki-cosmos" and COSMOS_PLATE.exists():
        plate_raw = cv2.imread(str(COSMOS_PLATE), cv2.IMREAD_COLOR)
        plate_res = cv2.resize(plate_raw, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        plate_graded = (np.clip(plate_res / 255.0, 0.0, 1.0) ** 1.28) * 0.62 * 255.0
        yy0, xx0 = np.mgrid[0:H, 0:W].astype(np.float32)
        nx0 = (xx0 - W * 0.5) / (W * 0.5)
        ny0 = (yy0 - H * 0.5) / (H * 0.5)
        enigman_pocket = 1.0 - 0.45 * np.exp(-((yy0 - 485.0 * S) ** 2) / (2.0 * (145.0 * S) ** 2)) * np.exp(
            -((xx0 - W * 0.5) ** 2) / (2.0 * (680.0 * S) ** 2)
        )
        prod_pocket = 1.0 - 0.65 * np.exp(-((yy0 - 825.0 * S) ** 2) / (2.0 * (78.0 * S) ** 2)) * np.exp(
            -((xx0 - W * 0.5) ** 2) / (2.0 * (320.0 * S) ** 2)
        )
        corner_mask = 1.0 - np.exp(-((xx0 - (W - 35.0 * S)) ** 2 + (yy0 - (H - 35.0 * S)) ** 2) / (2.0 * (52.0 * S) ** 2))
        edge_vig = np.clip(1.0 - 0.18 * (nx0 ** 2 * 0.6 + ny0 ** 2 * 0.6), 0.72, 1.0)
        bg_mask = enigman_pocket * prod_pocket * corner_mask * edge_vig
        static_bg_b = plate_graded[:, :, 0] * bg_mask
        static_bg_g = plate_graded[:, :, 1] * bg_mask
        static_bg_r = plate_graded[:, :, 2] * bg_mask

    # Final curated lockup styles (cycled cleanly for any word length)
    lockup_presets = [
        (("Anton.ttf", "BebasNeue.ttf", "LiberationSansNarrow-Bold.ttf"), True, True, 0.96, 2),
        (("LiberationSerif-Regular.ttf", "DejaVuSerif-Bold.ttf"), False, False, 0.92, 0),
        (("BebasNeue.ttf", "LiberationSansNarrow-Bold.ttf"), False, True, 1.02, -2),
        (("UnifrakturMaguntia.ttf", "PirataOne.ttf", "DejaVuSerif-BoldItalic.ttf"), False, False, 1.15, -4),
        (("PermanentMarker.ttf", "Bangers.ttf", "DejaVuSansMono-Bold.ttf"), False, False, 0.96, 3),
        (("DejaVuSerif-BoldItalic.ttf", "LiberationSerif-BoldItalic.ttf"), False, False, 0.94, 0),
        (("PirataOne.ttf", "AbrilFatface.ttf", "DejaVuSerif-Bold.ttf"), False, True, 0.96, 1),
    ]
    final_lockup = []
    for idx, ch in enumerate(word):
        prefs, ital, wear, hm, yoff = lockup_presets[idx % len(lockup_presets)]
        chosen = None
        for p in prefs:
            if p in char_pools[ch]:
                chosen = p
                break
        if chosen is None:
            chosen = char_pools[ch][idx % len(char_pools[ch])]
        final_lockup.append((chosen, ital, wear, hm, yoff))

    START_T = 1.85
    FULL_BRIGHT_T = 3.63
    CUT_TO_BLACK_T = 18.567
    STEP_DUR = 1.0 / 3.0
    NUM_STEPS = int(math.ceil((CUT_TO_BLACK_T - START_T) / STEP_DUR)) + 2

    # Balanced tight lock-in across all letters (14.52s -> 15.18s) so no early side freeze occurs
    lock_pattern = [39, 40, 39, 40, 38, 39, 40]
    LOCK_STEP = [lock_pattern[i % len(lock_pattern)] for i in range(n_chars)]

    rng_py = random.Random(seed)
    step_states = []
    prev_fks = [None] * n_chars
    for s_idx in range(NUM_STEPS):
        non_space = [j for j, c in enumerate(word) if c != " "] or [0]
        hot_idx = rng_py.choice(non_space)
        others = [j for j in non_space if j != hot_idx]
        tiny_k = min(len(others), rng_py.choice([1, 2])) if others else 0
        tiny_idxs = set(rng_py.sample(others, k=tiny_k)) if tiny_k else set()
        row = []
        for i, ch in enumerate(word):
            if s_idx >= LOCK_STEP[i]:
                ffk, fital, fwear, fhmult, fyoff = final_lockup[i]
                j_dx = rng_py.randint(-4, 4)
                j_dy = fyoff + rng_py.randint(-5, 5)
                j_rot = rng_py.uniform(-1.6, 1.6)
                j_hm = fhmult * rng_py.uniform(0.97, 1.03)
                if s_idx == 40:
                    br, hm = 1.24, 1.55
                else:
                    br = rng_py.uniform(0.93, 1.08)
                    hm = (1.18 if i == n_chars // 2 else 0.92) * rng_py.uniform(0.88, 1.16)
                row.append((ffk, fital, fwear, j_hm, j_dx, j_dy, j_rot, br, hm))
            else:
                pool = char_pools[ch]
                if prev_fks[i] is None or (len(pool) > 1 and rng_py.random() < 0.95):
                    choices = [k for k in pool if k != prev_fks[i]] or pool
                    fk = rng_py.choice(choices)
                    prev_fks[i] = fk
                else:
                    fk = prev_fks[i]
                italic = (rng_py.random() < 0.22) and ("Italic" not in fk)
                wear = rng_py.random() < 0.22
                x_off = rng_py.randint(-5, 5)
                y_off = rng_py.randint(-8, 8)
                rot_deg = rng_py.uniform(-2.0, 2.0)
                if i == hot_idx:
                    hmult = rng_py.uniform(1.08, 1.24)
                    bright = rng_py.uniform(1.16, 1.34)
                    halo_mult = rng_py.uniform(1.95, 2.60)
                elif i in tiny_idxs:
                    hmult = rng_py.uniform(0.46, 0.66)
                    bright = rng_py.uniform(0.76, 0.92)
                    halo_mult = rng_py.uniform(0.50, 0.75)
                else:
                    hmult = rng_py.uniform(0.84, 1.06)
                    bright = rng_py.uniform(0.90, 1.06)
                    halo_mult = rng_py.uniform(0.85, 1.12)
                row.append((fk, italic, wear, hmult, x_off, y_off, rot_deg, bright, halo_mult))
        step_states.append(row)

    rng_proj = np.random.default_rng(314)
    step_proj_flicker = rng_proj.uniform(0.90, 1.06, size=NUM_STEPS).astype(np.float32)

    CENTER_Y = int(round(485 * S))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2.0) / (W / 2.0)
    ny = (yy - H / 2.0) / (H / 2.0)
    vignette = np.clip(1.0 - 0.44 * (nx * nx + ny * ny), 0.38, 1.0)
    pen_coord = xx - (yy - SUB_Y) * 0.34
    if n_chars == 1:
        LETTER_XS = [W // 2]
    else:
        LETTER_XS = np.linspace(margin_x + slot_w * 0.5, W - margin_x - slot_w * 0.5, n_chars).astype(int)

    SW, SH = W // 2, H // 2
    sparks = []
    smoke_puffs = []
    rng_sp = np.random.default_rng(4242)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        raw_video = Path(tmpdir) / "raw.mp4"
        writer = cv2.VideoWriter(str(raw_video), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
        rng_grain = np.random.default_rng(909)

        cached_step_idx = -1
        cached_core = cached_veil = cached_halo_tight = cached_halo_wide = cached_glare = None
        WRITE_START_T = 15.10
        WRITE_END_T = 17.20
        is_cinema = variant in ("clean-cinema", "loki-cosmos")

        for frame_idx in range(TOTAL_FRAMES):
            t = frame_idx / FPS
            if t < 0.80 or t >= CUT_TO_BLACK_T:
                writer.write(np.zeros((H, W, 3), dtype=np.uint8))
                continue

            bg_fade = np.clip((t - 0.80) / 1.60, 0.0, 1.0) ** 1.35 if variant == "loki-cosmos" else 0.0
            if static_bg_b is not None and bg_fade > 0.0:
                b_ch = static_bg_b * bg_fade
                g_ch = static_bg_g * bg_fade
                r_ch = static_bg_r * bg_fade
            else:
                b_ch = np.zeros((H, W), dtype=np.float32)
                g_ch = np.zeros((H, W), dtype=np.float32)
                r_ch = np.zeros((H, W), dtype=np.float32)

            if t >= START_T:
                elapsed = t - START_T
                step_idx = min(int(elapsed / STEP_DUR), NUM_STEPS - 1)
                if t < FULL_BRIGHT_T:
                    u = np.clip((t - START_T) / (FULL_BRIGHT_T - START_T), 0.0, 1.0)
                    fade_gain = 0.06 + 0.94 * (u ** 1.55)
                else:
                    fade_gain = 1.0

                if step_idx != cached_step_idx:
                    cached_step_idx = step_idx
                    core_raw = np.zeros((H, W), dtype=np.float32)
                    halo_src = np.zeros((H, W), dtype=np.float32)
                    for i, ch in enumerate(word):
                        if ch == " ":
                            continue
                        fk, ital, wear, hmult, x_off, y_off, rot_deg, bright, h_mult = step_states[step_idx][i]
                        g_arr = render_glyph(ch, fk, ital, wear, hmult, rot_deg).astype(np.float32)
                        gh, gw = g_arr.shape
                        cx = int(LETTER_XS[i] + x_off * S)
                        cy = int(CENTER_Y + y_off * S)
                        x0, y0 = cx - gw // 2, cy - gh // 2
                        x1, y1 = x0 + gw, y0 + gh
                        sx0, sy0 = max(0, -x0), max(0, -y0)
                        dx0, dy0 = max(0, x0), max(0, y0)
                        dx1, dy1 = min(W, x1), min(H, y1)
                        if dx1 > dx0 and dy1 > dy0:
                            patch = g_arr[sy0 : sy0 + (dy1 - dy0), sx0 : sx0 + (dx1 - dx0)]
                            core_raw[dy0:dy1, dx0:dx1] = np.maximum(core_raw[dy0:dy1, dx0:dx1], patch * bright)
                            halo_src[dy0:dy1, dx0:dx1] = np.maximum(halo_src[dy0:dy1, dx0:dx1], patch * h_mult)

                    if is_cinema:
                        # Black Pro-Mist 1/4 optical diffusion
                        cached_core = cv2.GaussianBlur(core_raw, (0, 0), max(0.8, 2.6 * S))
                        cached_veil = cv2.GaussianBlur(core_raw, (0, 0), max(1.5, 7.2 * S))
                        hs = cv2.resize(halo_src, (SW, SH), interpolation=cv2.INTER_AREA)
                        cached_halo_tight = cv2.resize(
                            cv2.GaussianBlur(hs, (0, 0), max(2.0, 9.0 * S)), (W, H), interpolation=cv2.INTER_LINEAR
                        )
                        cached_halo_wide = cv2.resize(
                            cv2.GaussianBlur(hs, (0, 0), max(4.0, 26.0 * S)), (W, H), interpolation=cv2.INTER_LINEAR
                        )
                        cached_glare = cv2.resize(
                            cv2.GaussianBlur(hs, (0, 0), sigmaX=max(6.0, 38.0 * S), sigmaY=max(1.5, 5.0 * S)),
                            (W, H),
                            interpolation=cv2.INTER_LINEAR,
                        )
                    else:
                        # Classic crisp red-burn look
                        cached_core = cv2.GaussianBlur(core_raw, (0, 0), max(0.5, 1.2 * S))
                        cached_veil = cv2.GaussianBlur(core_raw, (0, 0), max(1.0, 4.0 * S))
                        hs = cv2.resize(halo_src, (SW, SH), interpolation=cv2.INTER_AREA)
                        cached_halo_tight = cv2.resize(
                            cv2.GaussianBlur(hs, (0, 0), max(2.0, 7.0 * S)), (W, H), interpolation=cv2.INTER_LINEAR
                        )
                        cached_halo_wide = cv2.resize(
                            cv2.GaussianBlur(hs, (0, 0), max(3.0, 18.0 * S)), (W, H), interpolation=cv2.INTER_LINEAR
                        )
                        cached_glare = np.zeros((H, W), dtype=np.float32)

                pf = float(step_proj_flicker[step_idx])
                if is_cinema:
                    lum = (
                        cached_core * 0.72
                        + cached_veil * 0.34
                        + cached_halo_tight * 0.42
                        + cached_halo_wide * 0.16
                        + cached_glare * 0.13
                    ) * fade_gain * pf * vignette
                else:
                    lum = (
                        cached_core * 0.88
                        + cached_veil * 0.22
                        + cached_halo_tight * 0.30
                        + cached_halo_wide * 0.10
                    ) * fade_gain * pf * vignette

                lum_idx = np.clip(lum, 0, 255).astype(np.uint8)
                lb = LUT_B_TBL[lum_idx]
                lg = LUT_G_TBL[lum_idx]
                lr = LUT_R_TBL[lum_idx]

                if is_cinema and S >= 0.9:
                    # 1px optical chromatic dispersion
                    lr = np.roll(lr, 1, axis=1)
                    lb = np.roll(lb, -1, axis=1)
                    lb += cached_glare * 0.10 * fade_gain * pf
                    lg += cached_glare * 0.12 * fade_gain * pf
                    lr += cached_glare * 0.08 * fade_gain * pf

                b_ch += lb
                g_ch += lg
                r_ch += lr

            # Burning crimson calligraphic subtitle
            if cal_arr is not None and t >= WRITE_START_T:
                prog = np.clip((t - WRITE_START_T) / (WRITE_END_T - WRITE_START_T), 0.0, 1.0)
                prog_eased = 0.5 - 0.5 * math.cos(prog * math.pi)
                front_x = CAL_X0 - 20 * S + prog_eased * ((CAL_X1 - CAL_X0) + 45 * S)
                dist_behind = front_x - pen_coord
                reveal = np.clip(dist_behind / max(4.0, 18.0 * S), 0.0, 1.0)
                sub_mask = cal_arr * reveal

                if prog < 0.995:
                    tip_band = np.exp(-((dist_behind - 5.0 * S) ** 2) / (2.0 * (12.0 * S) ** 2))
                    hot_zone = np.exp(-((dist_behind - 18.0 * S) ** 2) / (2.0 * (38.0 * S) ** 2)) * (dist_behind >= -10 * S)
                else:
                    cool_t = np.clip((t - WRITE_END_T) / 0.65, 0.0, 1.0)
                    tip_band = np.zeros_like(sub_mask)
                    hot_zone = np.exp(-((dist_behind - 18.0 * S) ** 2) / (2.0 * (38.0 * S) ** 2)) * (1.0 - cool_t) * 0.35

                burn_tip = sub_mask * tip_band
                burn_hot = sub_mask * hot_zone
                cooled_red = sub_mask * (1.0 - np.clip(burn_tip * 1.4, 0.0, 1.0)) * ember_tex

                if is_cinema:
                    sub_core_soft = cv2.GaussianBlur(cooled_red, (0, 0), max(0.7, 1.4 * S))
                    sub_bloom_tight = cv2.GaussianBlur(sub_mask, (0, 0), max(1.8, 5.5 * S))
                    sub_bloom_wide = cv2.GaussianBlur(sub_mask, (0, 0), max(4.0, 16.0 * S))
                else:
                    sub_core_soft = cooled_red
                    sub_bloom_tight = cv2.GaussianBlur(sub_mask, (0, 0), max(1.5, 4.5 * S))
                    sub_bloom_wide = cv2.GaussianBlur(sub_mask, (0, 0), max(3.5, 13.0 * S))

                tip_glow = cv2.GaussianBlur(burn_tip, (0, 0), max(2.5, 9.0 * S))

                r_ch += sub_core_soft * 228.0 + burn_hot * 115.0 + burn_tip * 255.0 + sub_bloom_tight * 98.0 + sub_bloom_wide * 46.0 + tip_glow * 185.0
                g_ch += sub_core_soft * 20.0 + burn_hot * 92.0 + burn_tip * 215.0 + sub_bloom_tight * 16.0 + sub_bloom_wide * 8.0 + tip_glow * 105.0
                b_ch += sub_core_soft * 12.0 + burn_hot * 18.0 + burn_tip * 130.0 + sub_bloom_tight * 12.0 + tip_glow * 30.0

                if prog < 0.995:
                    active_ys, active_xs = np.where(burn_tip > 0.12)
                    if len(active_xs) > 0:
                        for _ in range(3):
                            k = int(rng_sp.integers(0, len(active_xs)))
                            sparks.append([
                                float(active_xs[k]),
                                float(active_ys[k]),
                                float(rng_sp.uniform(-1.3, 1.3) * S),
                                float(rng_sp.uniform(-3.6, -1.2) * S),
                                float(rng_sp.uniform(0.45, 0.95)),
                                float(rng_sp.uniform(1.0, 2.2) * S),
                            ])
                        if variant == "red-burn":
                            for _ in range(2):
                                k = int(rng_sp.integers(0, len(active_xs)))
                                smoke_puffs.append([
                                    float(active_xs[k]),
                                    float(active_ys[k] - 6 * S),
                                    float(rng_sp.uniform(-0.5, 0.5) * S),
                                    float(rng_sp.uniform(-1.6, -0.7) * S),
                                    float(rng_sp.uniform(14.0, 26.0) * S),
                                    float(rng_sp.uniform(0.30, 0.55)),
                                ])

                if variant == "red-burn" and smoke_puffs:
                    sm_layer = np.zeros((SH, SW), dtype=np.float32)
                    alive_sm = []
                    for p in smoke_puffs:
                        p[0] += p[2]
                        p[1] += p[3]
                        p[4] += 0.65 * S
                        p[5] -= 0.015
                        if p[5] > 0.02:
                            alive_sm.append(p)
                            cv2.circle(sm_layer, (int(p[0] / 2), int(p[1] / 2)), max(2, int(p[4] / 2)), float(p[5] * 26.0), -1)
                    smoke_puffs = alive_sm
                    sm_blur = cv2.resize(cv2.GaussianBlur(sm_layer, (0, 0), max(3.0, 9.0 * S)), (W, H), interpolation=cv2.INTER_LINEAR)
                    r_ch += sm_blur * 1.15
                    g_ch += sm_blur * 0.25
                    b_ch += sm_blur * 0.22

                if sparks:
                    sp_r = np.zeros((H, W), dtype=np.float32)
                    sp_g = np.zeros((H, W), dtype=np.float32)
                    sp_b = np.zeros((H, W), dtype=np.float32)
                    alive = []
                    for sp in sparks:
                        sp[0] += sp[2]
                        sp[1] += sp[3]
                        sp[2] *= 0.96
                        sp[3] -= 0.04 * S
                        sp[4] -= 0.036
                        if sp[4] > 0.04 and 0 <= sp[0] < W and 0 <= sp[1] < H:
                            alive.append(sp)
                            ix, iy = int(sp[0]), int(sp[1])
                            rad = max(1, int(round(sp[5])))
                            al = sp[4]
                            cv2.circle(sp_r, (ix, iy), rad, float(255 * al), -1)
                            cv2.circle(sp_g, (ix, iy), rad, float(185 * al * al), -1)
                            cv2.circle(sp_b, (ix, iy), rad, float(60 * al * al), -1)
                    sparks = alive
                    r_ch += sp_r + cv2.GaussianBlur(sp_r, (0, 0), max(1.5, 3.0 * S)) * 0.65
                    g_ch += sp_g + cv2.GaussianBlur(sp_g, (0, 0), max(1.5, 3.0 * S)) * 0.45
                    b_ch += sp_b

            # Subtle 35mm organic film grain
            grain = rng_grain.normal(0.0, 2.0, (SH, SW)).astype(np.float32)
            grain = cv2.resize(grain, (W, H), interpolation=cv2.INTER_LINEAR)
            if is_cinema:
                g_mask = np.clip((r_ch + g_ch + b_ch) / 36.0, 0.0, 1.0)
                grain = grain * g_mask

            out_bgr = np.dstack([
                np.clip(b_ch + grain, 0, 255),
                np.clip(g_ch + grain, 0, 255),
                np.clip(r_ch + grain, 0, 255),
            ]).astype(np.uint8)
            writer.write(out_bgr)

        writer.release()

        # Mux with dynamic audio (-10% intro -> smooth crescendo to +10% at 3.63s) or silent
        if audio_path is not None and audio_path.exists():
            vol_expr = (
                "volume='if(lt(t,1.85), 0.90, if(lt(t,3.63), 0.90 + 0.20*(t-1.85)/1.78, 1.10))':eval=frame,"
                "alimiter=limit=0.96"
            )
            cmd = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(raw_video),
                "-i", str(audio_path),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                "-af", vol_expr,
                "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart",
                str(out_path),
            ]
        else:
            cmd = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(raw_video),
                "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                str(out_path),
            ]
        subprocess.run(cmd, check=True)

    # Built-in ffprobe verification
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,codec_name", "-of", "default=noprint_wrappers=1", str(out_path)],
        capture_output=True, text=True, check=True,
    )
    print(f"[OK] {out_path} ({out_path.stat().st_size} bytes)\n{probe.stdout.strip()}")


def main():
    parser = argparse.ArgumentParser(description="Gemini Neon High — Loki Opening Title Renderer")
    parser.add_argument("--title", required=True, help="Main title text (1-18 chars, Latin or Cyrillic)")
    parser.add_argument("--subtitle", default="Production", help="Calligraphic burning subtitle (default: Production)")
    parser.add_argument("--no-subtitle", action="store_true", help="Disable burning subtitle")
    parser.add_argument("--variant", default="red-burn", choices=list(VARIANTS) + ["all"], help="Visual template variant")
    parser.add_argument("--audio", default=None, help="Optional custom audio file path (defaults to bundled soundtrack)")
    parser.add_argument("--silent", action="store_true", help="Render without audio")
    parser.add_argument("--preview", action="store_true", help="Fast 960x540 preview render")
    parser.add_argument("--out", default="result", help="Output directory")
    parser.add_argument("--seed", type=int, default=2026, help="Random seed for font shuffle")
    args = parser.parse_args()

    if args.silent and args.audio:
        parser.error("Do not combine --silent and --audio.")

    audio_path = None if args.silent else (Path(args.audio) if args.audio else DEFAULT_AUDIO)
    subtitle = "" if args.no_subtitle else args.subtitle
    out_dir = Path(args.out)
    safe_name = "".join(c if c.isalnum() else "_" for c in args.title.strip()) or "title"

    targets = list(VARIANTS) if args.variant == "all" else [args.variant]
    for v in targets:
        out_file = out_dir / f"{safe_name}_gemini_neon_{v.replace('-', '_')}.mp4"
        render_variant(
            title=args.title,
            subtitle=subtitle,
            variant=v,
            out_path=out_file,
            audio_path=audio_path,
            preview=args.preview,
            seed=args.seed,
        )


if __name__ == "__main__":
    main()
