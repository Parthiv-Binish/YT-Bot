# YT-Bot — Browser-based YouTube Live Chat

YT-Bot uses a Chrome extension to read and send messages through the YouTube live-chat interface already open in your own signed-in Chrome profile. It does **not** use the YouTube Data API or Google OAuth.

## How it works

1. Add a public livestream URL in the Vercel dashboard.
2. Install the unpacked Chrome extension from the `extension/` folder.
3. Enter the Render backend URL and the dashboard password in the extension popup.
4. Sign in to YouTube normally in Chrome and open the livestream chat.
5. The extension observes new chat messages, asks the Render backend for a Gemini reply, and types/sends the reply through the visible YouTube chat interface.

The Google login stays in your local Chrome profile. The extension sends only the chat text, author, stream ID and dashboard authentication token to your backend for processing.

## Free-tier limitations

- Chrome and the livestream chat must stay open. This is not a cloud 24/7 bot.
- YouTube can change its page structure, which may break selectors until the extension is updated.
- Chat restrictions, slow mode, moderation, account eligibility and YouTube policies still apply.
- Gemini free-tier quotas vary. Replies can be delayed by network latency or quota limits.
- Dry-run is enabled by default. Review output before enabling live sending.

## Install extension

Open `chrome://extensions`, enable Developer mode, click **Load unpacked**, and select this repository's `extension` folder. In the extension popup, enter the Render API URL and the same dashboard password used for the web dashboard.

## Deploy

The dashboard is hosted on Vercel; the FastAPI backend and Gemini calls run on Render; PostgreSQL is hosted on Neon. Configure `DATABASE_URL`, `ADMIN_PASSWORD`, and `GEMINI_API_KEY` in Render. The frontend needs `VITE_API_URL` set to the Render backend URL.

## Safety

Automated chat can be disruptive. Use a conservative daily cap, keep dry-run enabled for testing, and follow YouTube's policies and the stream's chat rules. The extension does not bypass moderation or account restrictions.
