order: 5
title: Role order and permissions
description: Why the bot cannot give a role, and how to fix role order and channel permissions in Discord.
group: Getting started

# Role order and permissions

Almost every "the bot cannot give the role" problem comes down to one of the two things on this page.

## The bot's role must be above the subscriber role

Discord only lets a bot give or remove roles that are lower than its own highest role.

1. Open **Server Settings**, then **Roles**.
2. Find the role named **Subscriber Role**. Discord created it when you added the bot.
3. Drag it above the role you give to subscribers.
4. Save.

## The bot needs Manage Roles

In the same list, open the bot's role and make sure **Manage Roles** is switched on. It is on by default when you add the bot from [subscriber.gg/invite](/invite).

## Log channel permissions

In the channel you chose as the log channel, the bot needs:

- **Send Messages**
- **Embed Links**

If the log channel is private, add the bot's role to the channel first.

## How to tell it worked

Run `/setup`, press **Edit Existing** and pick the role again. If nothing is wrong, the panel shows the role with a tick next to it.
