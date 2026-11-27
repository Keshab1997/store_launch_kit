# AI Agent Playbook — High-Impact Play Store Graphics & Promo Posters

This playbook tells **Arena / AI coding agents** how to design agency-grade Play Store Feature Graphics (`1024×500`), Promo Screenshots (`1080×1920`), and Social Promo Posters (`1080×1350`) automatically from any Flutter app — combining **real captured app screenshots** with **AI-generated 3D mascots, studio lighting, brush-stroke badges, and theme-matched gradients**.

---

## End-to-End 5-Step Agent Pipeline

### Step 1 — Capture Real App Screenshots
Inside the Flutter app repo (which has `flutter-builder`'s Agent Pack installed):
```bash
python3 tool/local_screenshots.py
```
This writes real rendered screens to `.agent-screens/*.png`.

### Step 2 — Extract App Theme Colors, Niche & AI Prompts
```bash
python3 /path/to/store_launch_kit/extract_app_brief.py \
  --app /path/to/flutter_app \
  --out .store-launch
```
Inspect `.store-launch/AI_PROMPTS.md` and `.store-launch/store_brief.json`. It automatically extracts:
- The app's actual **primary / secondary / accent theme colors** from `lib/**/*.dart`
- The right **3D Pixar-style mascot & prop style** for the app's niche (`education`, `finance`, `career`, `utility`)
- Tailored prompts for:
  1. `promo_poster_4x5` (Social / WhatsApp hero poster)
  2. `feature_graphic_1024x500` (Google Play Feature Graphic)
  3. `play_store_screenshots` (`01..05` vertical 9:16 promo screenshots)

### Step 3 — Generate Stunning Visuals with `generate_image`
For each graphic in `.store-launch/AI_PROMPTS.md`, call the agent's image generation tool **passing the real screenshot in `images=[real_screenshot_path]`**:
- Keep the phone screen faithful to the real screenshot (never fabricate fake UI when a real screenshot exists!).
- Follow the signature visual hierarchy:
  - **Deep vibrant gradient** anchored in the app's actual theme colors + soft studio rim lighting
  - **Expressive 3D Pixar-style mascot** pointing naturally toward the tilted smartphone
  - **Bold yellow brush-stroke ribbon** (`NEW FEATURE` / tagline) + crisp high-contrast typography
  - **Rounded white feature pills** with colorful mini-icons (3–4 concise items)
  - **High-contrast CTA pill** at bottom-right (`Start Now >` / `Track Free >`)

### Step 4 — Visually Inspect Every Generated Image
Call `read_file` on every generated PNG/JPG to verify:
- App name and headlines are spelled 100% accurately
- Phone screen matches the real app screenshot cleanly
- No awkward hands, clipped headlines, or muddy contrast
- Re-generate any slide that misses the quality bar.

### Step 5 — Snap to Exact Google Play Console Pixel Specs
AI models output square/4:3/16:9 sizes that Google Play Console rejects if off by even 1 pixel. Run `finalize` to lock every asset to exact store dimensions without stretching:
```bash
python3 /path/to/store_launch_kit/store_launch_kit.py finalize \
  --feature-graphic .store-launch/ai_raw/feature_graphic.png \
  --screenshots .store-launch/ai_raw/shot_01.png .store-launch/ai_raw/shot_02.png \
  --icon .store-launch/ai_raw/icon.png \
  --name "QuizBaaz" \
  --version "2.0.0" \
  --out .store-launch/play_store_ready
```
Outputs guaranteed Google Play Console sizes:
- `feature_graphic_1024x500.png` (exact `1024×500`)
- `screenshot_01_1080x1920.png`, ... (exact `1080×1920`)
- `store_icon_512x512.png` (exact `512×512`)
- `RELEASE_NOTES.md` (EN & বাংলা `<500 char` Play Store blocks + checklist)
