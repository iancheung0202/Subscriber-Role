"""The owner's logs of commands used, the bot coming online and servers joined or left."""

import datetime
import logging
import os
import time

import discord
from discord import app_commands

LINK = "https://fischl.app"
YES = "<:yes:1036811164891480194> Success"
NO = "<:no:1036810470860013639> Failed"
ONLINE = "<a:online:1417419326582947860> Bot Online"
GREEN = 0x7BE81B
LOGGED_LENGTH = 1000
# How an option of each Discord type is written: user, channel, role, mentionable.
MENTIONS = {6: "<@{}>", 7: "<#{}>", 8: "<@&{}>", 9: "<@{}>"}


def now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def extract_params(options) -> list:
    """Gives every option of a used command as name:value, reaching into subcommands."""
    params = []
    for opt in options:
        if "options" in opt:
            params.extend(extract_params(opt["options"]))
        elif "value" in opt:
            value = MENTIONS.get(opt.get("type", 3), "{}").format(opt["value"])
            params.append(f"{opt['name']}:{value}")
    return params


def command_text(interaction, command) -> str:
    """Gives a used command as one line, the way it was typed or picked from a menu."""
    if isinstance(command, app_commands.Command):
        params = extract_params(interaction.data.get("options", []))
        text = " ".join([f"/{command.qualified_name}", *params])
    else:
        target_id = interaction.data.get("target_id", "")
        user = command.type == discord.AppCommandType.user
        kind = "User: <@{}>" if user else "Message ID: {}"
        text = f"{command.qualified_name} ({kind.format(target_id)})"
    text = text.replace("\n", " ").replace("`", "'")
    return text[:LOGGED_LENGTH] + "..." if len(text) > LOGGED_LENGTH else text


def where_text(interaction) -> str:
    """Gives the server and channel lines of a used command; a command used in DMs has neither."""
    guild, channel = interaction.guild, interaction.channel
    if guild is None:
        return f"**Guild Name:** Direct Message\n**Channel ID:** `{interaction.channel_id}`"
    return (
        f"**Guild Name:** [{guild.name}]({LINK})\n"
        f"**Guild ID:** `{guild.id}`\n"
        f"**Guild Member Count:** {guild.member_count}\n"
        f"**Guild Created:** <t:{int(guild.created_at.timestamp())}:R>\n\n"
        f"**Channel Name:** [#{channel.name}]({LINK})\n"
        f"**Channel ID:** `{channel.id}`\n"
        f"**Channel Mention:** {channel.mention}"
    )


def command_embed(interaction, command) -> discord.Embed:
    """Gives the log entry for a used command."""
    user = interaction.user
    return discord.Embed(
        description=(
            f"**Command:** `{command_text(interaction, command)}`\n"
            f"**Used at:** <t:{int(interaction.created_at.timestamp())}:R>\n"
            f"**Status:** {NO if interaction.command_failed else YES}\n\n"
            f"**User Name:** {user.name}\n"
            f"**User ID:** `{user.id}`\n"
            f"**User Created:** <t:{int(user.created_at.timestamp())}:R>\n\n"
            f"{where_text(interaction)}"
        ),
        colour=discord.Color.blurple(),
        timestamp=now(),
    )


def online_embed(servers: int) -> discord.Embed:
    """Gives the log entry for the bot coming online."""
    stamp = int(time.time())
    return discord.Embed(
        title=ONLINE,
        description=f"**Date:** <t:{stamp}:D>\n**Time:** <t:{stamp}:t>\n\n**Servers in:** {servers}\n**Discord Version:** {discord.__version__}",
        colour=GREEN,
        timestamp=now(),
    )


def guild_embed(guild, title: str, color: discord.Color, total: int) -> discord.Embed:
    """Gives the log entry for a server the bot joined or left."""
    embed = discord.Embed(
        title=title,
        description=f"{guild.name} ({guild.id})",
        color=color,
        timestamp=now(),
    )
    if guild.member_count:
        embed.add_field(name="Member Count", value=str(guild.member_count), inline=True)
    if guild.owner:
        embed.add_field(
            name="Owner", value=f"{guild.owner.mention} ({guild.owner_id})", inline=True
        )
    embed.add_field(name="Total Bot Guilds", value=str(total), inline=True)
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    return embed


async def post(client, env_var: str, embed: discord.Embed) -> None:
    """Posts a log entry in the channel named by an environment variable, if the bot can see it."""
    channel = client.get_channel(int(os.environ.get(env_var) or 0))
    if not channel:
        return
    try:
        await channel.send(embed=embed)
    except discord.HTTPException as e:
        logging.error(f"Error sending owner log to {env_var}: {e}")


async def command_used(client, interaction, command) -> None:
    await post(client, "COMMAND_LOG_CHANNEL_ID", command_embed(interaction, command))


async def command_failed(client, interaction) -> None:
    """Logs a command that ended in an error; the completion event never fires for those."""
    if interaction.command:
        await command_used(client, interaction, interaction.command)


async def came_online(client) -> None:
    await post(client, "ONLINE_LOG_CHANNEL_ID", online_embed(len(client.guilds)))


async def guild_joined(client, guild) -> None:
    embed = guild_embed(
        guild, "Guild Joined", discord.Color.green(), len(client.guilds)
    )
    await post(client, "GUILD_LOG_CHANNEL_ID", embed)


async def guild_left(client, guild) -> None:
    embed = guild_embed(guild, "Guild Left", discord.Color.red(), len(client.guilds))
    await post(client, "GUILD_LOG_CHANNEL_ID", embed)
