# Deployment guide — free-tier YouTube Live Chat bot

## Accounts and services

- GitHub repository
- Render free web service
- Vercel dashboard
- Neon free PostgreSQL database (persistent storage)
- Google Cloud project with YouTube Data API v3 enabled
- Google AI Studio API key (Gemini)

Free quotas and plan limits can change. This setup is best-effort and is not guaranteed to stay online or reply instantly.

## 1. Google YouTube OAuth

1. In Google Cloud Console, create/select a project and enable **YouTube Data API v3**.
2. Configure the OAuth consent screen. Add your Google account as a test user if the app is in Testing.
3. Create OAuth Client ID → Web application.
4. Add the redirect URI after Render is deployed: `https://YOUR-RENDER-SERVICE.onrender.com/api/auth/callback`.
5. Put the Client ID and Client Secret in Render only.

For external apps left in Google's Testing status, refresh tokens can expire after seven days. Review Google's current OAuth publishing and verification requirements for continuous use.

## 2. Gemini API key

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey).
2. Create an API key for your Google project.
3. Add it to Render as `GEMINI_API_KEY`. Keep it out of Vercel and source control.
4. Default model is `gemini-2.5-flash`; change `GEMINI_MODEL` in Render if your account has a different available model.

Gemini free-tier quotas are model- and account-dependent. The backend reports an error if the key is missing, the model is unavailable, or the quota is exceeded.

## 3. Neon PostgreSQL

Create a Neon project and copy its connection string. Set `DATABASE_URL` in Render. The backend creates tables automatically. Do not use Render's ephemeral filesystem for token or chat-log storage.

## 4. Deploy backend to Render

Create a Web Service from this repository:
- Root Directory: `backend`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Plan: Free

Set these Render environment variables:

| Variable | Value |
|---|---|
| `DATABASE_URL` | Neon PostgreSQL connection string |
| `ADMIN_PASSWORD` | Strong unique dashboard password |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |
| `GEMINI_API_KEY` | Google AI Studio key |
| `GEMINI_MODEL` | `gemini-2.5-flash` |
| `BACKEND_URL` | Render service URL |
| `FRONTEND_URL` | Vercel URL |
| `CRON_SECRET` | Long random secret |

Check `https://YOUR-RENDER-SERVICE.onrender.com/health`.

## 5. Deploy frontend to Vercel

Import this repo into Vercel:
- Root Directory: `frontend`
- Framework: Vite
- Environment variable: `VITE_API_URL` = Render service URL (no trailing slash)

Deploy, then set the exact Vercel URL in Render's `FRONTEND_URL` and redeploy the backend.

## 6. GitHub Actions polling

In GitHub repository → Settings → Secrets and variables → Actions, add:
- `RENDER_API_URL`: Render service URL
- `CRON_SECRET`: same value as Render

The workflow runs every five minutes and repeatedly polls for about four minutes during each run. GitHub schedule timing is approximate. The free Render service may sleep between runs, so replies can be delayed. For more reliable low-latency chat, an always-on worker is needed (usually paid).

## 7. Connect and use

1. Open the Vercel dashboard and sign in with `ADMIN_PASSWORD`.
2. Connect the Google account whose YouTube channel should send messages.
3. While a stream is live and chat is enabled, paste its URL and add it.
4. Keep dry-run enabled and click **Test / poll now**.
5. Review the log and confirm Gemini is configured.
6. Turn dry-run off, enable scheduled automation, and enable AI auto-reply for each stream.
7. Optional: enable a custom scheduled message. Use a reasonable interval; minimum is one minute.
8. Pause global automation or individual streams whenever needed.

The first poll records existing chat as baseline. Only messages arriving after the first baseline poll are considered new. This avoids replying to the whole chat history.

## Limitations and policy

- Your connected account must be allowed to participate in the stream's chat. Subscriber-only, members-only, slow mode, blocked users, moderators or channel restrictions can prevent posting.
- The bot does not circumvent restrictions, bans, or moderation.
- Live-chat polling through YouTube Data API has quota costs and response polling intervals. Check Google Cloud quota usage.
- Gemini free-tier quota is not unlimited. API availability and rate limits vary.
- The bot attempts to answer every new text message but skips empty messages and obvious spam/abuse; daily limits still apply.
- Keep replies contextual and avoid repetitive or promotional messages. Automated chat spam can violate YouTube policies.
- OAuth tokens are stored in your Neon database. Restrict database access and do not share the connection string.
