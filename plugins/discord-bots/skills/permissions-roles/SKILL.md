---
name: permissions-roles
description: Work out Discord permissions correctly - the permission bitfield (52 flags from CREATE_INSTANT_INVITE to BYPASS_SLOWMODE, sent as decimal strings), the OAuth2 install link with a minimal permissions integer, how channel access is computed (@everyone, roles, role and member overwrites, ADMINISTRATOR, owner), implicit denials (no VIEW_CHANNEL hides everything, no SEND_MESSAGES drops embeds, files and @everyone), threads needing SEND_MESSAGES_IN_THREADS, timed-out members, role hierarchy for kicks, bans and role edits, and the permissions that need the owner's 2FA. Includes a tested calculator (decode, encode, invite link, explain). Use when a bot "can't send messages", gets error 50013 ("You lack permissions to perform that action") or 50001 ("Missing access"), when someone builds an invite link, or designs moderation features.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/discord_perms.py *)
---

# Permissions and roles

Most "my bot doesn't work in that channel" reports are permission maths:
a channel overwrite, a missing `VIEW_CHANNEL`, a role below the target, or a
thread. Facts checked 7 December 2026 against Discord's permissions docs;
sources in `reference.md`.

## Tool

```bash
python ${CLAUDE_SKILL_DIR}/scripts/discord_perms.py decode 274877975552
python ${CLAUDE_SKILL_DIR}/scripts/discord_perms.py encode view_channel send_messages embed_links read_message_history
python ${CLAUDE_SKILL_DIR}/scripts/discord_perms.py invite --client-id <APP_ID> view_channel send_messages embed_links
python ${CLAUDE_SKILL_DIR}/scripts/discord_perms.py explain state.json --need send_messages embed_links
```

Names are accepted as `send_messages`, `SendMessages` (discord.js),
`"Send Messages"` or client labels such as "Timeout Members". `explain`
applies Discord's algorithm to a JSON description of the member's roles and
the channel's overwrites and says which permission is missing and why.
Optional fields: `timed_out`, `thread`, `private_thread` and `thread_member`
(JSON booleans). In a thread, `--need send_messages` checks
SEND_MESSAGES_IN_THREADS.

## The bitfield

Permissions are a variable-length integer that the API serialises as a
**string**; keep them as strings or big integers, not 32-bit numbers.
Common bot needs:

| Task | Permissions |
|---|---|
| Read and reply in a channel | `VIEW_CHANNEL`, `SEND_MESSAGES`, `READ_MESSAGE_HISTORY` (+ `EMBED_LINKS`, `ATTACH_FILES`) |
| Reply inside threads | `SEND_MESSAGES_IN_THREADS` (not `SEND_MESSAGES`) |
| Delete others' messages, pin | `MANAGE_MESSAGES`, `PIN_MESSAGES` |
| Give / take roles | `MANAGE_ROLES` + the role must be below the bot's highest role |
| Kick, ban, timeout | `KICK_MEMBERS`, `BAN_MEMBERS`, `MODERATE_MEMBERS` + target below the bot |
| Polls | `SEND_POLLS` |
| Reply to a message (message reference) | also `READ_MESSAGE_HISTORY` |
| Create emoji / stickers, scheduled events | `CREATE_GUILD_EXPRESSIONS`, `CREATE_EVENTS` |

Since 23 February 2026 pinning needs `PIN_MESSAGES` (not `MANAGE_MESSAGES`),
and bots creating emoji, stickers or events need the `CREATE_*` permissions
(the `MANAGE_*` ones no longer cover creation). Discord can also compute
permissions server-side: Get Guild Member Permissions and Get Channel Member
Permissions (added 30 October 2026).

Channels the bot cannot view arrive obfuscated since 16 November 2026 (name
`___hidden___`, flag `1 << 17`): treat them as invisible, not as errors.

Replies to slash commands go through the interaction token, not the bot
token, and user-installed apps have no bot permissions at all. Ask only for
what you use; `ADMINISTRATOR` bypasses every channel
overwrite and turns a token leak into a takeover of the server.

## How Discord computes channel permissions

1. Guild owner: everything. Otherwise OR together the `@everyone` role and
   all the member's roles.
2. `ADMINISTRATOR` in that result: everything; overwrites do not apply.
3. Channel overwrite for `@everyone`: remove its `deny`, add its `allow`.
4. All **role** overwrites for the member's roles together: remove the
   combined `deny`, then add the combined `allow`, so an allow on any role
   beats a deny on another role, whatever the role positions.
5. The **member** overwrite last: its deny and allow win over everything.

Then the implicit rules:

- No `VIEW_CHANNEL`: every other permission in the channel is ignored.
- No `SEND_MESSAGES`: `MENTION_EVERYONE`, `SEND_TTS_MESSAGES`,
  `ATTACH_FILES` and `EMBED_LINKS` are ignored too.
- Voice and stage: no `CONNECT` implicitly denies the other voice permissions
  (except `SET_VOICE_CHANNEL_STATUS` for someone already connected).
- Threads inherit the parent channel, except that sending needs
  `SEND_MESSAGES_IN_THREADS` (the parent's SEND_MESSAGES, allowed or denied,
  does not matter). Private threads are visible only to their members and to
  those with `MANAGE_THREADS`.
- Timed-out members keep only `VIEW_CHANNEL` and `READ_MESSAGE_HISTORY`
  (owners and administrators are exempt).

Libraries do this for you (`channel.permissions_for(member)` in discord.py,
`channel.permissionsFor(member)` in discord.js): check before acting and
tell the user what is missing instead of failing silently.

## Role hierarchy

A bot can only act "downwards": assign or edit roles below its highest
role (and only grant permissions it has itself), reorder roles below it, and
kick, ban or change nicknames of members whose highest role is below its
highest role. Fix: move the bot's role up in Server Settings > Roles.

## 2FA-protected permissions

On servers with server-wide 2FA, Discord requires 2FA on the bot owner's
account for bots that have any of: KICK_MEMBERS, BAN_MEMBERS, ADMINISTRATOR,
MANAGE_CHANNELS, MANAGE_GUILD, MANAGE_MESSAGES, MANAGE_ROLES,
MANAGE_WEBHOOKS, MANAGE_GUILD_EXPRESSIONS, MANAGE_THREADS and
VIEW_CREATOR_MONETIZATION_ANALYTICS.

## Install links

```text
https://discord.com/oauth2/authorize?client_id=<APP_ID>&scope=bot+applications.commands&permissions=<INT>&integration_type=0
```

`integration_type=0` installs to a server (bot user plus commands);
`integration_type=1` installs to a user account (commands only, usable
anywhere the app's contexts allow; no bot permissions). The integer is the
permissions the bot role gets; admins can untick them, so handle missing
permissions at runtime.
