import datetime
import types

import discord
import pytest
from prometheus_client import REGISTRY

import api
import metrics


def value(name, **labels):
    return REGISTRY.get_sample_value(name, labels) or 0


def guild(guild_id, members, joined="2026-11-05", name="Guild"):
    me = types.SimpleNamespace(
        joined_at=datetime.datetime.fromisoformat(joined) if joined else None
    )
    return types.SimpleNamespace(id=guild_id, name=name, member_count=members, me=me)


def used(kind=discord.InteractionType.application_command, data=None, seconds=2):
    return types.SimpleNamespace(
        type=kind,
        data=data or {},
        guild=types.SimpleNamespace(id=1, name="Guild"),
        command=types.SimpleNamespace(qualified_name="verify"),
        created_at=discord.utils.utcnow() - datetime.timedelta(seconds=seconds),
    )


def test_servers_are_counted_like_the_nightly_report():
    guilds = [guild(1, 100), guild(2, 50, "2026-10-01"), guild(3, 10, None)]
    metrics.set_servers(guilds, {1: 2, 2: 1, 9: 1}, {1: (8, 6)}, {1: 5})
    states = {s: value("subscriber_servers", state=s) for s in ("joined", "set_up")}
    assert states == {"joined": 3, "set_up": 2}
    assert value("subscriber_servers", state="verified") == 1
    assert value("subscriber_servers", state="removed") == 1
    assert value("subscriber_members") == 160
    accounts = lambda state: value("subscriber_accounts", state=state)
    assert [accounts(s) for s in ("linked", "subscribed", "synced_daily")] == [8, 5, 6]
    assert accounts("top_server") == 8
    assert value("subscriber_joined_servers", month="2026-11") == 1
    assert value("subscriber_joined_servers", month="2026-10") == 1


def test_quota_limits_come_from_the_environment():
    limit = lambda name: value("subscriber_quota_limit", limit=name)
    assert limit("youtube") == 50 and limit("sync") == 0


def test_top_servers_are_listed_and_old_ones_dropped():
    def top(guild_id, field):
        labels = dict(guild_id=str(guild_id), guild="Guild", joined="2026-11-05")
        return REGISTRY.get_sample_value(
            "subscriber_top_server", {**labels, "field": field}
        )

    many = [guild(n, n) for n in range(1, 41)]
    metrics.set_servers(many, {}, {1: (9, 9)}, {1: 4})
    assert top(40, "members") == 40 and top(26, "members") == 26
    assert top(25, "members") is None
    assert top(1, "linked") == 9 and top(1, "subscribed") == 4
    metrics.set_servers(many[1:], {}, {}, {})
    assert top(1, "linked") is None


def test_premium_is_split_into_paid_and_owner(monkeypatch):
    monkeypatch.setenv("OWNER_IDS", "7, 8")
    monkeypatch.setenv("DISCORD_PREMIUM_SKU_ID", "5")
    bought = lambda user, sku=5: types.SimpleNamespace(user_id=user, sku_id=sku)
    metrics.set_premium([bought(7), bought(8), bought(9), bought(9, sku=6)])
    assert value("subscriber_premium", buyer="owner") == 2
    assert value("subscriber_premium", buyer="paid") == 1


@pytest.mark.parametrize(
    "kind, data, name",
    [
        (discord.InteractionType.application_command, {}, "command"),
        (discord.InteractionType.modal_submit, {}, "form"),
        (discord.InteractionType.component, {"component_type": 2}, "button"),
        (discord.InteractionType.component, {"component_type": 3}, "menu"),
        (discord.InteractionType.autocomplete, {}, "autocomplete"),
    ],
)
def test_interaction_counts_by_kind_and_server(kind, data, name):
    before = value("subscriber_interactions_total", kind=name)
    server = dict(guild_id="1", guild="Guild")
    in_server = value("subscriber_guild_interactions_total", **server)
    metrics.count_interaction(used(kind, data))
    assert value("subscriber_interactions_total", kind=name) == before + 1
    counted = 0 if name == "autocomplete" else 1
    assert value("subscriber_guild_interactions_total", **server) == in_server + counted


def test_command_counts_by_outcome_and_time():
    metrics.count_command(used(seconds=2), "ok")
    metrics.count_command(used(seconds=0), "failed")
    count = lambda status: value(
        "subscriber_commands_total", command="verify", status=status
    )
    assert count("ok") == 1 and count("failed") == 1
    bucket = lambda le: value(
        "subscriber_command_seconds_bucket", command="verify", le=le
    )
    assert bucket("1.0") == 1 and bucket("3.0") == 2


def test_sync_counts_what_it_did_and_how_it_ended():
    stats = dict(checked=5, added=2, removed=1, failed=1, remaining=7)
    metrics.count_sync(dict(stats, quota_hit=False, limit_hit=False))
    metrics.count_sync(dict(stats, quota_hit=True, limit_hit=False))
    metrics.count_sync(dict(stats, quota_hit=False, limit_hit=True))
    metrics.count_sync()
    for result in ("completed", "quota", "limit", "error"):
        assert value("subscriber_sync_runs_total", result=result) == 1
    assert value("subscriber_sync_members_total", result="checked") == 15
    assert value("subscriber_sync_members_total", result="added") == 6
    assert value("subscriber_sync_remaining") == 7


def test_result_page_is_counted_by_title():
    before = value("subscriber_pages_total", title="Not Subscribed")
    api.render_response("Not Subscribed", "x")
    assert value("subscriber_pages_total", title="Not Subscribed") == before + 1


def test_nothing_is_watched_without_a_port():
    assert metrics.PORT == 0
    bot = types.SimpleNamespace(listen=None)
    metrics.watch(bot)


def test_site_labels_stop_growing_at_the_limit(monkeypatch):
    monkeypatch.setattr(metrics, "SITE_LABELS", len(metrics.VIEWS._metrics) + 1)
    metrics.count_site("/", "one.example", "page", "")
    metrics.count_site("/", "two.example", "page", "")
    metrics.count_site("/", "one.example", "page", "")
    assert metrics.VIEWS.labels("/", "one.example")._value.get() == 2
    assert metrics.VIEWS.labels("/", "other")._value.get() == 1
    assert ("/", "two.example") not in metrics.VIEWS._metrics
