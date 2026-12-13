# Upgrading Miss Lily to Live Real-Time Streaming (~$0.01/min with Simli)

Right now, Miss Lily runs on a **$0/min** Render Static Site using pre-rendered lip-synced MP4 clips (`videos/*.mp4`) generated locally on `us-agents` with Kokoro TTS + SadTalker.

When you're ready to add **free-form live AI conversation** where Miss Lily lip-syncs any dynamic reply in real time, **Simli** is the cheapest photorealistic option (~$0.01/min on the $10/mo Hobby plan for 1,000 minutes; 50 free minutes/month to test).

## Minimal Architecture Change
A static HTML page cannot hold API keys safely. Switching to live mode only requires:

1. **Change Render service type** from Static Site to a single lightweight **Node Web Service** (free or $7/mo Starter) running `server/simli-token-server.mjs`, which serves the existing static files (`index.html`, `teacher.jpg`, `videos/`) plus two tiny endpoints:
   - `POST /api/simli-token` — calls Simli's session API with `SIMLI_API_KEY` + `SIMLI_FACE_ID` and returns a short-lived WebRTC session token to the browser.
   - `POST /api/tts` — converts dynamic text to 16 kHz PCM audio (using OpenAI `tts-1` ~$0.015/1K chars, ElevenLabs, or a Tailscale/tunneled Kokoro endpoint on `us-agents` for $0).
2. **Create Miss Lily's Simli Face ID:** Upload `teacher.jpg` once in the Simli dashboard (or API) and save the returned `faceId` as `SIMLI_FACE_ID`.
3. **Flip one flag in `index.html`:** Set `LIVE_AVATAR_CONFIG.enabled = true` and attach the `simli-client` WebRTC MediaStream to `#talkVideo` for any line not found in `videos/manifest.json` (keeping pre-rendered clips for scripted lines so you still pay $0/min for intros and explanations!).

## Environment Variables Needed on Render
- `SIMLI_API_KEY` — from https://app.simli.com
- `SIMLI_FACE_ID` — custom face created from `teacher.jpg`
- `OPENAI_API_KEY` (optional, if using OpenAI `tts-1` for dynamic speech; omit if routing `/api/tts` to local Kokoro on `us-agents`)

## Cost Estimate (Hybrid: Pre-rendered Scripted + Live Dynamic)
- Scripted intros/explanations: **$0/min** (played from `videos/*.mp4`)
- Dynamic live tutoring replies: **~$0.01/min** (Simli Hobby $10/mo = 1,000 min) + TTS (~$0.002/min with OpenAI `tts-1` or $0 with self-hosted Kokoro)
