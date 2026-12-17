# Subscriber Role

Technical notes for running and changing this project. `README.md` covers what the bot does and what each file is for.

## What you need

- A server with [Docker](https://docs.docker.com/engine/install/) and a domain that serves port `4700` over HTTPS
- A PostgreSQL database. The bot creates its own tables on first start
- A [Discord application](https://discord.com/developers/applications) with a bot token
- A [Google Cloud project](https://console.cloud.google.com/) with the YouTube Data API v3 enabled, an API key, and an OAuth client whose redirect URI is `https://your-domain/callback` with the `youtube.readonly` scope

## Run it

```
git clone https://github.com/iancheung0202/Subscriber-Role.git
cd Subscriber-Role
cp .env.example .env
docker compose up -d --build
```

Fill in `.env` before the last command. The container uses the host network, so `DATABASE_URL` can point at a database on the same machine and the web server is reachable on port `4700`. It restarts on its own after a crash or reboot.

| Task | Command |
|---|---|
| View logs | `docker compose logs -f` |
| Restart | `docker compose restart` |
| Update | `git pull && docker compose up -d --build` |
| Stop | `docker compose down` |

## Configuration

Every setting lives in `.env`.

| Key | Purpose |
|---|---|
| `DISCORD_TOKEN` | Bot token of your Discord application |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google OAuth client used when members link their YouTube account |
| `GOOGLE_API_KEY` | Google API key used to look up YouTube channel names |
| `DATABASE_URL` | PostgreSQL connection string |
| `OAUTH_REDIRECT_URI` | `https://your-domain/callback`, matching the Google OAuth client |
| `ALLOWED_HOST`, `CORS_ORIGIN` | Domain and origin the web server answers to |
| `STATE_SECRET` | Random string that signs verification links |
| `TOKEN_ENCRYPTION_KEY` | Key that encrypts stored tokens. Generate it with `python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `OWNER_IDS` | Comma-separated Discord user IDs treated as bot owners |
| `DISCORD_PREMIUM_SKU_ID` | Discord SKU that unlocks premium. Leave empty to run without premium |
| `GUILD_LOG_CHANNEL_ID`, `ONLINE_LOG_CHANNEL_ID`, `COMMAND_LOG_CHANNEL_ID`, `PREMIUM_LOG_CHANNEL_ID`, `SYNC_LOG_CHANNEL_ID` | Discord channels that receive owner logs. Leave empty to turn a log off |
| `SYNC_INTERVAL_HOURS` | Hours between background syncs |
| `SYNC_RECHECK_HOURS` | Hours before a subscribed member is checked again |
| `SYNC_UNSUBSCRIBED_RECHECK_HOURS` | Hours before a member who is not subscribed is checked again |
| `SYNC_BATCH_SIZE` | Members checked at the same time |
| `YOUTUBE_DAILY_QUOTA` | Daily YouTube Data API quota of the Google Cloud project. `stats.py` and the metrics report usage against it |
| `SYNC_DAILY_LIMIT` | YouTube quota units the sync may use per day. Leave empty for no limit |
| `TOKEN_RETENTION_DAYS` | Days a stored token is kept after its last check |
| `CHANNEL_NAME_REFRESH_HOURS` | Hours a YouTube channel name is cached |
| `BLOCKED_USER_AGENTS`, `ALLOWED_CRAWLERS` | Comma-separated user agents the website blocks or always allows |
| `SITE_NOTICE` | Optional notice shown on the website and in `/verify` |
| `METRICS_PORT` | Port that serves usage numbers to Prometheus at `/metrics`. Leave empty to turn it off |

## Statistics

`python stats.py` prints usage numbers and saves them as a `.txt` and `.csv` in `stats/`, which is mounted from the host. Run it inside the container:

```
docker compose exec -T bot python stats.py
```

## Development

```
pip install -r requirements.txt pytest pre-commit
pytest
pre-commit run --all-files
```

## Deployment

Every push to `main` runs the tests, then the `deploy` job in `.github/workflows/ci.yml` connects to the server over SSH, pulls `main` and runs `scripts/deploy.sh`. The script rebuilds the container, waits for it to report healthy and puts the previous image back if it does not.

The job needs three repository secrets: `VPS_SSH_KEY` (private key that is only allowed to deploy), `VPS_HOST` (`user@host`) and `VPS_KNOWN_HOSTS` (the server's host key line). To deploy by hand, run `scripts/deploy.sh` on the server.
