# YT-Bot — YouTube Live Chat

A dashboard for sending messages to YouTube livestream chats from your own authorized channel, with Gemini-powered automatic replies.

## What it does

- Connects your YouTube account through Google OAuth.
- Accepts a YouTube livestream URL and resolves its active live chat.
- Sends a custom chat message manually or at a configured interval.
- Uses Gemini to generate a short reply to **every new incoming chat message** (empty, abusive, and spam-like messages are skipped).
- Ignores messages authored by your connected channel and prevents duplicate processing.
- Includes dry-run mode, daily message limits, per-stream controls and a recent activity log.

The stream owner does not need to authorize this bot. Your own connected account must be allowed to participate in that stream's live chat.

## Architecture

- Vercel: React dashboard.
- Render: FastAPI backend and YouTube/Gemini API calls.
- Neon: persistent PostgreSQL.
- GitHub Actions: scheduled polling trigger, approximately every five minutes, with repeated polls during each run.

## Free-tier reality

This is a free-tier-oriented setup, not guaranteed real-time infrastructure. GitHub Actions schedules are best-effort, Render free services can cold-start, Google API quotas apply, and Gemini free-tier limits vary by model/region/account. Expect gaps or delays; it is not a guaranteed 24/7 chat listener.

## Setup

Follow [DEPLOYMENT.md](DEPLOYMENT.md). Keep all secrets in Render environment variables / GitHub Actions secrets. Never commit OAuth tokens or API keys.

## Safety

Automated chat must remain relevant, transparent, non-repetitive and within YouTube's policies. Use the daily cap and dry-run first. The tool does not bypass chat restrictions or moderation.
