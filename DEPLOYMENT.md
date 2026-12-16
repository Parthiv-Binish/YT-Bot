# Deployment guide (free tiers)

## What you need

- GitHub account (this repository)
- Render account for the FastAPI service
- Vercel account for the dashboard
- A free PostgreSQL database. **Recommended: Neon Free**, because Render's free Postgres currently expires after 30 days. Do not use SQLite: Render free services have ephemeral filesystems.
- Google Cloud project with YouTube Data API v3 enabled

Free plans and quotas can change. This setup has no paid AI service and no paid hosting requirement, but it is a hobby deployment with cold starts and best-effort scheduling.

## 1. Create Google OAuth credentials

1. Open Google Cloud Console and create/select a project.
2. Enable **YouTube Data API v3**.
3. Configure the OAuth consent screen. Set the app audience to External if this is a personal Google account; while the app is in Testing, add your Google account as a test user.
4. Create an OAuth Client ID of type **Web application**.
5. Add this Authorized redirect URI after you create the Render service:
   `https://YOUR-RENDER-SERVICE.onrender.com/api/auth/callback`
6. Copy the Client ID and Client Secret. Never put the secret in the frontend or GitHub repository.

Google may display an unverified-app warning while the OAuth app is in Testing. For an external app in Testing, refresh tokens can expire after seven days. If you want to use this continuously, review Google's OAuth publishing and verification requirements.

## 2. Create a persistent PostgreSQL database

Create a free Neon project and copy its pooled or direct connection string. It should start with `postgresql://` and include SSL settings. The backend creates its tables automatically on first start.

Render's free Postgres is not suitable for long-term storage because its free database expires after 30 days. Neon is a separate free-tier dependency; check its current limits before relying on it.

## 3. Deploy the backend on Render

1. In Render, choose **New → Web Service**, connect this GitHub repository.
2. Set **Root Directory** to `backend`.
3. Runtime: Python.
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Choose the **Free** instance.
7. Add these environment variables:

| Key | Value |
|---|---|
| `DATABASE_URL` | Your Neon PostgreSQL connection string |
| `ADMIN_PASSWORD` | A unique, long dashboard password |
| `GOOGLE_CLIENT_ID` | Google OAuth Client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth Client Secret |
| `BACKEND_URL` | Your Render service URL, e.g. `https://yt-bot-api.onrender.com` |
| `FRONTEND_URL` | Your Vercel deployment URL |
| `CRON_SECRET` | A separate long random secret |

Generate random secrets locally with `python -c "import secrets; print(secrets.token_urlsafe(40))"`. Do not reuse your Google secret or dashboard password.

After deployment, open `https://YOUR-RENDER-SERVICE.onrender.com/health`. It should return JSON with `"ok": true`.

## 4. Deploy the dashboard on Vercel

1. Import this GitHub repository into Vercel.
2. Set **Root Directory** to `frontend`.
3. Framework preset: Vite.
4. Add environment variable `VITE_API_URL` = your Render service URL (no trailing slash).
5. Deploy.
6. Update Render's `FRONTEND_URL` with the final Vercel URL and redeploy the backend.

## 5. Enable scheduled checks with GitHub Actions

GitHub → repository → **Settings → Secrets and variables → Actions → New repository secret**:

- `RENDER_API_URL` = your Render service URL
- `CRON_SECRET` = exactly the same value configured in Render

The workflow `.github/workflows/scheduled-run.yml` runs every 10 minutes (GitHub schedule is best-effort) and can also be started manually from the Actions tab. On a sleeping Render free service, the first request may take about a minute to wake it.

## 6. Connect and test your channel

1. Open the Vercel dashboard and sign in using `ADMIN_PASSWORD`.
2. Click **Connect channel** and authorize the Google account that owns your channel.
3. Confirm the channel name appears.
4. Keep **Dry-run mode ON** and click **Run now**. Check the activity log and rules.
5. Add/edit keyword rules to make replies relevant and distinct.
6. Only after reviewing dry-run behavior, turn dry-run OFF. Then enable automation.
7. Pause automation any time using the dashboard toggle.

The bot processes a limited set of your channel's recent uploads and top-level comments. It ignores comments already having replies, comments from your own channel, unmatched comments, and previously processed comment IDs. Limits are intentionally conservative.

## Security and policy notes

- This is designed for one owner-controlled channel, not for commenting on other channels.
- The dashboard password is an admin credential. Keep it private and use HTTPS only.
- OAuth tokens are stored in your PostgreSQL database. Restrict database access and do not share its connection string.
- This is a personal tool, not a public multi-user service. Do not expose it to other users.
- Replies must be relevant, non-repetitive, and non-spammy. YouTube policies prohibit spam, deceptive behavior, and actions without prior specific and express consent. The owner must explicitly authorize the bot and remain in control.
- Add a privacy policy and comply with Google OAuth / YouTube API requirements before distributing the app to other people.
- Review YouTube API quota: comment reads cost 1 unit and comment inserts cost 50 units. The default project quota is typically 10,000 units/day for most endpoints; check your Google Cloud quota page.
