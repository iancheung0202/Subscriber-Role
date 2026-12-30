order: 10
title: Subscriber-only giveaways
description: Run a Discord giveaway that only YouTube subscribers can enter, using the subscriber role.
group: Features

# Subscriber-only giveaways

Subscriber Role does not run giveaways itself. It gives you a role that only current subscribers have, and most giveaway bots can require a role to enter.

1. Set up Subscriber Role as usual, so subscribers have the role.
2. In your giveaway bot, create the giveaway and set the subscriber role as the **required role**.
3. Tell members to run `/verify` first if they do not have the role yet.

Because the role is removed when someone unsubscribes, people cannot subscribe, enter and leave again without losing their entry requirement.

The same idea works for anything in Discord that can be limited to a role: private channels, events or reaction roles.
