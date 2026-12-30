title: Subscriber Role - YouTube subscriber roles for Discord
description: Subscriber Role is a free Discord bot that gives a role to members who are subscribed to your YouTube channel and removes it when they unsubscribe.

<section class="hero" markdown="1">
<div markdown="1">

# Give your YouTube subscribers *a role* on Discord.

Members who subscribe to your channel get a role. If they unsubscribe, it is removed.

[Add to Discord](/invite){.button} [How it works](#how-it-works){.button .quiet}

<b data-count="accounts">{{accounts}}</b> YouTube accounts linked across <b data-count="servers">{{servers}}</b> servers.

</div>
{{hero}}
</section>

<section class="band" markdown="1">

## How it works

There is no dashboard and no account to create. Everything happens inside your server.

<div class="steps" markdown="1">
<div markdown="1">
{{step_setup}}

### An admin runs `/setup`

Choose the YouTube channel, the role to give and a channel for the log.

</div>
<div markdown="1">
{{step_verify}}

### A member runs `/verify`

They sign in with Google. If they are subscribed, they get the role straight away.

</div>
<div markdown="1">
{{step_checks}}

### The bot keeps checking

A member who unsubscribes later loses the role. Nobody has to do anything.

</div>
</div>

Every step is explained in the [setup guide](/docs/setup).

</section>

<section markdown="1">

## Free and Premium

The bot is free for one YouTube channel in every server. Premium adds more channels and a few extras.

<div class="plans" markdown="1">
<div markdown="1">

### Free

For one YouTube channel.

- One YouTube channel per server
- Role given and removed automatically
- Log channel and statistics

[Add to Discord](/invite){.button}

</div>
<div markdown="1">

### Premium

Run `/premium` in your server to upgrade.

- Up to 5 YouTube channels per server
- Your own message when a member verifies
- Your own message when a member unsubscribes
- Priority checks that run more often
- Tier roles for long-time subscribers

[More about Premium](/docs/premium){.button}

</div>
</div>

</section>

<section class="band questions" markdown="1">

## Questions

<details markdown="1">
<summary>What can the bot see when I sign in with Google?</summary>

Only whether you are subscribed to the channel the server chose, and the date you subscribed. It cannot see your email address or watch history, and it cannot change anything on your account. The [Privacy Policy](/privacy) lists everything that is stored.

</details>
<details markdown="1">
<summary>How quickly is the role removed after someone unsubscribes?</summary>

The bot rechecks subscribed members about every 12 hours, so the role is usually gone within a day. [How often the bot checks](/docs/checks) has the details.

</details>
<details markdown="1">
<summary>Do members have to verify again later?</summary>

No. They sign in once, and the bot keeps checking by itself.

</details>
<details markdown="1">
<summary>Can I use more than one YouTube channel?</summary>

One channel per server is free. [Premium](/docs/premium) allows up to five, each with its own role.

</details>
<details markdown="1">
<summary>Is the code public?</summary>

Yes. It is on [GitHub](https://github.com/iancheung0202/Subscriber-Role) under the AGPL-3.0 licence.

</details>

</section>

<section class="closing" markdown="1">

## Your subscribers are already in your Discord.

Give them a role for it. Free for one YouTube channel, and set up with one command.

[Add to Discord](/invite){.button} [Read the setup guide](/docs/setup){.button .quiet}

</section>
