# store_launch_kit

1-command Play Store Launch Pack generator — skip hours of Canva work before every release!

Generates exact Google Play Store dimensions from raw screenshots (e.g. `flutter-builder`'s `tool/local_screenshots.py` output):

- **Feature Graphic**: `feature_graphic_1024x500.png` (`1024×500`)
- **Framed Promo Screenshots**: `screenshot_01_1080x1920.png` (`1080×1920` 9:16 with gradient backdrop, centered headlines & rounded dark phone bezel)
- **High-Res Store Icon**: `store_icon_512x512.png` (`512×512`)
- **Release Notes & Launch Checklist**: `RELEASE_NOTES.md` (EN & বাংলা blocks capped under Play Store's 500-char limit)

## Install

```bash
pip install -r requirements.txt
```

## Quick Start

```bash
# Quick 1-liner:
python3 store_launch_kit.py \
  --name "Khoroch Diary" \
  --tagline "Offline-first personal finance & daily khata" \
  --primary "#0F172A" --secondary "#0F766E" --accent "#2DD4BF" \
  --out dist/

# Or full config with framed screenshots:
python3 store_launch_kit.py --config example/store_pack.json --out dist/
```

*(For crisp Bengali text inside PNGs, pass `"font_bold": "/path/to/NotoSansBengali-Bold.ttf"` in `store_pack.json`.)*

## Test

```bash
pytest -q
```
