import collections
import logging
import os

import discord
from discord.ext import tasks
from prometheus_client import Counter, Gauge, Histogram, start_http_server

from database import get_pool, get_quota_usage

PORT = int(os.environ.get("METRICS_PORT") or 0)
REFRESH_MINUTES = 5
TOP_SERVERS = 15
SITE_LABELS = 300
NAME_LENGTH = 40
MENUS = {
    discord.ComponentType.string_select.value,
    discord.ComponentType.user_select.value,
    discord.ComponentType.role_select.value,
    discord.ComponentType.mentionable_select.value,
    discord.ComponentType.channel_select.value,
}
KINDS = {
    discord.InteractionType.application_command: "command",
    discord.InteractionType.modal_submit: "form",
    discord.InteractionType.autocomplete: "autocomplete",
}

COMMANDS = Counter(
    "subscriber_commands", "Commands used, by name and outcome.", ["command", "status"]
)
COMMAND_SECONDS = Histogram(
    "subscriber_command_seconds",
    "Seconds from a command being used to it finishing.",
    ["command"],
    buckets=(0.5, 1.0, 3.0, 10.0),
)
INTERACTIONS = Counter(
    "subscriber_interactions", "Commands, buttons, menus and forms used.", ["kind"]
)
GUILD_INTERACTIONS = Counter(
    "subscriber_guild_interactions",
    "Commands, buttons, menus and forms used in each server.",
    ["guild_id", "guild"],
)
LINKS = Counter("subscriber_verify_links", "Verification links given to members.")
PAGES = Counter(
    "subscriber_pages", "Result pages shown after the Google sign-in.", ["title"]
)
VIEWS = Counter(
    "subscriber_site_views", "Website pages viewed, by referrer.", ["page", "referrer"]
)
CLICKS = Counter(
    "subscriber_site_clicks", "Website links clicked.", ["page", "place", "link"]
)
STEPS = Counter("subscriber_site_steps", "Invite and verify links opened.", ["step"])
SYNC_RUNS = Counter(
    "subscriber_sync_runs", "Background syncs, by how they ended.", ["result"]
)
SYNC_MEMBERS = Counter(
    "subscriber_sync_members", "Members handled by the background sync.", ["result"]
)
SYNC_REMAINING = Gauge(
    "subscriber_sync_remaining", "Members the last sync left for the next run."
)
GUILD_CHANGES = Counter(
    "subscriber_guild_changes", "Servers that added or removed the bot.", ["change"]
)

SERVERS = Gauge("subscriber_servers", "Servers, by how far they got.", ["state"])
MEMBERS = Gauge("subscriber_members", "Members across all servers the bot is in.")
ACCOUNTS = Gauge("subscriber_accounts", "Linked YouTube accounts, by state.", ["state"])
QUOTA = Gauge("subscriber_quota_units", "YouTube quota units used today.")
LIMITS = Gauge(
    "subscriber_quota_limit", "YouTube quota units allowed per day.", ["limit"]
)
PREMIUM = Gauge("subscriber_premium", "Premium entitlements, by buyer.", ["buyer"])
JOINED = Gauge(
    "subscriber_joined_servers",
    "Servers the bot is still in, by the month it joined.",
    ["month"],
)
TOP = Gauge(
    "subscriber_top_server",
    "Numbers of the largest and most-used servers.",
    ["guild_id", "guild", "joined", "field"],
)

LIMITS.labels("youtube").set(int(os.environ.get("YOUTUBE_DAILY_QUOTA") or 0))
LIMITS.labels("sync").set(int(os.environ.get("SYNC_DAILY_LIMIT") or 0))

CONFIGS_QUERY = "SELECT guild_id, COUNT(*) AS n FROM servers GROUP BY guild_id"
USERS_QUERY = "SELECT guild_id, COUNT(*) AS linked, COUNT(refresh_token) AS with_token FROM users GROUP BY guild_id"
SUBSCRIBED_QUERY = "SELECT s.guild_id, COUNT(*) FILTER (WHERE sub.is_subscribed) AS subscribed FROM subscriptions sub JOIN servers s ON s.id = sub.server_id GROUP BY s.guild_id"


def kind_of(interaction: discord.Interaction) -> str:
    if interaction.type == discord.InteractionType.component:
        menu = (interaction.data or {}).get("component_type") in MENUS
        return "menu" if menu else "button"
    return KINDS.get(interaction.type, "other")


def count_interaction(interaction: discord.Interaction):
    kind = kind_of(interaction)
    INTERACTIONS.labels(kind).inc()
    guild = interaction.guild
    if guild and kind != "autocomplete":
        GUILD_INTERACTIONS.labels(str(guild.id), guild.name[:NAME_LENGTH]).inc()


def count_command(interaction: discord.Interaction, status: str):
    command = interaction.command
    name = command.qualified_name if command else "unknown"
    COMMANDS.labels(name, status).inc()
    took = discord.utils.utcnow() - interaction.created_at
    COMMAND_SECONDS.labels(name).observe(max(took.total_seconds(), 0))


def count_site(page: str, referrer: str, place: str, link: str):
    """Counts a view, or a click when a link is given. Past SITE_LABELS different referrers or links, new ones count as other."""
    counter, labels = (
        (CLICKS, (page, place, link)) if link else (VIEWS, (page, referrer))
    )
    if labels not in counter._metrics and len(counter._metrics) >= SITE_LABELS:
        labels = (page, "other", "other") if link else (page, "other")
    counter.labels(*labels).inc()


def count_sync(stats: dict = None):
    if stats is None:
        SYNC_RUNS.labels("error").inc()
        return
    result = (
        "limit"
        if stats["limit_hit"]
        else "quota" if stats["quota_hit"] else "completed"
    )
    SYNC_RUNS.labels(result).inc()
    for key in ("checked", "added", "removed", "failed"):
        SYNC_MEMBERS.labels(key).inc(stats[key])
    SYNC_REMAINING.set(stats["remaining"])


def set_servers(guilds: list, configs: dict, users: dict, subscribed: dict):
    """Sets the numbers stats.py prints, from the bot's servers and three database counts by server."""
    rows = [
        {
            "guild_id": guild.id,
            "guild": guild.name[:NAME_LENGTH],
            "joined": (
                guild.me.joined_at.date().isoformat()
                if guild.me and guild.me.joined_at
                else ""
            ),
            "members": guild.member_count or 0,
            "linked": users.get(guild.id, (0, 0))[0],
            "with_token": users.get(guild.id, (0, 0))[1],
            "subscribed": subscribed.get(guild.id, 0),
            "configs": configs.get(guild.id, 0),
        }
        for guild in guilds
    ]
    joined_ids = {row["guild_id"] for row in rows}
    SERVERS.labels("joined").set(len(rows))
    SERVERS.labels("set_up").set(sum(1 for row in rows if row["configs"]))
    SERVERS.labels("verified").set(sum(1 for row in rows if row["linked"]))
    SERVERS.labels("removed").set(sum(1 for g in configs if g not in joined_ids))
    MEMBERS.set(sum(row["members"] for row in rows))
    ACCOUNTS.labels("linked").set(sum(row["linked"] for row in rows))
    ACCOUNTS.labels("subscribed").set(sum(row["subscribed"] for row in rows))
    ACCOUNTS.labels("synced_daily").set(sum(row["with_token"] for row in rows))
    ACCOUNTS.labels("top_server").set(max((row["linked"] for row in rows), default=0))
    JOINED.clear()
    months = collections.Counter(row["joined"][:7] for row in rows if row["joined"])
    for month, count in months.items():
        JOINED.labels(month).set(count)
    TOP.clear()
    top = {}
    for key in ("members", "linked"):
        for row in sorted(rows, key=lambda row: row[key], reverse=True)[:TOP_SERVERS]:
            top[row["guild_id"]] = row
    for row in top.values():
        for field in ("members", "linked", "subscribed", "configs"):
            TOP.labels(str(row["guild_id"]), row["guild"], row["joined"], field).set(
                row[field]
            )


def set_premium(entitlements: list):
    owners = {o.strip() for o in os.environ.get("OWNER_IDS", "").split(",")}
    sku_id = int(os.environ.get("DISCORD_PREMIUM_SKU_ID") or 0)
    counted = [e for e in entitlements if not sku_id or e.sku_id == sku_id]
    owned = sum(1 for e in counted if str(e.user_id) in owners)
    PREMIUM.labels("owner").set(owned)
    PREMIUM.labels("paid").set(len(counted) - owned)


async def refresh(bot):
    pool = await get_pool()
    async with pool.acquire() as connection:
        configs = await connection.fetch(CONFIGS_QUERY)
        users = await connection.fetch(USERS_QUERY)
        subscribed = await connection.fetch(SUBSCRIBED_QUERY)
    set_servers(
        bot.guilds,
        {row["guild_id"]: row["n"] for row in configs},
        {row["guild_id"]: (row["linked"], row["with_token"]) for row in users},
        {row["guild_id"]: row["subscribed"] for row in subscribed},
    )
    QUOTA.set(await get_quota_usage())
    set_premium([e async for e in bot.entitlements(limit=None, exclude_ended=False)])


def watch(bot):
    """Counts what happens in the bot and serves the numbers to Prometheus on METRICS_PORT."""
    if not PORT:
        return

    @tasks.loop(minutes=REFRESH_MINUTES)
    async def refresh_loop():
        try:
            await refresh(bot)
        except Exception as e:
            logging.error(f"Error refreshing metrics: {e}")

    @bot.listen()
    async def on_ready():
        if not refresh_loop.is_running():
            start_http_server(PORT)
            refresh_loop.start()

    @bot.listen()
    async def on_interaction(interaction):
        count_interaction(interaction)

    @bot.listen()
    async def on_app_command_completion(interaction, command):
        count_command(interaction, "ok")

    @bot.listen()
    async def on_app_command_failure(interaction):
        count_command(interaction, "failed")

    @bot.listen()
    async def on_guild_join(guild):
        GUILD_CHANGES.labels("joined").inc()

    @bot.listen()
    async def on_guild_remove(guild):
        GUILD_CHANGES.labels("removed").inc()
