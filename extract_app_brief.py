#!/usr/bin/env python3
"""extract_app_brief.py — Auto-inspects any Flutter app and builds ready-to-run
AI image-generation prompts (QuizBaaz-style 3D mascot + real app screenshot
composites) matching the app's own theme colors and features.

Usage:
  python3 extract_app_brief.py --app /path/to/flutter_app --out .store-launch
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import subprocess
import sys
from typing import Any

COLOR_HEX_RE = re.compile(r"Color\(\s*0x[Ff]{2}([0-9A-Fa-f]{6})\s*\)")
IGNORED_COLORS = {
    "FFFFFF", "000000", "F8FAFC", "F1F5F9", "E2E8F0", "CBD5E1",
    "94A3B8", "64748B", "475569", "334155", "1E293B", "0F172A",
    "111827", "1F2937", "374151", "9CA3AF", "D1D5DB", "E5E7EB",
    "F3F4F6", "F9FAFB", "FAFAFA", "EEEEEE", "E0E0E0", "BDBDBD",
    "9E9E9E", "757575", "616161", "424242", "212121",
}

NICHE_PRESETS: list[tuple[tuple[str, ...], dict[str, Any]]] = [
    (
        ("quiz", "exam", "study", "grammar", "speak", "english", "tutor", "mcq", "learn"),
        {
            "niche": "education",
            "mascot": (
                "an expressive, cheerful Pixar-style 3D Indian student character "
                "wearing a vibrant hoodie matching the app's primary theme color, "
                "holding a sleek notebook under one arm and pointing excitedly toward the phone"
            ),
            "props": "glowing yellow lightbulb doodle, floating sparkles, tiny graduation cap accent",
            "cta": "Start Learning >",
        },
    ),
    (
        ("khoroch", "khata", "expense", "spend", "finance", "money", "budget", "cash", "pos"),
        {
            "niche": "finance",
            "mascot": (
                "a friendly, confident Pixar-style 3D young Indian professional / shop owner "
                "in smart casual wear matching the app's primary theme color, "
                "holding a neat digital ledger and pointing proudly toward the smartphone"
            ),
            "props": "subtle glowing rupee coin sparkles, rising savings arrow, shield badge",
            "cta": "Track Free >",
        },
    ),
    (
        ("job", "karma", "karmo", "career", "vacancy", "psc", "govt", "sarkari"),
        {
            "niche": "career",
            "mascot": (
                "an optimistic, sharp Pixar-style 3D young Indian graduate wearing a clean "
                "smart-casual jacket matching the app's primary theme color, "
                "holding a folder and pointing enthusiastically toward the phone"
            ),
            "props": "glowing calendar reminder bell, checkmark sparks, subtle star accents",
            "cta": "Explore Jobs >",
        },
    ),
    (
        ("scan", "ocr", "doc", "pdf", "note", "keep", "vault", "remove", "tool"),
        {
            "niche": "utility",
            "mascot": (
                "a bright, modern Pixar-style 3D Indian creator / student wearing a stylish "
                "jacket matching the app's primary theme color, gesturing cleanly toward the phone"
            ),
            "props": "soft glowing scan beam, crisp floating document icon, sparkle accents",
            "cta": "Try Free >",
        },
    ),
]

DEFAULT_NICHE: dict[str, Any] = {
    "niche": "general",
    "mascot": (
        "a friendly, energetic Pixar-style 3D young Indian user wearing a vibrant hoodie "
        "matching the app's primary theme color, smiling warmly and pointing toward the phone"
    ),
    "props": "subtle glowing sparkles, floating UI accent icons",
    "cta": "Start Now >",
}


def parse_pubspec(app_dir: pathlib.Path) -> dict[str, str]:
    pub = app_dir / "pubspec.yaml"
    info = {"package_name": app_dir.name, "display_name": app_dir.name.replace("_", " ").replace("-", " ").title(), "description": "", "version": "1.0.0"}
    if not pub.is_file():
        return info
    text = pub.read_text(encoding="utf-8", errors="ignore")
    m_name = re.search(r"^name:\s*([^\s#]+)", text, re.M)
    if m_name:
        pkg = m_name.group(1).strip().strip("'\"")
        info["package_name"] = pkg
        info["display_name"] = pkg.replace("_", " ").replace("-", " ").title()
    m_ver = re.search(r"^version:\s*([^\s+#]+)", text, re.M)
    if m_ver:
        info["version"] = m_ver.group(1).strip().strip("'\"")
    m_desc = re.search(r"^description:\s*(.+)", text, re.M)
    if m_desc:
        desc = m_desc.group(1).strip().strip("'\"")
        if desc not in (">", ">-", "|", "|-"):
            info["description"] = desc
    # Also check app_config.dart for a nicer display title if present
    for cfg in app_dir.glob("lib/**/app_config.dart"):
        ctext = cfg.read_text(encoding="utf-8", errors="ignore")
        m_title = re.search(r"appName\s*=\s*['\"]([^'\"]+)['\"]", ctext)
        if m_title:
            info["display_name"] = m_title.group(1).strip()
            break
    return info


def extract_theme_colors(app_dir: pathlib.Path) -> dict[str, str]:
    lib_dir = app_dir / "lib"
    counts: collections.Counter[str] = collections.Counter()
    if lib_dir.is_dir():
        for dart_file in lib_dir.rglob("*.dart"):
            text = dart_file.read_text(encoding="utf-8", errors="ignore")
            for match in COLOR_HEX_RE.finditer(text):
                hx = match.group(1).upper()
                if hx not in IGNORED_COLORS:
                    counts[hx] += 1

    ranked = [f"#{hx}" for hx, _ in counts.most_common(4)]
    primary = ranked[0] if len(ranked) >= 1 else "#4F46E5"
    secondary = ranked[1] if len(ranked) >= 2 else "#1E1B4B"
    accent = ranked[2] if len(ranked) >= 3 else "#FACC15"
    return {
        "primary": primary,
        "secondary": secondary,
        "accent": accent,
        "detected": ", ".join(ranked) if ranked else "default studio palette",
    }


def detect_niche(text: str) -> dict[str, Any]:
    low = text.lower()
    for keywords, preset in NICHE_PRESETS:
        if any(kw in low for kw in keywords):
            return dict(preset)
    return dict(DEFAULT_NICHE)


def discover_screenshots(app_dir: pathlib.Path, *, run_capture: bool = False) -> list[str]:
    if run_capture:
        runner = app_dir / "tool" / "local_screenshots.py"
        if runner.is_file():
            subprocess.run([sys.executable, str(runner)], cwd=str(app_dir), check=False)

    found: list[pathlib.Path] = []
    for folder in (".agent-screens", "screenshots", "assets/screenshots"):
        d = app_dir / folder
        if d.is_dir():
            found.extend(sorted(p for p in d.rglob("*.png") if p.is_file()))
    return [str(p.resolve()) for p in found[:6]]


def build_promo_poster_prompt(
    *,
    app_name: str,
    headline: str,
    subheadline: str,
    features: list[str],
    colors: dict[str, str],
    niche: dict[str, Any],
    has_screenshot: bool,
) -> str:
    feat_list = "; ".join(f'"{f}"' for f in features[:4])
    phone_clause = (
        "On the right side, a sleek dark smartphone tilted slightly (about 6 degrees) with a subtle glowing rim, "
        "displaying the EXACT attached app screenshot crisply and legibly on its screen without altering or scrambling the real UI text."
        if has_screenshot
        else "On the right side, a sleek dark smartphone tilted slightly (about 6 degrees) with a subtle glowing rim, displaying a clean modern dark-mode mobile UI for the app."
    )
    return (
        f"High-impact vertical 4:5 promotional poster for the mobile app '{app_name}', styled like a premium modern Play Store & social media hero graphic. "
        f"Background: rich deep studio gradient anchored in the app's theme colors ({colors['secondary']} blending into glowing {colors['primary']} light rays and soft bokeh flares). "
        f"Top-left: crisp '{app_name}' logo with a bright glowing icon. "
        f"Top-right: vibrant yellow brush-stroke ribbon badge reading 'NEW FEATURE', beneath it bold clean white & bright yellow ({colors['accent']}) headline '{headline}' and energetic subheadline '{subheadline}'. "
        f"Left side: {niche['mascot']}, surrounded by {niche['props']}. "
        f"Lower-left stacked neatly in front of the mascot: 4 crisp white rounded pill badges with colorful mini-icons reading {feat_list}, plus a bold yellow brush-stroke banner at the bottom-left saying 'Made for Smart Users!'. "
        f"{phone_clause} "
        f"Bottom-right corner: bright yellow rounded pill CTA button reading '{niche['cta']}'. "
        f"Ultra-clean typography, zero spelling errors, vibrant studio contrast, zero watermarks."
    )


def build_feature_graphic_prompt(
    *,
    app_name: str,
    headline: str,
    subheadline: str,
    features: list[str],
    colors: dict[str, str],
    niche: dict[str, Any],
    has_screenshot: bool,
) -> str:
    pills = ", ".join(f'"{f}"' for f in features[:3])
    phone_clause = (
        "On the right third, a sleek angled smartphone with glowing rim displaying the EXACT attached app screenshot cleanly and legibly."
        if has_screenshot
        else "On the right third, a sleek angled smartphone showcasing a clean, modern app interface."
    )
    return (
        f"Wide 16:9 / 1024x500 Google Play Store Feature Graphic banner for '{app_name}'. "
        f"Background: vibrant glowing dark-to-rich gradient matching the app's theme colors ({colors['secondary']} and {colors['primary']}) with energetic light streaks and {niche['props']}. "
        f"Left side: {niche['mascot']} (upper torso framing) gesturing toward the center-right. "
        f"Center: bold high-contrast white and {colors['accent']} title '{app_name}' with subtitle '{headline} — {subheadline}', and 3 crisp compact rounded feature pills ({pills}). "
        f"{phone_clause} "
        f"Leave generous safe padding around all edges so nothing is clipped when cropped to 1024x500. Crisp commercial typography, no spelling mistakes, no watermarks."
    )


def build_store_screenshot_prompt(
    *,
    app_name: str,
    slide_number: int,
    slide_headline: str,
    slide_sub: str,
    colors: dict[str, str],
    niche: dict[str, Any],
) -> str:
    return (
        f"Vertical 9:16 Google Play Store promo screenshot #{slide_number} for '{app_name}'. "
        f"Background: sleek vibrant gradient matching {colors['secondary']} and {colors['primary']} with soft studio glow, subtle geometric light waves, and {niche['props']}. "
        f"Top 26% of frame: bright compact yellow accent pill badge + bold, super-clean white & {colors['accent']} headline '{slide_headline}' and concise subheadline '{slide_sub}'. "
        f"Lower 72% of frame: a realistic modern bezel-less smartphone centered cleanly (slight 3D perspective depth & soft shadow) displaying the EXACT attached real app screenshot verbatim and pixel-sharp with zero distorted UI text. "
        f"Professional Play Store App Store Optimization (ASO) visual polish, crisp legibility, zero watermarks."
    )


def generate_brief(
    app_dir: pathlib.Path,
    out_dir: pathlib.Path,
    *,
    headline: str | None = None,
    subheadline: str | None = None,
    features: list[str] | None = None,
    capture: bool = False,
) -> dict[str, Any]:
    pub = parse_pubspec(app_dir)
    colors = extract_theme_colors(app_dir)
    niche = detect_niche(f"{pub['package_name']} {pub['display_name']} {pub['description']}")
    shots = discover_screenshots(app_dir, run_capture=capture)

    app_name = pub["display_name"]
    final_headline = headline or f"Smart {app_name}"
    final_sub = subheadline or (pub["description"] or "Fast, simple & offline-ready mobile experience")
    final_features = features or [
        "Fast & Simple UI",
        "Works Offline",
        "English & Bangla",
        "Free to Start",
    ]

    hero_shot = shots[0] if shots else None
    prompts: dict[str, Any] = {
        "promo_poster_4x5": {
            "reference_image": hero_shot,
            "target_size": "1080x1350",
            "prompt": build_promo_poster_prompt(
                app_name=app_name,
                headline=final_headline,
                subheadline=final_sub,
                features=final_features,
                colors=colors,
                niche=niche,
                has_screenshot=hero_shot is not None,
            ),
        },
        "feature_graphic_1024x500": {
            "reference_image": hero_shot,
            "target_size": "1024x500",
            "prompt": build_feature_graphic_prompt(
                app_name=app_name,
                headline=final_headline,
                subheadline=final_sub,
                features=final_features,
                colors=colors,
                niche=niche,
                has_screenshot=hero_shot is not None,
            ),
        },
        "play_store_screenshots": [],
    }

    for i, shot_path in enumerate(shots[:5], start=1):
        stem = pathlib.Path(shot_path).stem.replace("_", " ").replace("-", " ").title()
        prompts["play_store_screenshots"].append(
            {
                "index": i,
                "reference_image": shot_path,
                "target_size": "1080x1920",
                "prompt": build_store_screenshot_prompt(
                    app_name=app_name,
                    slide_number=i,
                    slide_headline=f"{stem} Made Simple",
                    slide_sub=final_sub[:70],
                    colors=colors,
                    niche=niche,
                ),
            }
        )

    brief = {
        "app_name": app_name,
        "package_name": pub["package_name"],
        "version": pub["version"],
        "description": pub["description"],
        "theme_colors": colors,
        "niche": niche["niche"],
        "screenshots": shots,
        "features": final_features,
        "prompts": prompts,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "store_brief.json").write_text(json.dumps(brief, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        f"# AI Store Design Prompts — {app_name} (v{pub['version']})",
        "",
        f"- **Theme Colors**: Primary `{colors['primary']}` · Secondary `{colors['secondary']}` · Accent `{colors['accent']}` (detected: `{colors['detected']}`)",
        f"- **Detected Niche**: `{niche['niche']}`",
        f"- **Captured Screenshots**: {len(shots)} file(s)",
        "",
        "## 1. Social / Hero Promo Poster (4:5 — QuizBaaz Reference Style)",
        f"- Pass reference image: `{hero_shot or '(capture screenshots first via tool/local_screenshots.py)'}`",
        "```text",
        prompts["promo_poster_4x5"]["prompt"],
        "```",
        "",
        "## 2. Google Play Feature Graphic (1024×500)",
        f"- Pass reference image: `{hero_shot or '(optional)'}`",
        "```text",
        prompts["feature_graphic_1024x500"]["prompt"],
        "```",
        "",
        "## 3. Play Store Vertical Promo Screenshots (1080×1920)",
    ]
    if not prompts["play_store_screenshots"]:
        md_lines.append("*(No `.agent-screens/*.png` found yet — run `python3 tool/local_screenshots.py` in the app repo first, then re-run `extract_app_brief.py`.)*")
    else:
        for item in prompts["play_store_screenshots"]:
            md_lines.extend([
                f"### Slide {item['index']:02d}",
                f"- Pass reference image: `{item['reference_image']}`",
                "```text",
                item["prompt"],
                "```",
                "",
            ])

    (out_dir / "AI_PROMPTS.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return brief


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract app theme/screenshots and generate AI Play Store design prompts.")
    parser.add_argument("--app", type=pathlib.Path, required=True, help="Path to Flutter app repo")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path(".store-launch"), help="Output directory")
    parser.add_argument("--headline", help="Optional custom hero headline")
    parser.add_argument("--subheadline", help="Optional custom subheadline")
    parser.add_argument("--features", nargs="+", help="Up to 4 short feature pill labels")
    parser.add_argument("--capture", action="store_true", help="Run tool/local_screenshots.py first if present")
    args = parser.parse_args(argv)

    brief = generate_brief(
        args.app.resolve(),
        args.out.resolve(),
        headline=args.headline,
        subheadline=args.subheadline,
        features=args.features,
        capture=args.capture,
    )
    print(f"[OK] Brief written for {brief['app_name']} -> {args.out / 'store_brief.json'}")
    print(f"[OK] AI prompts written -> {args.out / 'AI_PROMPTS.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
