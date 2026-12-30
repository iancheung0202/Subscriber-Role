order: 8
title: How often the bot checks
description: When Subscriber Role rechecks subscriptions and how long it takes for a role to be removed.
group: Features

# How often the bot checks

After a member has verified, the bot keeps checking their subscription without them doing anything.

## The schedule

| Member | Rechecked about every |
|---|---|
| Subscribed at the last check | 12 hours |
| Not subscribed at the last check | 24 hours |

So a member who unsubscribes usually loses the role within a day. A member who subscribes again gets it back at their next check, or straight away if they run `/verify`.

Servers with [Premium](/docs/premium) are checked first in every round.

## What you see

Each change is posted in your log channel, for example:

{{log_lines}}

## When a check cannot be done

If a member removes the bot's access in their Google account, the bot can no longer check them and removes the role.
