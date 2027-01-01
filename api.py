import asyncio
import hashlib
import hmac
import html
import logging
import os
import time
import urllib.parse

import aiohttp
import discord
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

import metrics
import website
from bot import bot, log_action
from database import (
    add_quota_usage,
    clear_user_refresh_token,
    count_accounts,
    get_account_holder,
    get_server_config_by_id,
    get_tiers,
    get_user_id,
    get_user_refresh_token,
    hash_account,
    set_account_hash,
    update_subscription_status,
    update_user_refresh_token,
)
from sync import get_premium_guild_ids, sync_tier_roles
from utils import CHECK, CROSS, NEUTRAL, get_youtube_channel_name

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def client_address(request: Request) -> str:
    return request.headers.get("x-real-ip") or get_remote_address(request)


limiter = Limiter(key_func=client_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.exception_handler(404)
async def not_found(request: Request, error: HTTPException):
    return HTMLResponse(
        render_response("Page Not Found", "This page does not exist."), status_code=404
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.environ["CORS_ORIGIN"]],
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["Content-Type"],
    max_age=600,
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[os.environ["ALLOWED_HOST"]],
)

app.mount("/static", StaticFiles(directory=website.ROOT / "static"))

RUN_VERIFY = "Please run the <b>/verify</b> command again in Discord."
LINK_LIFETIME_SECONDS = 3600
LABEL_LENGTH = 100
PLACES = ("header", "footer")
INVALID_LINK = f"This verification link is invalid or has expired. {RUN_VERIFY}"
COUNT_SECONDS = 30
counted = 0


async def count() -> dict:
    global counted
    if time.time() - counted > COUNT_SECONDS:
        counted = time.time()
        try:
            guild_ids = [guild.id for guild in bot.guilds]
            website.counts.update(
                servers=len(guild_ids), accounts=await count_accounts(guild_ids)
            )
        except Exception as e:
            logging.error(f"Error counting servers and accounts: {e}")
    return website.counts


def listed(name: str, user_agent: str) -> bool:
    return any(
        entry and entry in user_agent for entry in os.getenv(name, "").split(",")
    )


@app.middleware("http")
async def validate_request_size_and_user_agent(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > 1000000:
        return HTMLResponse(
            render_response("Request Too Large", "This request is too large."),
            status_code=413,
        )
    user_agent = request.headers.get("user-agent", "").lower()
    if not listed("ALLOWED_CRAWLERS", user_agent) and listed(
        "BLOCKED_USER_AGENTS", user_agent
    ):
        return HTMLResponse(
            render_response(
                "Access Denied", "Your browser is not allowed to open this page."
            ),
            status_code=403,
        )
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = (
        "max-age=31536000; includeSubDomains"
    )
    return response


@app.get("/", response_class=HTMLResponse)
@limiter.limit("30/minute")
async def home_page(request: Request):
    await count()
    return website.page("home")


@app.get("/counts.json")
@limiter.limit("30/minute")
async def counts(request: Request):
    return await count()


@app.get("/privacy", response_class=HTMLResponse)
@limiter.limit("30/minute")
async def privacy_policy(request: Request):
    return website.page("privacy")


@app.get("/terms", response_class=HTMLResponse)
@limiter.limit("30/minute")
async def terms_of_service(request: Request):
    return website.page("terms")


@app.get("/invite")
@limiter.limit("30/minute")
async def invite(request: Request):
    metrics.STEPS.labels("invite").inc()
    return RedirectResponse(website.INVITE)


@app.post("/event")
@limiter.limit("60/minute")
async def event(request: Request):
    sent = await request.json()
    page, link = str(sent.get("page")), str(sent.get("link") or "")[:LABEL_LENGTH]
    if page in website.addresses():
        referrer = urllib.parse.urlparse(str(sent.get("referrer"))).hostname or "direct"
        place = sent.get("place") if sent.get("place") in PLACES else "page"
        metrics.count_site(page, referrer[:LABEL_LENGTH], place, link)
    return Response(status_code=204)


@app.get("/docs/search.json")
@limiter.limit("30/minute")
async def docs_search(request: Request):
    return website.search()


@app.get("/docs", response_class=HTMLResponse)
@app.get("/docs/{name}", response_class=HTMLResponse)
@limiter.limit("60/minute")
async def docs(request: Request, name: str = "index"):
    added = "guild_id" in request.query_params
    page = website.doc(name, added)
    if not page:
        raise HTTPException(404)
    if added:
        metrics.STEPS.labels("added").inc()
    return page


@app.get("/sitemap.xml")
@limiter.limit("30/minute")
async def sitemap(request: Request):
    return Response(website.sitemap(), media_type="application/xml")


@app.get("/llms.txt", response_class=PlainTextResponse)
@limiter.limit("30/minute")
async def llms(request: Request):
    return website.llms()


@app.get("/robots.txt", response_class=PlainTextResponse)
@limiter.limit("30/minute")
async def robots(request: Request):
    return f"User-agent: *\nAllow: /\nSitemap: {website.URL}/sitemap.xml\n"


@app.get("/favicon.ico")
@limiter.limit("60/minute")
async def favicon(request: Request):
    return FileResponse(website.ROOT / "static/avatar.png")


def check_subscriptions(credentials, channel_id: str):
    try:
        youtube = build("youtube", "v3", credentials=credentials)
        request = youtube.subscriptions().list(
            part="snippet", mine=True, forChannelId=channel_id
        )
        response = request.execute()
        items = response.get("items", [])
        return items[0]["snippet"] if items else False
    except Exception as e:
        logging.error(f"Error checking sub status: {e}")
        return None


async def get_tokens(code: str, redirect_uri: str):
    async with aiohttp.ClientSession() as session:
        data = {
            "client_id": os.environ["GOOGLE_CLIENT_ID"],
            "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        }
        async with session.post(
            "https://oauth2.googleapis.com/token", data=data
        ) as response:
            return await response.json()


def verify_signature(state: str, state_secret: str) -> tuple:
    try:
        if "." not in state:
            return None
        state_data, signature = state.rsplit(".", 1)
        expected_signature = hmac.new(
            state_secret.encode(), state_data.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_signature):
            return None
        parts = state_data.split("_")
        if len(parts) != 4:
            return None
        guild_id, discord_id, server_id, created = [int(part) for part in parts]
        if time.time() - created > LINK_LIFETIME_SECONDS:
            return None
        return (guild_id, discord_id, server_id)
    except (ValueError, IndexError, AttributeError):
        return None


def render_response(title: str, content: str, state: str = None) -> str:
    metrics.PAGES.labels(title).inc()
    return website.result(title, content, state)


@app.get("/verify")
@limiter.limit("10/minute")
async def verify(request: Request):
    state = request.query_params.get("state", "")
    if not verify_signature(state, os.environ.get("STATE_SECRET", "")):
        return HTMLResponse(render_response("Invalid Link", INVALID_LINK))
    metrics.STEPS.labels("verify").inc()
    params = {
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "redirect_uri": os.environ["OAUTH_REDIRECT_URI"],
        "response_type": "code",
        "scope": "https://www.googleapis.com/auth/youtube.readonly",
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
    )


@app.get("/callback")
@limiter.limit("10/minute")
async def callback(request: Request):
    code = request.query_params.get("code")
    state = request.query_params.get("state")
    if request.query_params.get("error"):
        return HTMLResponse(
            render_response(
                "Sign-In Cancelled", "You cancelled the Google sign-in.", state
            )
        )
    if not code or not state:
        return HTMLResponse(render_response("Invalid Link", INVALID_LINK))
    state_secret = os.environ.get("STATE_SECRET")
    if not state_secret:
        return HTMLResponse(
            render_response(
                "Internal Server Error",
                "The bot is not configured correctly. Please try again later.",
            )
        )
    parsed_state = verify_signature(state, state_secret)
    if not parsed_state:
        return HTMLResponse(render_response("Invalid Link", INVALID_LINK))
    guild_id, discord_id, server_id = parsed_state
    server_config = await get_server_config_by_id(server_id)
    if not server_config:
        return HTMLResponse(
            render_response(
                "Server Not Set Up",
                "This server has not been set up yet. Ask a server admin to run the <b>/setup</b> command.",
            )
        )
    yt_channel_id = server_config["yt_channel_id"]
    channel_name = await get_youtube_channel_name(yt_channel_id)
    role_id = server_config["role_id"]
    redirect_uri = os.environ["OAUTH_REDIRECT_URI"]
    token_response = await get_tokens(code, redirect_uri)
    if "error" in token_response:
        logging.error(f"Error exchanging the Google code: {token_response}")
        return HTMLResponse(
            render_response(
                "Sign-In Failed",
                f"The bot could not sign you in with Google. {RUN_VERIFY}",
            )
        )
    access_token = token_response.get("access_token")
    user_id = await get_user_id(guild_id, discord_id)
    previous_token = await get_user_refresh_token(user_id)
    refresh_token = token_response.get("refresh_token") or previous_token
    if not refresh_token:
        return HTMLResponse(
            render_response(
                "Sign-In Failed",
                f"Google did not give the bot access to your YouTube account. {RUN_VERIFY}",
            )
        )
    await update_user_refresh_token(user_id, refresh_token)
    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
    )
    await add_quota_usage()
    snippet = await asyncio.to_thread(check_subscriptions, creds, yt_channel_id)
    if snippet is None:
        return HTMLResponse(
            render_response(
                "Try Again Later",
                "The bot could not check your subscription right now. Please try again later.",
            )
        )
    is_subscribed = bool(snippet)
    guild = bot.get_guild(guild_id)
    if not guild:
        return HTMLResponse(
            render_response(
                "Internal Server Error",
                "The bot cannot find the Discord server. Ask a server admin to make sure the bot is in the server.",
            )
        )
    if is_subscribed and snippet.get("channelId"):
        account_hash = hash_account(snippet["channelId"])
        holder = await get_account_holder(guild_id, account_hash, user_id)
        if holder:
            try:
                await guild.fetch_member(holder["discord_id"])
                if previous_token:
                    await update_user_refresh_token(user_id, previous_token)
                else:
                    await clear_user_refresh_token(user_id)
                try:
                    await log_action(
                        guild_id,
                        f"{NEUTRAL} <@{discord_id}> attempted to verify for [{channel_name}](https://www.youtube.com/channel/{yt_channel_id}), but their YouTube account is already linked to <@{holder['discord_id']}>.",
                        discord.Color.red(),
                        server_id=server_id,
                    )
                except Exception:
                    pass
                return HTMLResponse(
                    render_response(
                        "Account Already Linked",
                        "This YouTube account is already linked to another member of this server. Please use a different YouTube account to verify.",
                    )
                )
            except discord.errors.NotFound:
                await set_account_hash(holder["id"])
        await set_account_hash(user_id, account_hash)
    await update_subscription_status(user_id, server_id, yt_channel_id, is_subscribed)
    try:
        member = await guild.fetch_member(discord_id)
    except discord.errors.NotFound:
        return HTMLResponse(
            render_response(
                "Member Not Found",
                f"The bot cannot find you in the Discord server. Please join the server first. {RUN_VERIFY}",
            )
        )
    except discord.errors.Forbidden:
        return HTMLResponse(
            render_response(
                "Permission Error",
                "The bot lacks permission to find you in the Discord server. Ask a server admin to make sure the bot is in the server.",
            )
        )
    except Exception as e:
        logging.error(f"Error fetching the Discord profile: {e}")
        return HTMLResponse(
            render_response(
                "Try Again Later",
                "The bot could not load your Discord profile. Please try again later.",
            )
        )
    role = guild.get_role(role_id)
    if not role:
        return HTMLResponse(
            render_response(
                "Role Not Found",
                "The bot cannot find the subscriber role. Ask a server admin to check the role with the <b>/setup</b> command.",
            )
        )
    yt_channel_url = f"https://www.youtube.com/channel/{yt_channel_id}"
    if is_subscribed:
        try:
            await member.add_roles(role)
        except discord.errors.Forbidden:
            try:
                await log_action(
                    guild_id,
                    f"{CROSS} Verification succeeded for <@{discord_id}> for {role.mention} on [{channel_name}]({yt_channel_url}), but bot lacks permission to assign role.",
                    discord.Color.orange(),
                    server_id=server_id,
                )
            except:
                pass
            return HTMLResponse(
                render_response(
                    "Permission Error",
                    "The bot lacks permission to give you the role. Ask a server admin to move the bot's role above the subscriber role.",
                )
            )
        except Exception as e:
            logging.error(f"Error assigning the role: {e}")
            return HTMLResponse(
                render_response(
                    "Try Again Later",
                    "The bot could not give you the role. Please try again later.",
                )
            )
        tiers = await get_tiers(server_id)
        message = server_config.get("verification_dm_content")
        premium = (tiers or message) and guild_id in await get_premium_guild_ids()
        if tiers and premium:
            await sync_tier_roles(
                member, guild, server_config, tiers, channel_name, snippet
            )
        if message and premium:
            try:
                dm_embed = discord.Embed(description=message, color=0xAF4875)
                dm_embed.set_footer(text=f"Sent from {guild.name}")
                await member.send(embed=dm_embed)
            except Exception as e:
                logging.error(f"Error sending verification DM to {discord_id}: {e}")
        try:
            await log_action(
                guild_id,
                f"{CHECK} Verified <@{discord_id}> and added {role.mention} for [{channel_name}]({yt_channel_url}).",
                discord.Color.green(),
                server_id=server_id,
            )
        except Exception as e:
            logging.error(f"Error sending verification log: {e}")
            return HTMLResponse(
                render_response(
                    "Verification Successful",
                    "Your subscription has been verified and you have been given the role on Discord. However, the bot could not post to the log channel. If you are a server admin, please check the log channel permissions.",
                )
            )
        return HTMLResponse(
            render_response(
                "Verification Successful",
                "Your subscription has been verified and you have been given the role on Discord. You may now close this window.",
            )
        )
    else:
        try:
            await log_action(
                guild_id,
                f"{NEUTRAL} <@{discord_id}> attempted to verify for {role.mention} on [{channel_name}]({yt_channel_url}), but is not subscribed.",
                discord.Color.red(),
                server_id=server_id,
            )
        except Exception as e:
            pass
        return HTMLResponse(
            render_response(
                "Not Subscribed",
                f'You are not subscribed to the required channel. Please subscribe to <a href="{yt_channel_url}" target="_blank">{html.escape(channel_name)}</a> and try again.',
                state,
            )
        )
