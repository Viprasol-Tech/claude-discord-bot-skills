---
name: interactions-commands
description: Build Discord slash commands, context-menu commands and interaction handlers that never show "The application did not respond" - command types and limits (100 slash, 15 user and 15 message commands, 200 creates a day per guild, names 1-32, descriptions 1-100, 25 options and choices, 8000 characters per command), registration (guild commands update instantly, PUT is a bulk overwrite of every type), contexts and integration_types for user-installable apps (dm_permission is deprecated), default_member_permissions, autocomplete, the 3-second initial-response deadline, deferral and the 15-minute token, followups, response types, and the HTTP interactions endpoint with Ed25519 signature checks (X-Signature-Ed25519, X-Signature-Timestamp, 401 on failure, PING/PONG). Use when someone adds or syncs commands, handles buttons or modals, moves to an HTTP interactions endpoint, or sees commands not appearing or interactions failing.
---

# Interactions and commands

An interaction (slash command, button, select, modal submit, autocomplete)
must get an **initial response within 3 seconds**, or Discord shows "The
application did not respond" and the token dies. After a response, the token
stays valid for 15 minutes for followups and edits. Facts checked
7 December 2026 against Discord's interaction docs; sources in
`reference.md`.

## Respond in time: defer anything slow

```python
# discord.py
@tree.command(description="Summarise today's trades")
async def report(interaction: discord.Interaction):
    await interaction.response.defer(thinking=True, ephemeral=True)   # within 3 s
    text = await build_report()                                       # may take 30 s
    await interaction.followup.send(text[:2000], ephemeral=True)
```

```js
// discord.js
await interaction.deferReply({ flags: MessageFlags.Ephemeral });
const text = await buildReport();
await interaction.editReply(text.slice(0, 2000));
```

Raw callback types: 4 reply, 5 deferred reply (shows "thinking"), 6 deferred
update (components: no visible change), 7 update the message (components),
8 autocomplete result, 9 modal. A modal cannot be shown after deferring, and
type 10 (PREMIUM_REQUIRED) is deprecated in favour of premium buttons.
Followups: `POST /webhooks/{application_id}/{token}`; edit the first reply
with `PATCH /webhooks/{application_id}/{token}/messages/@original`. A
deferred response (type 5) may only set the EPHEMERAL flag; add
Components V2 when you edit the original.

## Command limits

| Item | Limit |
|---|---|
| Global commands per app | 100 slash, 15 user, 15 message (same per guild) |
| Creates | 200 per day per guild (a bulk overwrite that adds commands counts) |
| Name | 1-32 characters for slash commands: Unicode letters and digits, `-`, `_` (lowercase where a letter has one) |
| Description | 1-100 characters (empty for user/message commands) |
| Options | 25 per level, required ones first; choices 25 (name and value up to 100) |
| Whole command | 8000 characters across names, descriptions and values |
| String option length | up to 6000 (`min_length` / `max_length`) |

Option types: 1 subcommand, 2 subcommand group, 3 string, 4 integer,
5 boolean, 6 user, 7 channel, 8 role, 9 mentionable, 10 number,
11 attachment. Autocomplete returns at most 25 choices and cannot be
combined with `choices`; values typed by the user are not validated by
Discord, so check them on submit.

## Registering commands

- Register over HTTP only: `PUT /applications/{app_id}/commands` (global) or
  `/applications/{app_id}/guilds/{guild_id}/commands` (one server).
- **PUT replaces every command of every type** with the list you send:
  never PUT a partial list.
- Guild commands update instantly: use a test server while developing.
- Sync from a deploy step or an owner-only command, not on every start
  (the 200-creates-a-day limit, and global commands are shared by all
  servers). discord.py: `await tree.sync()` (global) or
  `tree.copy_global_to(guild=...)` then `tree.sync(guild=...)`. discord.js:
  `rest.put(Routes.applicationCommands(clientId), { body })` or
  `Routes.applicationGuildCommands(clientId, guildId)`.

## Who can use a command, and where

- `default_member_permissions`: a permission bitfield **as a string**
  (`"8192"` = Manage Messages); `"0"` hides it from everyone but admins until
  a server overrides it. Server admins can change it in Integrations; per-
  command permission overwrites need a user OAuth2 Bearer token with
  `applications.commands.permissions.update`, not the bot token.
- `contexts`: 0 server, 1 DM with the bot, 2 other DMs and group DMs.
  `integration_types`: 0 server install, 1 user install. Both apply to
  global commands. `dm_permission` is deprecated: use `contexts`.
- User-installed apps that are not in the server get at most 5 followups per
  interaction and act with the user's permissions, so check
  `interaction.app_permissions` before sending embeds or files.
- `nsfw: true` age-restricts a command; apps in the App Directory cannot
  have age-restricted commands.

## HTTP interactions endpoint (no gateway)

Setting an Interactions Endpoint URL in the portal moves **all**
interactions from the gateway to HTTP. Discord only saves the URL if the
endpoint answers a PING (`{"type": 1}`) with `{"type": 1}` and verifies
signatures, and it keeps sending invalid signatures later: an endpoint that
accepts them is removed and you are notified.

```python
# FastAPI + cryptography + httpx; PUBLIC_KEY (hex) and APP_ID come from the portal
import os

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request

APP_ID = os.environ["DISCORD_APP_ID"]
VERIFY_KEY = Ed25519PublicKey.from_public_bytes(bytes.fromhex(os.environ["DISCORD_PUBLIC_KEY"]))
NO_PINGS = {"parse": []}
app = FastAPI()


async def finish_report(token: str) -> None:
    text = await build_report()                                    # slow work, after the 3-second ack
    async with httpx.AsyncClient() as http:                        # the interaction token is the credential
        await http.patch(f"https://discord.com/api/v10/webhooks/{APP_ID}/{token}/messages/@original",
                         json={"content": text[:2000], "allowed_mentions": NO_PINGS})


@app.post("/interactions")
async def interactions(request: Request, background: BackgroundTasks):
    body = await request.body()                                    # raw bytes, before any JSON parsing
    sig = request.headers.get("X-Signature-Ed25519", "")
    ts = request.headers.get("X-Signature-Timestamp", "")
    try:
        VERIFY_KEY.verify(bytes.fromhex(sig), ts.encode() + body)
    except (InvalidSignature, ValueError):
        raise HTTPException(status_code=401, detail="invalid request signature")
    data = await request.json()
    kind = data["type"]
    if kind == 1:                                                  # PING
        return {"type": 1}
    if kind == 4:                                                  # autocomplete: only type 8 is allowed
        return {"type": 8, "data": {"choices": []}}
    if kind == 3:                                                  # button / select: ack without changing it
        return {"type": 6}
    if kind == 2 and data["data"]["name"] == "ping":
        return {"type": 4, "data": {"content": "pong", "flags": 64, "allowed_mentions": NO_PINGS}}
    if kind == 2 and data["data"]["name"] == "report":
        background.add_task(finish_report, data["token"])          # runs after this response is sent
        return {"type": 5, "data": {"flags": 64}}                  # "thinking...", ephemeral
    return {"type": 4, "data": {"content": "Unknown command", "flags": 64}}
```

- Verify over the **raw body**; re-serialised JSON will not match.
- Return within 3 seconds: hand slow work to a background task that edits
  the original response (as above) or posts followups. Use a real job queue
  if the work can outlive the web process.
- Interaction endpoints are not counted against the bot's global rate limit
  (`rate-limits-scale`).
- Gateway and HTTP delivery are exclusive: a bot cannot receive the same
  interaction both ways.

## Component and modal handlers

- Route on `custom_id` (`close:1042`), but treat it as user input: re-check
  that the user may do this (ownership, permissions) when it arrives.
- Buttons on old messages keep working after a restart only if you handle
  them statelessly (persistent views in discord.py, a global
  `interactionCreate` handler in discord.js).
