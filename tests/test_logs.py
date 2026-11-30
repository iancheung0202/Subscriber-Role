import asyncio
import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from discord import app_commands

import logs

WHEN = datetime.datetime(2024, 1, 2, tzinfo=datetime.timezone.utc)
STAMP = int(WHEN.timestamp())
CHANNELS = {
    "COMMAND_LOG_CHANNEL_ID": "11",
    "ONLINE_LOG_CHANNEL_ID": "12",
    "GUILD_LOG_CHANNEL_ID": "13",
}


@pytest.fixture
def client(monkeypatch):
    """A bot in three servers whose log channels record what is sent."""
    for name, value in CHANNELS.items():
        monkeypatch.setenv(name, value)
    made = MagicMock(guilds=[None] * 3)
    made.room = SimpleNamespace(send=AsyncMock())
    made.get_channel = MagicMock(return_value=made.room)
    return made


def guild(**changes):
    made = SimpleNamespace(
        id=5,
        name="Tavern",
        member_count=12,
        owner=SimpleNamespace(mention="<@9>"),
        owner_id=9,
        icon=SimpleNamespace(url="icon.png"),
        created_at=WHEN,
    )
    made.__dict__.update(changes)
    return made


def used(**changes):
    made = SimpleNamespace(
        guild=guild(),
        channel=SimpleNamespace(id=30, name="general", mention="<#30>"),
        channel_id=30,
        user=SimpleNamespace(id=7, name="amy", created_at=WHEN),
        created_at=WHEN,
        command_failed=False,
        data={"options": [{"name": "channel", "type": 7, "value": 30}]},
    )
    made.__dict__.update(changes)
    return made


def slash(name="verify"):
    return MagicMock(spec=app_commands.Command, qualified_name=name)


def sent(client) -> discord.Embed:
    return client.room.send.await_args.kwargs["embed"]


def fields(embed):
    return [(f.name, f.value, f.inline) for f in embed.fields]


def test_used_command_is_logged(client):
    asyncio.run(logs.command_used(client, used(), slash()))
    client.get_channel.assert_called_once_with(11)
    assert sent(client).colour == discord.Color.blurple()
    assert sent(client).description == (
        "**Command:** `/verify channel:<#30>`\n"
        f"**Used at:** <t:{STAMP}:R>\n"
        "**Status:** <:yes:1036811164891480194> Success\n\n"
        "**User Name:** amy\n"
        "**User ID:** `7`\n"
        f"**User Created:** <t:{STAMP}:R>\n\n"
        "**Guild Name:** [Tavern](https://fischl.app)\n"
        "**Guild ID:** `5`\n"
        "**Guild Member Count:** 12\n"
        f"**Guild Created:** <t:{STAMP}:R>\n\n"
        "**Channel Name:** [#general](https://fischl.app)\n"
        "**Channel ID:** `30`\n"
        "**Channel Mention:** <#30>"
    )


def test_command_in_dms_or_failed_is_logged_as_such(client):
    asyncio.run(
        logs.command_used(client, used(guild=None, command_failed=True), slash())
    )
    text = sent(client).description
    assert "**Status:** <:no:1036810470860013639> Failed" in text
    assert text.endswith("**Guild Name:** Direct Message\n**Channel ID:** `30`")


def test_command_text_reaches_into_subcommands_and_menus():
    options = [{"name": "set", "options": [{"name": "who", "type": 6, "value": 7}]}]
    text = logs.command_text(used(data={"options": options}), slash("role set"))
    assert text == "/role set who:<@7>"
    menu = SimpleNamespace(qualified_name="Report", type=discord.AppCommandType.user)
    assert logs.command_text(used(data={"target_id": 8}), menu) == "Report (User: <@8>)"
    long = [{"name": "text", "value": "a`\n" * 500}]
    text = logs.command_text(used(data={"options": long}), slash())
    assert len(text) == 1003 and text.endswith("...") and "`" not in text


def test_coming_online_is_logged(client, monkeypatch):
    monkeypatch.setattr(logs.time, "time", lambda: STAMP + 0.5)
    asyncio.run(logs.came_online(client))
    client.get_channel.assert_called_once_with(12)
    embed = sent(client)
    assert embed.title == "<a:online:1417419326582947860> Bot Online"
    assert embed.description == (
        f"**Date:** <t:{STAMP}:D>\n**Time:** <t:{STAMP}:t>\n\n"
        f"**Servers in:** 3\n**Discord Version:** {discord.__version__}"
    )
    assert embed.colour.value == 0x7BE81B and embed.timestamp is not None


@pytest.mark.parametrize(
    "log, title, color",
    [
        (logs.guild_joined, "Guild Joined", discord.Color.green()),
        (logs.guild_left, "Guild Left", discord.Color.red()),
    ],
)
def test_joined_and_left_servers_are_logged(client, log, title, color):
    asyncio.run(log(client, guild()))
    client.get_channel.assert_called_once_with(13)
    embed = sent(client)
    assert (embed.title, embed.description, embed.color) == (title, "Tavern (5)", color)
    assert embed.thumbnail.url == "icon.png" and embed.timestamp is not None
    assert fields(embed) == [
        ("Member Count", "12", True),
        ("Owner", "<@9> (9)", True),
        ("Total Bot Guilds", "3", True),
    ]


def test_server_log_leaves_out_what_is_unknown(client):
    asyncio.run(
        logs.guild_left(client, guild(member_count=None, owner=None, icon=None))
    )
    assert fields(sent(client)) == [("Total Bot Guilds", "3", True)]
    assert sent(client).thumbnail.url is None


def test_nothing_is_posted_without_a_channel(client, monkeypatch):
    monkeypatch.delenv("ONLINE_LOG_CHANNEL_ID")
    client.get_channel = MagicMock(return_value=None)
    asyncio.run(logs.came_online(client))
    client.get_channel.assert_called_once_with(0)
    client.room.send.assert_not_awaited()


def test_failed_post_is_not_raised(client):
    error = discord.HTTPException(MagicMock(status=403), "no")
    client.room.send.side_effect = error
    asyncio.run(logs.came_online(client))


def test_failed_command_is_logged_unless_no_command_was_found(client):
    asyncio.run(logs.command_failed(client, used(command_failed=True, command=slash())))
    assert "**Status:** <:no:1036810470860013639> Failed" in sent(client).description
    client.room.send.reset_mock()
    asyncio.run(logs.command_failed(client, used(command=None)))
    client.room.send.assert_not_awaited()
