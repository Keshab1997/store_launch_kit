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
