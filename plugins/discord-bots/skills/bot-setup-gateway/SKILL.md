---
name: bot-setup-gateway
description: Set up a Discord bot or app correctly as of December 2026 - API v10 (an unversioned URL still means deprecated v6), the bot token and resets, OAuth2 installs for servers (integration_type 0) and users (1), the gateway lifecycle (hello, identify, heartbeat with jitter, resume via resume_gateway_url, reconnect, invalid session, which close codes must not reconnect), intents with their bits, the privileged intents (GUILD_MEMBERS, GUILD_PRESENCES, MESSAGE_CONTENT) and the June 2026 review rule (10,000 users, yearly re-review), what message content a bot gets without the intent, the 1000-identifies-a-day token reset, sharding (2500 guilds per shard, max_concurrency), channel obfuscation (live since 16 Nov 2026), and current discord.py / discord.js / Pycord / nextcord / hikari / JDA versions. Use when someone starts a bot, picks a library, gets DisallowedIntents (4014) or empty message content, or plans sharding.
---

# Bot setup and the gateway

A Discord bot is an application with a bot user. It receives events over a
WebSocket (the gateway) and acts over HTTP. Most "my bot is online but does
nothing" problems are intents, an unversioned URL, or a missing scope. Facts
checked 7 December 2026 against Discord's API docs and the library
registries; sources in `reference.md`.

## Minimal bots

```python
# discord.py 2.7 (Python 3.8+)
import os
import discord
from discord import app_commands

intents = discord.Intents.default()          # no members, presences or message_content
client = discord.Client(intents=intents, allowed_mentions=discord.AllowedMentions.none())
tree = app_commands.CommandTree(client)

@tree.command(description="Check the bot is alive")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("pong", ephemeral=True)

@client.event
async def setup_hook():
    await tree.sync(guild=discord.Object(int(os.environ["DEV_GUILD_ID"])))  # instant on one server

client.run(os.environ["DISCORD_TOKEN"])
```

```js
// discord.js 14.28 (Node 18+)
import { Client, GatewayIntentBits, Events } from "discord.js";
const client = new Client({ intents: [GatewayIntentBits.Guilds], allowedMentions: { parse: [] } });
client.on(Events.InteractionCreate, async (i) => {
  if (i.isChatInputCommand() && i.commandName === "ping") await i.reply({ content: "pong", flags: 64 });
});
client.login(process.env.DISCORD_TOKEN);
```

Slash-command bots usually need **no privileged intent at all**. Register
commands separately (`interactions-commands`).

## Libraries (checked 7 December 2026)

| Library | Version | Runtime |
|---|---|---|
| discord.py | 2.7.1 (2.7 added DAVE voice, checkbox/radio components) | Python 3.8+ |
| discord.js | 14.28.1; v15 only as dev builds | Node 18+ |
| Pycord (`py-cord`) | 2.8.1 | Python 3.10-3.14 |
| nextcord | 3.2.0 | Python 3.12+ |
| hikari | 2.7.0 | Python 3.11+ |
| JDA | 6.7.0 (handles channel obfuscation) | Java 8+ |

Voice bots: non-end-to-end-encrypted voice (non-DAVE) is unsupported since
1 March 2026, so use a library version with DAVE support.

## Token and install

- Get the token on the app's **Bot** page ("Reset Token"); it is shown once.
  Keep it in an environment variable or secret store, never in code, a repo
  or a chat. Over 1000 IDENTIFY calls in 24 hours (all shards) resets the
  token and emails you, so a crash-loop can lock you out.
- Call `https://discord.com/api/v10/...`. With no version in the URL the API
  uses v6, which is deprecated.
- Install link:
  `https://discord.com/oauth2/authorize?client_id=<APP_ID>&scope=bot+applications.commands&permissions=<INT>`
  (`permissions-roles` builds it). `integration_type=0` installs to a server
  (needs a member with Manage Server); `integration_type=1` installs to a user
  account and must first be enabled under Installation > Installation Contexts.
- Unverified apps stop at 100 servers; App Verification (the team owner
  verifies their identity with Stripe) lifts that.

## Intents

| Intent | Bit | Note |
|---|---|---|
| GUILDS | 0 | almost always needed |
| GUILD_MEMBERS | 1 | **privileged**: member join/leave/update, full member lists |
| GUILD_MODERATION | 2 | bans, audit log entries (was GUILD_BANS) |
| GUILD_EXPRESSIONS | 3 | emojis, stickers, sounds |
| GUILD_VOICE_STATES | 7 | voice bots |
| GUILD_PRESENCES | 8 | **privileged** |
| GUILD_MESSAGES / DIRECT_MESSAGES | 9 / 12 | message events (content needs bit 15) |
| GUILD_MESSAGE_REACTIONS | 10 | reaction roles |
| MESSAGE_CONTENT | 15 | **privileged**: `content`, `embeds`, `attachments`, `components`, `poll` of others' messages |
| AUTO_MODERATION_* | 20, 21 | AutoMod config and executions |
| GUILD_MESSAGE_POLLS / DIRECT_MESSAGE_POLLS | 24 / 25 | poll votes |

- Privileged intents must be switched on in the portal (Bot > Privileged
  Gateway Intents) **and** requested in code; otherwise the gateway closes
  with 4014 (`DisallowedIntents`). An invalid bit closes with 4013.
- Without MESSAGE_CONTENT a bot still sees the content of its own messages,
  DMs with it, messages that mention it, and the target of a message
  context-menu command. Prefix commands (`!help`) therefore need the
  intent; slash commands do not.
- **Since 10 June 2026** privileged intents are free to toggle until the app
  reaches 10,000 unique users. Past that Discord notifies you; apply within
  90 days and re-apply every year. Intent review is now separate from App
  Verification (older pages still mention 100 servers).

## Gateway lifecycle (what libraries do for you)

1. Get the URL (`GET /gateway/bot`, which also returns the recommended shard
   count and `session_start_limit`), connect with `?v=10&encoding=json`.
2. **Hello** (op 10) gives `heartbeat_interval`. Send the first heartbeat
   after `interval x random(0..1)`, then every interval. No ACK (op 11)
   before the next beat means a zombied connection: close with a code other
   than 1000/1001 and resume.
3. **Identify** (op 2) with token, intents and `shard`. READY returns
   `session_id` and `resume_gateway_url`: keep both.
4. On a drop, op 7 Reconnect, or op 9 Invalid Session with `d: true`:
   connect to `resume_gateway_url` and send **Resume** (op 6); missed events
   replay. With `d: false`, identify again.
5. Do **not** reconnect after close codes 4004 (bad token), 4010 (invalid
   shard), 4011 (sharding required), 4012 (bad version), 4013 (invalid
   intents) or 4014 (disallowed intents): fix the cause.

Closing with 1000/1001 ends the session (bot shows offline). You may send at
most 120 gateway events per 60 seconds per connection.

## Sharding

Each shard holds at most 2500 guilds; past that the gateway closes with 4011.
`shard_id = (guild_id >> 22) % num_shards`; DMs go to shard 0. Start shards
in buckets of `max_concurrency` per 5 seconds (bucket = `shard_id %
max_concurrency`). Libraries do this automatically
(`AutoShardedClient` in discord.py, `ShardingManager` in discord.js). Above
150,000 guilds Discord assigns large-bot sharding with its own multiples.

## Channel obfuscation (since 16 November 2026)

Channels the bot cannot view still arrive over the gateway, but named
`___hidden___`, with the `CHANNEL_OBFUSCATED` flag (`1 << 17`) and an
@everyone deny overwrite; `GET /guilds/{id}/channels` leaves them out.
Detect them by the flag, never by the name, and do not treat them as
configuration errors.
