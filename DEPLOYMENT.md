# Deploy YT-Bot (browser extension edition)

## Required services

- GitHub repository
- Render free web service (FastAPI)
- Neon PostgreSQL database
- Vercel (React dashboard)
- Google AI Studio Gemini API key

This version does **not** use the YouTube Data API, Google OAuth, or YouTube API credentials.

## 1. Neon database

Create a Neon PostgreSQL project, copy its connection string, and add it to Render as `DATABASE_URL`. The backend creates its tables on startup.

## 2. Render backend

Create a Render Web Service from this repository:
- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Plan: Free

Set environment variables:
- `DATABASE_URL`: Neon connection string
- `ADMIN_PASSWORD`: a strong unique dashboard password
- `GEMINI_API_KEY`: key from [Google AI Studio](https://aistudio.google.com/apikey)
- `GEMINI_MODEL`: `gemini-2.5-flash`
- `FRONTEND_URL`: Vercel dashboard URL

Check `https://YOUR-RENDER-SERVICE.onrender.com/health`.

## 3. Vercel dashboard

Import the repository into Vercel:
- Root directory: `frontend`
- Framework: Vite
- Environment variable: `VITE_API_URL` = Render service URL (no trailing slash)

Deploy the dashboard. Add its exact URL to Render's `FRONTEND_URL` and redeploy the backend.

## 4. Install the Chrome extension

1. Download the repository ZIP from GitHub and extract it.
2. In Chrome, open `chrome://extensions`.
3. Turn on Developer mode.
4. Click **Load unpacked** and select the extracted `extension` folder.
5. Click the YT-Bot extension icon.
6. Enter the Render API URL and your `ADMIN_PASSWORD`, then save.
7. Sign in to YouTube normally in that same Chrome profile.
8. Open the YT-Bot dashboard, add a livestream URL, and open that livestream's chat in Chrome.

The extension reads chat in the browser and submits incoming message text to Render for Gemini generation. When dry-run is disabled, it types the reply into the live chat UI and clicks Send.

## 5. Test safely

Dry-run is enabled by default. Check the dashboard activity log and generated replies first. Disable dry-run only when you are satisfied with the output.

## Important limitations

- Chrome must remain open and signed in, with the target livestream chat loaded. This is not a 24/7 cloud bot.
- YouTube's web UI can change, so DOM selectors may need maintenance.
- Posting can fail if chat is subscriber-only, members-only, slow-mode limited, unavailable, or your account is restricted.
- The extension cannot bypass moderation, bans, or YouTube rules.
- Gemini free-tier limits vary by model and account. Every eligible text message triggers a generation attempt, subject to the configured daily cap.
- Render's free service may sleep when idle, adding cold-start delay.
