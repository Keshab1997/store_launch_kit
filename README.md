# store_launch_kit

**AI-First Play Store Launch Pack Toolkit** — built so any **Arena AI agent** (or you locally) can take a Flutter app's **real captured screenshots + theme colors**, generate agency-grade 3D-mascot promo posters & Play Store visuals, and lock every asset to exact Google Play Console pixel specs!

---

## Two Modes

### 1. AI Agent Design Mode *(Recommended — Agency-Grade 3D Mascot + Real UI)*
Read the full SOP in [`AGENT_DESIGN_PLAYBOOK.md`](AGENT_DESIGN_PLAYBOOK.md):

1. **Capture real screenshots** inside any `flutter-builder` app:
   ```bash
   python3 tool/local_screenshots.py
   ```
2. **Extract theme colors, app niche & tailored AI image prompts**:
   ```bash
   python3 extract_app_brief.py --app /path/to/your_app --out .store-launch
   ```
   Generates `.store-launch/store_brief.json` and `.store-launch/AI_PROMPTS.md` (with exact prompts for a 4:5 Social Promo Poster, `1024×500` Feature Graphic, and `1080×1920` Promo Screenshots — each referencing your real captured screenshot!).
3. **Generate visuals via Arena AI `generate_image`** passing each real `.agent-screens/*.png` in `images=[...]`.
4. **Snap AI outputs to exact Google Play Console pixel specs** (zero rejection, zero clipping):
   ```bash
   python3 store_launch_kit.py finalize \
     --feature-graphic .store-launch/ai_raw/feature_graphic.png \
     --screenshots .store-launch/ai_raw/shot_01.png .store-launch/ai_raw/shot_02.png \
     --icon .store-launch/ai_raw/icon.png \
     --name "QuizBaaz" --version "2.1.0" \
     --out .store-launch/play_store_ready
   ```

### 2. Instant Offline Fallback Mode *(No AI Needed)*
```bash
python3 store_launch_kit.py --config example/store_pack.json --out dist/
```
Generates crisp frosted-glass `feature_graphic_1024x500.png`, framed `screenshot_01_1080x1920.png`, `store_icon_512x512.png`, and `RELEASE_NOTES.md` in 1 second.

## Install & Test

```bash
pip install -r requirements.txt
pytest -q
```
