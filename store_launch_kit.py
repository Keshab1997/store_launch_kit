#!/usr/bin/env python3
"""store_launch_kit — 1-command Play Store Launch Pack generator (zero Canva).

Generates:
  1. Feature Graphic (1024x500 PNG)
  2. Framed Play Store Phone Screenshots (1080x1920 PNG)
  3. Optional 512x512 Store Icon PNG
  4. Play Store Release Notes (<500 chars) & Launch Checklist (RELEASE_NOTES.md)

Usage:
  python3 store_launch_kit.py --config example/store_pack.json --out dist/
  python3 store_launch_kit.py --name "Khoroch Diary" --tagline "Smart Offline Khata" --out dist/
"""
from __future__ import annotations

import argparse
import json
import pathlib
import textwrap
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES_BOLD = (
    "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
)
FONT_CANDIDATES_REGULAR = (
    "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


def parse_hex(color: str) -> tuple[int, int, int]:
    c = color.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        raise ValueError(f"Invalid hex color: {color}")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def load_font(size: int, *, bold: bool = False, custom_path: str | None = None) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if custom_path and pathlib.Path(custom_path).is_file():
        return ImageFont.truetype(custom_path, size)
    for path in (FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REGULAR):
        if pathlib.Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_gradient(size: tuple[int, int], start_hex: str, end_hex: str) -> Image.Image:
    w, h = size
    c1 = parse_hex(start_hex)
    c2 = parse_hex(end_hex)
    img = Image.new("RGB", (w, h))
    pixels = img.load()
    denom = max(1, w + h - 2)
    for y in range(h):
        for x in range(w):
            t = (x + y) / denom
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            pixels[x, y] = (r, g, b)
    return img.convert("RGBA")


def add_soft_glow(canvas: Image.Image, center: tuple[int, int], radius: int, color_hex: str, alpha: int = 85) -> None:
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    r, g, b = parse_hex(color_hex)
    cx, cy = center
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(r, g, b, alpha))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=radius // 2))
    canvas.alpha_composite(overlay)


def draw_rounded_phone(
    canvas: Image.Image,
    screenshot: Image.Image,
    box: tuple[int, int, int, int],
    *,
    bezel: int = 18,
    radius: int = 44,
) -> None:
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0

    # Soft drop shadow
    shadow_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_layer)
    sdraw.rounded_rectangle(
        (x0 + 6, y0 + 18, x1 + 6, y1 + 18),
        radius=radius,
        fill=(0, 0, 0, 125),
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=22))
    canvas.alpha_composite(shadow_layer)

    # Outer dark metallic frame
    frame_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(frame_layer)
    fdraw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=(15, 23, 42, 255), outline=(148, 163, 184, 110), width=3)
    canvas.alpha_composite(frame_layer)

    # Inner cropped screenshot
    ix0, iy0 = x0 + bezel, y0 + bezel
    iw, ih = max(1, pw - bezel * 2), max(1, ph - bezel * 2)
    inner_radius = max(12, radius - bezel)

    # Fit screenshot covering inner screen cleanly
    src = screenshot.convert("RGBA")
    scale = max(iw / src.width, ih / src.height)
    resized = src.resize((int(src.width * scale), int(src.height * scale)), Image.Resampling.LANCZOS)
    left = max(0, (resized.width - iw) // 2)
    top = max(0, (resized.height - ih) // 2)
    cropped = resized.crop((left, top, left + iw, top + ih))

    mask = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, iw, ih), radius=inner_radius, fill=255)
    canvas.paste(cropped, (ix0, iy0), mask)

    # Subtle camera punch-hole
    cdraw = ImageDraw.Draw(canvas)
    cx = x0 + pw // 2
    cy = iy0 + 16
    cdraw.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(15, 23, 42, 230))


def render_feature_graphic(
    *,
    app_name: str,
    tagline: str,
    pills: list[str],
    primary_hex: str,
    secondary_hex: str,
    accent_hex: str,
    output_path: pathlib.Path,
    hero_screenshot: pathlib.Path | None = None,
    font_bold: str | None = None,
    font_regular: str | None = None,
) -> pathlib.Path:
    """Generates exact Play Store Feature Graphic (1024x500 PNG)."""
    canvas = make_gradient((1024, 500), primary_hex, secondary_hex)
    add_soft_glow(canvas, (140, 90), 220, accent_hex, alpha=70)
    add_soft_glow(canvas, (890, 420), 240, accent_hex, alpha=80)

    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    f_badge = load_font(18, bold=True, custom_path=font_bold)
    f_title = load_font(56, bold=True, custom_path=font_bold)
    f_tag = load_font(25, bold=False, custom_path=font_regular)
    f_pill = load_font(19, bold=True, custom_path=font_bold)

    has_hero = hero_screenshot is not None and hero_screenshot.is_file()
    left_x = 64
    max_chars = 28 if has_hero else 42

    # Accent eyebrow chip (alpha-composited frosted glass)
    ar, ag, ab = parse_hex(accent_hex)
    eyebrow = "GOOGLE PLAY APP"
    eb = odraw.textbbox((0, 0), eyebrow, font=f_badge)
    ew = (eb[2] - eb[0]) + 40
    odraw.rounded_rectangle((left_x, 58, left_x + ew, 98), radius=20, fill=(ar, ag, ab, 60), outline=(ar, ag, ab, 200), width=2)

    # Feature pills (frosted glass)
    px = left_x
    py = 360
    pill_positions: list[tuple[int, int, str]] = []
    for pill in pills[:3]:
        bbox = odraw.textbbox((0, 0), pill, font=f_pill)
        tw = bbox[2] - bbox[0]
        pw = tw + 36
        if px + pw > (640 if has_hero else 960):
            break
        odraw.rounded_rectangle((px, py, px + pw, py + 46), radius=23, fill=(255, 255, 255, 36), outline=(255, 255, 255, 110), width=2)
        pill_positions.append((px + 18, py + 11, pill))
        px += pw + 14

    if not has_hero:
        # Clean right-side stylized frosted monogram badge
        bx0, by0, bx1, by1 = 716, 110, 956, 350
        odraw.rounded_rectangle((bx0, by0, bx1, by1), radius=54, fill=(255, 255, 255, 30), outline=(ar, ag, ab, 210), width=3)

    canvas.alpha_composite(overlay)
    draw = ImageDraw.Draw(canvas)

    draw.text((left_x + 20, 68), eyebrow, fill=(255, 255, 255, 255), font=f_badge)

    # App title
    draw.text((left_x, 124), app_name, fill=(255, 255, 255, 255), font=f_title)

    # Wrapped tagline
    y = 204
    for line in textwrap.wrap(tagline, width=max_chars)[:3]:
        draw.text((left_x, y), line, fill=(226, 232, 240, 255), font=f_tag)
        y += 38

    for tx, ty, pill in pill_positions:
        draw.text((tx, ty), pill, fill=(255, 255, 255, 255), font=f_pill)

    if has_hero:
        assert hero_screenshot is not None
        with Image.open(hero_screenshot) as shot:
            draw_rounded_phone(canvas, shot, (690, 44, 964, 520), bezel=14, radius=36)
    else:
        bx0, by0 = 716, 110
        initials = "".join(word[0].upper() for word in app_name.split()[:2]) or "A"
        f_mono = load_font(96, bold=True, custom_path=font_bold)
        mb = draw.textbbox((0, 0), initials, font=f_mono)
        mw, mh = mb[2] - mb[0], mb[3] - mb[1]
        draw.text((bx0 + (240 - mw) // 2, by0 + (240 - mh) // 2 - 14), initials, fill=(255, 255, 255, 255), font=f_mono)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="PNG", optimize=True)
    return output_path


def render_promo_screenshot(
    *,
    raw_screenshot: pathlib.Path,
    headline: str,
    subheadline: str,
    primary_hex: str,
    secondary_hex: str,
    accent_hex: str,
    output_path: pathlib.Path,
    font_bold: str | None = None,
    font_regular: str | None = None,
) -> pathlib.Path:
    """Generates exact Play Store 9:16 framed screenshot (1080x1920 PNG)."""
    canvas = make_gradient((1080, 1920), primary_hex, secondary_hex)
    add_soft_glow(canvas, (540, 260), 360, accent_hex, alpha=65)
    add_soft_glow(canvas, (540, 1680), 400, accent_hex, alpha=55)

    draw = ImageDraw.Draw(canvas)
    f_head = load_font(64, bold=True, custom_path=font_bold)
    f_sub = load_font(34, bold=False, custom_path=font_regular)

    y = 108
    for line in textwrap.wrap(headline, width=22)[:2]:
        bb = draw.textbbox((0, 0), line, font=f_head)
        tw = bb[2] - bb[0]
        draw.text(((1080 - tw) // 2, y), line, fill=(255, 255, 255, 255), font=f_head)
        y += 80

    y += 12
    for line in textwrap.wrap(subheadline, width=36)[:2]:
        bb = draw.textbbox((0, 0), line, font=f_sub)
        tw = bb[2] - bb[0]
        draw.text(((1080 - tw) // 2, y), line, fill=(226, 232, 240, 230), font=f_sub)
        y += 46

    with Image.open(raw_screenshot) as shot:
        draw_rounded_phone(canvas, shot, (120, 440, 960, 1880), bezel=20, radius=54)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="PNG", optimize=True)
    return output_path


def render_store_icon(
    *,
    app_name: str,
    primary_hex: str,
    secondary_hex: str,
    accent_hex: str,
    output_path: pathlib.Path,
    font_bold: str | None = None,
) -> pathlib.Path:
    """Generates exact Play Store 512x512 high-res icon PNG."""
    canvas = make_gradient((512, 512), primary_hex, secondary_hex)
    add_soft_glow(canvas, (150, 120), 180, accent_hex, alpha=90)
    draw = ImageDraw.Draw(canvas)
    initials = "".join(w[0].upper() for w in app_name.split()[:2]) or "A"
    f_mono = load_font(200, bold=True, custom_path=font_bold)
    bb = draw.textbbox((0, 0), initials, font=f_mono)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text(((512 - tw) // 2, (512 - th) // 2 - 22), initials, fill=(255, 255, 255, 255), font=f_mono)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="PNG", optimize=True)
    return output_path


def write_release_notes(
    *,
    app_name: str,
    version: str,
    highlights_en: list[str],
    highlights_bn: list[str],
    output_path: pathlib.Path,
) -> pathlib.Path:
    en_block = f"What's new in {app_name} v{version}:\n" + "\n".join(f"• {h}" for h in highlights_en)
    bn_block = f"{app_name} v{version}-এ নতুন কী এসেছে:\n" + "\n".join(f"• {h}" for h in highlights_bn)
    en_block = en_block[:495]
    bn_block = bn_block[:495]

    content = f"""# Play Store Launch Pack — {app_name} v{version}

## Release Notes (`en-US`, {len(en_block)}/500 chars)

```text
{en_block}
```

## Release Notes (`bn-BD`, {len(bn_block)}/500 chars)

```text
{bn_block}
```

## Pre-Upload Checklist
- [ ] Feature Graphic (`feature_graphic_1024x500.png`) uploaded
- [ ] Phone Screenshots (`screenshot_*.png`, 1080×1920) uploaded
- [ ] Privacy Policy URL live & accessible
- [ ] `app-ads.txt` live on developer domain (if using AdMob)
- [ ] Signed `.aab` built via `flutter-builder` release workflow
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return output_path


def build_from_config(config: dict[str, Any], out_dir: pathlib.Path, base_dir: pathlib.Path) -> list[pathlib.Path]:
    generated: list[pathlib.Path] = []
    app_name = str(config.get("app_name", "My Flutter App"))
    tagline = str(config.get("tagline", "Fast, offline-first Flutter app"))
    version = str(config.get("version", "1.0.0"))
    primary = str(config.get("primary_color", "#0F172A"))
    secondary = str(config.get("secondary_color", "#1D4ED8"))
    accent = str(config.get("accent_color", "#38BDF8"))
    pills = list(config.get("pills", ["100% Offline", "EN & Bangla", "Material 3"]))
    font_bold = config.get("font_bold")
    font_regular = config.get("font_regular")

    hero_raw = config.get("hero_screenshot")
    hero_path = (base_dir / hero_raw) if hero_raw else None

    generated.append(
        render_feature_graphic(
            app_name=app_name,
            tagline=tagline,
            pills=pills,
            primary_hex=primary,
            secondary_hex=secondary,
            accent_hex=accent,
            output_path=out_dir / "feature_graphic_1024x500.png",
            hero_screenshot=hero_path,
            font_bold=font_bold,
            font_regular=font_regular,
        )
    )

    if config.get("make_icon", True):
        generated.append(
            render_store_icon(
                app_name=app_name,
                primary_hex=primary,
                secondary_hex=secondary,
                accent_hex=accent,
                output_path=out_dir / "store_icon_512x512.png",
                font_bold=font_bold,
            )
        )

    for idx, shot_cfg in enumerate(config.get("screenshots", []), start=1):
        raw_path = base_dir / shot_cfg["input"]
        if not raw_path.is_file():
            continue
        generated.append(
            render_promo_screenshot(
                raw_screenshot=raw_path,
                headline=str(shot_cfg.get("headline", app_name)),
                subheadline=str(shot_cfg.get("subheadline", tagline)),
                primary_hex=str(shot_cfg.get("primary_color", primary)),
                secondary_hex=str(shot_cfg.get("secondary_color", secondary)),
                accent_hex=str(shot_cfg.get("accent_color", accent)),
                output_path=out_dir / f"screenshot_{idx:02d}_1080x1920.png",
                font_bold=font_bold,
                font_regular=font_regular,
            )
        )

    generated.append(
        write_release_notes(
            app_name=app_name,
            version=version,
            highlights_en=list(config.get("highlights_en", ["Faster startup and smoother Material 3 UI", "Stability improvements"])),
            highlights_bn=list(config.get("highlights_bn", ["আরও দ্রুত ও স্মুথ ম্যাটেরিয়াল ৩ ডিজাইন", "ছোটখাটো বাগ ফিক্স ও পারফরম্যান্স উন্নতি"])),
            output_path=out_dir / "RELEASE_NOTES.md",
        )
    )
    return generated


def smart_fit_to_size(
    source_path: pathlib.Path,
    target_size: tuple[int, int],
    output_path: pathlib.Path,
    *,
    mode: str = "cover",
) -> pathlib.Path:
    """Resizes any AI-generated artwork to exact Play Store pixel dimensions
    without distortion.

    - mode='cover': scales proportionally and center-crops cleanly.
    - mode='contain': keeps 100% of the artwork visible over a smoothly blurred
      matching backdrop (never clips headlines or mascots!).
    """
    tw, th = target_size
    with Image.open(source_path) as raw:
        img = raw.convert("RGB")
        if mode == "contain":
            # Blurred edge-matched background
            bg_scale = max(tw / img.width, th / img.height)
            bg = img.resize(
                (max(tw, int(img.width * bg_scale)), max(th, int(img.height * bg_scale))),
                Image.Resampling.LANCZOS,
            )
            left = (bg.width - tw) // 2
            top = (bg.height - th) // 2
            bg = bg.crop((left, top, left + tw, top + th)).filter(ImageFilter.GaussianBlur(radius=28))

            fg_scale = min(tw / img.width, th / img.height)
            fg = img.resize(
                (max(1, int(img.width * fg_scale)), max(1, int(img.height * fg_scale))),
                Image.Resampling.LANCZOS,
            )
            bg.paste(fg, ((tw - fg.width) // 2, (th - fg.height) // 2))
            result = bg
        else:
            scale = max(tw / img.width, th / img.height)
            resized = img.resize(
                (max(tw, int(img.width * scale)), max(th, int(img.height * scale))),
                Image.Resampling.LANCZOS,
            )
            left = (resized.width - tw) // 2
            top = (resized.height - th) // 2
            result = resized.crop((left, top, left + tw, top + th))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.save(output_path, format="PNG", optimize=True)
    return output_path


def run_finalize(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="store_launch_kit.py finalize",
        description="Snap AI-generated visuals to exact Google Play Console PNG dimensions.",
    )
    parser.add_argument("--feature-graphic", type=pathlib.Path, help="AI feature graphic image")
    parser.add_argument("--screenshots", nargs="*", type=pathlib.Path, default=[], help="AI promo screenshots")
    parser.add_argument("--icon", type=pathlib.Path, help="AI app icon image")
    parser.add_argument("--fit", choices=("cover", "contain"), default="contain", help="Fit strategy (default: contain so no headline/mascot is clipped)")
    parser.add_argument("--name", default="My Flutter App", help="App display name for RELEASE_NOTES.md")
    parser.add_argument("--version", default="1.0.0", help="Release version string")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("play_store_ready"), help="Output directory")
    args = parser.parse_args(argv)

    written: list[pathlib.Path] = []
    if args.feature_graphic and args.feature_graphic.is_file():
        written.append(
            smart_fit_to_size(
                args.feature_graphic,
                (1024, 500),
                args.out / "feature_graphic_1024x500.png",
                mode=args.fit,
            )
        )
    if args.icon and args.icon.is_file():
        written.append(
            smart_fit_to_size(
                args.icon,
                (512, 512),
                args.out / "store_icon_512x512.png",
                mode="cover",
            )
        )
    for idx, shot in enumerate(args.screenshots, start=1):
        if shot.is_file():
            written.append(
                smart_fit_to_size(
                    shot,
                    (1080, 1920),
                    args.out / f"screenshot_{idx:02d}_1080x1920.png",
                    mode=args.fit,
                )
            )
    written.append(
        write_release_notes(
            app_name=args.name,
            version=args.version,
            highlights_en=["Fresh new UI & performance improvements", "Bug fixes and stability polish"],
            highlights_bn=["নতুন ডিজাইন ও আরও দ্রুত পারফরম্যান্স", "ছোটখাটো বাগ ফিক্স এবং স্থায়িত্ব বৃদ্ধি"],
            output_path=args.out / "RELEASE_NOTES.md",
        )
    )
    for f in written:
        print(f"[OK] {f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(argv) if argv is not None else None
    if raw_argv and raw_argv[0] == "finalize":
        return run_finalize(raw_argv[1:])
    if raw_argv is None:
        import sys
        if len(sys.argv) > 1 and sys.argv[1] == "finalize":
            return run_finalize(sys.argv[2:])

    parser = argparse.ArgumentParser(description="Generate Play Store launch graphics & release notes.")
    parser.add_argument("--config", type=pathlib.Path, help="Path to store_pack.json")
    parser.add_argument("--name", default="My Flutter App", help="App display name (when not using --config)")
    parser.add_argument("--tagline", default="Built with Flutter Studio", help="Short app tagline")
    parser.add_argument("--primary", default="#0F172A", help="Gradient start hex color")
    parser.add_argument("--secondary", default="#1D4ED8", help="Gradient end hex color")
    parser.add_argument("--accent", default="#38BDF8", help="Accent hex color")
    parser.add_argument("--version", default="1.0.0", help="Release version string")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("store_pack_out"), help="Output directory")
    args = parser.parse_args(argv)

    if args.config:
        cfg = json.loads(args.config.read_text(encoding="utf-8"))
        base_dir = args.config.resolve().parent
    else:
        cfg = {
            "app_name": args.name,
            "tagline": args.tagline,
            "version": args.version,
            "primary_color": args.primary,
            "secondary_color": args.secondary,
            "accent_color": args.accent,
        }
        base_dir = pathlib.Path.cwd()

    files = build_from_config(cfg, args.out, base_dir)
    for f in files:
        print(f"[OK] {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
