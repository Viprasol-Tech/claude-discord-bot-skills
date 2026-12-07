# Security policy

## Reporting a vulnerability

Please report security problems privately through
[GitHub security advisories](https://github.com/Viprasol-Tech/claude-discord-bot-skills/security/advisories/new)
or by email to [support@viprasol.com](mailto:support@viprasol.com). Do not open a public issue.
We aim to reply within 3 working days. Vulnerabilities in Discord itself go to
[Discord's bug bounty program](https://discord.com/security).

## Scope

- The bundled scripts (`discord_message_check.py`, `discord_perms.py`) read files you
  pass in and make no network calls; they never need a bot token.
- Skill instructions that could lead an assistant to leak a bot token, skip interaction
  signature checks, ping everyone by accident, or automate a user account.

## Keep secrets out of chats

These skills never need your credentials. Never paste a bot token, client secret,
public-key-signed request or webhook URL into an issue, pull request or chat. If a
token leaks, reset it in the Developer Portal (Bot page) immediately; a webhook URL is
a credential too: delete and recreate the webhook.
