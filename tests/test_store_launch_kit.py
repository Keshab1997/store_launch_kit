from __future__ import annotations

import json
import pathlib

from PIL import Image

import store_launch_kit as kit


def test_generates_exact_play_store_dimensions(tmp_path: pathlib.Path) -> None:
    # Create a dummy raw mobile screenshot
    raw_shot = tmp_path / "raw_home.png"
    Image.new("RGB", (412, 915), (30, 41, 59)).save(raw_shot)

    cfg_path = tmp_path / "store_pack.json"
    cfg_path.write_text(
        json.dumps(
            {
                "app_name": "Khoroch Diary",
                "tagline": "Smart Offline Khata",
                "version": "1.2.0",
                "hero_screenshot": "raw_home.png",
                "screenshots": [
                    {
                        "input": "raw_home.png",
                        "headline": "Track Every Rupee",
                        "subheadline": "100% offline with encrypted backup",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    rc = kit.main(["--config", str(cfg_path), "--out", str(out_dir)])
    assert rc == 0

    fg = out_dir / "feature_graphic_1024x500.png"
    icon = out_dir / "store_icon_512x512.png"
    shot = out_dir / "screenshot_01_1080x1920.png"
    notes = out_dir / "RELEASE_NOTES.md"

    assert fg.is_file()
    assert icon.is_file()
    assert shot.is_file()
    assert notes.is_file()

    with Image.open(fg) as im:
        assert im.size == (1024, 500)
    with Image.open(icon) as im:
        assert im.size == (512, 512)
    with Image.open(shot) as im:
        assert im.size == (1080, 1920)

    text = notes.read_text(encoding="utf-8")
    assert "Khoroch Diary v1.2.0" in text
    assert "app-ads.txt" in text


def test_extract_app_brief_reads_colors_niche_and_screenshots(tmp_path: pathlib.Path) -> None:
    import extract_app_brief as brief_tool

    app = tmp_path / "quizbaaz_demo"
    (app / "lib").mkdir(parents=True)
    (app / ".agent-screens").mkdir(parents=True)
    (app / "pubspec.yaml").write_text(
        "name: quizbaaz_demo\ndescription: Personal AI textbook tutor & quiz app\nversion: 2.1.0+12\n",
        encoding="utf-8",
    )
    (app / "lib" / "theme.dart").write_text(
        "const primary = Color(0xFF6D28D9); const accent = Color(0xFFFACC15);",
        encoding="utf-8",
    )
    Image.new("RGB", (412, 915), (20, 16, 60)).save(app / ".agent-screens" / "ai_book_buddy.png")

    out = tmp_path / "brief_out"
    rc = brief_tool.main(["--app", str(app), "--out", str(out)])
    assert rc == 0

    data = json.loads((out / "store_brief.json").read_text(encoding="utf-8"))
    assert data["niche"] == "education"
    assert data["theme_colors"]["primary"] == "#6D28D9"
    assert len(data["screenshots"]) == 1
    assert len(data["prompts"]["play_store_screenshots"]) == 1
    assert "Pixar-style 3D Indian student" in data["prompts"]["promo_poster_4x5"]["prompt"]
    assert (out / "AI_PROMPTS.md").is_file()


def test_finalize_snaps_arbitrary_ai_images_to_exact_play_store_specs(tmp_path: pathlib.Path) -> None:
    ai_fg = tmp_path / "ai_feature.png"
    ai_shot = tmp_path / "ai_shot.png"
    ai_icon = tmp_path / "ai_icon.png"
    Image.new("RGB", (1536, 1024), (79, 70, 229)).save(ai_fg)
    Image.new("RGB", (896, 1152), (30, 27, 75)).save(ai_shot)
    Image.new("RGB", (1024, 1024), (15, 118, 110)).save(ai_icon)

    out = tmp_path / "ready"
    rc = kit.main([
        "finalize",
        "--feature-graphic", str(ai_fg),
        "--screenshots", str(ai_shot),
        "--icon", str(ai_icon),
        "--name", "QuizBaaz",
        "--version", "2.1.0",
        "--out", str(out),
    ])
    assert rc == 0

    with Image.open(out / "feature_graphic_1024x500.png") as im:
        assert im.size == (1024, 500)
    with Image.open(out / "screenshot_01_1080x1920.png") as im:
        assert im.size == (1080, 1920)
    with Image.open(out / "store_icon_512x512.png") as im:
        assert im.size == (512, 512)

