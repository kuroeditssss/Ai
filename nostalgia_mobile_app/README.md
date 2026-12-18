# Nostalgia Cartoon Studio — Android-first starter

This starter preserves the uploaded V9.1 Python engine files under `backend/engines/` and adds a mobile-first web app plus a FastAPI project API.

## Important status

This is the first runnable app foundation, **not a finished APK or a completed video renderer**. Inspection of the supplied ZIP found reusable rendering primitives, but no single end-to-end function that takes a project and produces a finished MP4. The `/projects/{id}/render` endpoint intentionally returns HTTP 501 until that orchestration is implemented; it does not fake a render. AI script generation, Hindi TTS, audio upload, scene timeline, rendering queue and MP4 delivery still need integration.

## Run backend

Python 3.11 recommended. Cairo system libraries and FFmpeg are also needed for the eventual render pipeline. On a Linux host:

```bash
sudo apt-get update
sudo apt-get install -y libcairo2-dev pkg-config ffmpeg python3-dev
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Open `http://HOST:8000/health` and `/docs` to check the API.

## Open the mobile UI

Serve the `web/` directory from a static HTTPS host. In `web/app.js`, configure `API` to your deployed HTTPS backend URL, or set `localStorage.setItem('nostalgia_api','https://YOUR-API-HOST')` in the browser console before reload. Open the website in Android Chrome and use **Add to Home screen**. This gives an installable web-app experience, not a native APK.

## Phone-only development path

Use GitHub in Chrome (Desktop site) to upload this project to a private repository. Deploy the Python backend to a host that supports Cairo + FFmpeg and persistent storage; deploy `web/` as a static site. Keep API keys on the server, never in browser JavaScript. For an APK, add Capacitor and build with a cloud Android build workflow; the Android SDK build is not performed on the phone itself.

## Preserved source engines

- `vector_rig_v8.py`, `vector_rig_v7.py`, `vector_rig_v6.py`, `vector_rig_v5.py`
- `cutout_engine.py`, `sprite_animator.py`, `dialogue_sync.py`, `paper_transitions.py`
- `helper.js` and original `SKILL.md`

Do not overwrite these engine files when implementing the render adapter. Add orchestration in separate modules and create regression tests against the original functions.
