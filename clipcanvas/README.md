# ▰ ClipCanvas — Original Script Storyboard & Caption Planner

Portfolio concept for **Gauri Gandhi** · AI-assisted prototype, not a client engagement.

Plan original short-form scripts before filming, segment into editable caption scenes, estimate narration duration, flag high characters/second and overlong captions, add shot directions and reorder scenes. Export subtitle SRT or full storyboard JSON.

## Run free
Node.js 20+ required.
```sh
npm test
npm start
```
Open http://localhost:8081 (PORT overrides the default).

## Architecture
Vanilla responsive HTML/CSS/JS → Node HTTP JSON API → deterministic script segmentation and timing planner → editable storyboard → SRT / JSON export. No dependencies, remote model, third-party service or billing.

Pacing: 90–220 words/minute. At least 1.2 seconds per cue. Flags: >17 characters/sec, >84 chars, or >7 seconds. These are adjustable editorial decisions, not universal accessibility guarantees. Input and theme are stored locally; storyboard changes are downloadable and otherwise remain in the current page.

## Limitations
Timing is estimated and not aligned with recorded speech. No audio/video generation, subtitle transcription, playback, or publishing. Use original or authorized scripts only. Verify accessibility and actual timings before production.
