# YT-Bot

A free-tier-friendly YouTube comment auto-reply tool for **your own channel**. The Vercel app is the control panel; a Render API handles OAuth and comment processing. Replies are generated only from editable rules (no paid AI API).

## Deployment layout

- **Vercel**: React/Vite dashboard.
- **Render**: FastAPI backend.
- **GitHub Actions**: scheduled polling trigger (every 10 minutes) to keep automation independent of an always-on paid worker.
- **Google YouTube Data API v3**: reads comments and posts replies using your channel's OAuth authorization.

> Free-tier caveat: Render's free web service can sleep when idle, so scheduled runs may be delayed while it wakes. GitHub Actions schedules are best-effort, not exact. This is a zero-cost hobby setup, not guaranteed 24/7 execution.

## Features

- Own-channel OAuth only; verifies the authenticated channel before enabling replies.
- Rule-based reply templates with keyword matching and a safe fallback.
- Replies only to top-level comments on videos belonging to the authenticated channel.
- Skips comments authored by the channel itself, already-replied threads, disabled/held comments, and duplicate comment IDs.
- Dry-run mode enabled by default; turn on posting only after testing.
- Per-run and daily limits to reduce accidental spam and API quota use.
- Dashboard for status, rules, test mode, and manual run.

## Setup

See [DEPLOYMENT.md](DEPLOYMENT.md) for Google Cloud, Render, Vercel, and GitHub Actions setup. Never commit OAuth client secrets, refresh tokens, or the app secret.

## Local development

Backend:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Copy `backend/.env.example` to `backend/.env` and configure the required values. See deployment guide.

## Important

Use this only for genuine, relevant replies to comments on your own channel. Do not use it for bulk, repetitive, deceptive, or unsolicited engagement. Review YouTube API Services Terms and policies before enabling live replies.
