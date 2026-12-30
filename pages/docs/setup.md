order: 3
title: Setup, step by step
description: Set up Subscriber Role with the /setup command: choose the YouTube channel, the subscriber role and the log channel.
group: Getting started

# Setup, step by step

Setup is one command inside your server and takes about two minutes.

## Before you start

- You need the **Manage Server** permission, the same one that lets you add a bot.
- Know your YouTube channel's **@handle** or have its link ready.
- Create the role you want subscribers to get, if it does not exist yet.

## Run /setup

Type `/setup` in any channel and press **Add New**. Only you can see the panel.

{{setup_panel}}

### 1. Set the YouTube channel

Press **Set YouTube Channel** and type the channel's @handle, or paste its link or channel ID. The panel then shows the channel's name, so you can check it is the right one. [Choose your YouTube channel](/docs/youtube-channel) lists everything it accepts.

### 2. Pick the subscriber role

Choose the role from the first menu. The bot checks straight away that it is allowed to give that role.

!!! warning "If the bot says it cannot manage the role"
    Open **Server Settings**, then **Roles**, and drag the bot's own role above the subscriber role. Discord only lets a bot give roles that sit below its own. See [Role order and permissions](/docs/permissions).

### 3. Pick a log channel

Choose a channel from the second menu. The bot posts a line there each time it gives or removes the role. A private staff channel works well.

## Tell your members

Members run `/verify` and sign in with Google. Most servers pin a short message in a welcome channel, for example:

> To get the Subscriber role, run `/verify` and sign in with the Google account you use on YouTube.

[Verifying](/docs/verify) describes what members see.

## If something looks wrong

| What you see | What to do |
|---|---|
| The bot could not find that YouTube channel. | Check the handle's spelling, or paste the channel's link. See [Choose your YouTube channel](/docs/youtube-channel). |
| The bot cannot manage this role. | Move the bot's role above the subscriber role. |
| Bot is missing permissions in the log channel. | Give the bot Send Messages and Embed Links in that channel. |
