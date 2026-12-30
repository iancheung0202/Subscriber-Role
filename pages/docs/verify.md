order: 6
title: Verifying
description: What members do to get the subscriber role: run /verify and sign in with Google.
group: For members

# Verifying

This page is for members of a server that uses Subscriber Role.

## Get the role

1. Subscribe to the YouTube channel, if you have not already.
2. In the Discord server, run `/verify`.
3. Click the link in the bot's reply. Only you can see that reply.
4. Sign in with the Google account you use on YouTube and allow access.
5. A page tells you the result. If you are subscribed, you already have the role.

The bot's reply looks like this:

{{verify_reply}}

The link works for one hour. If it has expired, run `/verify` again.

## What Google asks you to allow

Google shows a screen asking whether Subscriber Role may view your YouTube account. The bot uses this for one thing: asking YouTube whether you are subscribed to the channel the server chose.

It cannot post, comment, subscribe or change anything. It does not see your email address, password or watch history. The [Privacy Policy](/privacy) lists exactly what is stored.

## You only do this once

After you have verified, the bot checks your subscription by itself. You keep the role for as long as you stay subscribed.

## One YouTube account per member

A YouTube account can be linked to one member in each server. If you see "Account Already Linked", that YouTube account was used by another Discord account in the same server.

## Remove the bot's access

You can take back access at any time on your [Google Account permissions](https://myaccount.google.com/permissions) page. The bot can then no longer check your subscription, and the role is removed.
