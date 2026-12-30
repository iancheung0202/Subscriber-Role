order: 7
title: I did not get the role
description: Every message the Subscriber Role sign-in page can show, what it means and what to do.
group: For members

# I did not get the role

After you sign in with Google, a page tells you what happened. Find the heading you saw below.

## You need to do something

| Page says | What it means | What to do |
|---|---|---|
| Not Subscribed | The Google account you chose is not subscribed to the channel. | Subscribe, then run `/verify` again. If you have several Google accounts, pick the one you use on YouTube. |
| Sign-In Cancelled | You closed or declined the Google screen. | Run `/verify` again. |
| Sign-In Failed | Google did not give the bot access. | Run `/verify` again and allow access when Google asks. |
| Invalid Link | The link is older than one hour or was changed. | Run `/verify` again for a new link. |
| Account Already Linked | This YouTube account belongs to another member of the server. | Use a different YouTube account. |
| Member Not Found | You are not in the Discord server. | Join the server, then run `/verify` again. |

## A server admin needs to do something

| Page says | What to do |
|---|---|
| Server Not Set Up | Run `/setup`. See [Setup, step by step](/docs/setup). |
| Role Not Found | The subscriber role was deleted. Run `/setup` and pick a role again. |
| Permission Error | Move the bot's role above the subscriber role. See [Role order and permissions](/docs/permissions). |

## Try again later

"Try Again Later" and "Internal Server Error" mean the bot, Discord or YouTube had a problem at that moment. Wait a few minutes and run `/verify` again.

## The page said it worked, but I have no role

Ask a server admin to check the log channel. If the bot gave the role and another bot or a person removed it, the log shows both.
