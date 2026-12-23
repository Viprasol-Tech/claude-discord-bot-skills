# Discord Bots

Skills for building Discord bots and apps that the API accepts and Discord's rules allow: setup, tokens and the gateway,
slash commands that answer within 3 seconds, messages and components within their limits, permissions and role
hierarchy, rate limits at scale, and the Developer Policy.

## Try it

1. "My slash command says 'The application did not respond'. Here is my handler."
2. "Why can't my bot post in #announcements? Here are the role and channel overwrites."
3. "Check this embed payload before I send it."
4. "Build an install link for my bot that asks only for the permissions it needs."

## Skills

- **bot-setup-gateway**: API v10, tokens, OAuth2 installs, intents and privileged intents, sharding
- **interactions-commands**: command types and limits, the 3-second deadline, deferral, Ed25519 verification
- **messages-components**: content, embed, Components V2 and poll limits
- **permissions-roles**: the permission bitfield, overwrites and role hierarchy
- **rate-limits-scale**: per-route buckets, 429 handling and the invalid-request ban
- **policy-security**: the Developer Policy, monetization and token security

## What it runs, reads and sends

- Runs two Python scripts from this folder: `discord_message_check.py` (checks a message payload against Discord's limits and
  splits long text) and `discord_perms.py` (decodes permission numbers, builds install links, explains channel access).
  They use only the Python standard library (3.10 or newer).
- The scripts read only the files or values you give them, print a result and write nothing.
- Nothing is sent anywhere: the scripts never connect to Discord, make no network calls and do not need your bot token.
- The plugin never asks you to paste a bot token into the chat. If one appears, it tells you to reset it.

## Help

Questions and problems: https://github.com/Viprasol-Tech/claude-discord-bot-skills/issues (never paste a token, secret or real user data)
or support@viprasol.com. MIT licence. Made by Viprasol Tech, https://viprasol.com.
Not affiliated with Discord.
