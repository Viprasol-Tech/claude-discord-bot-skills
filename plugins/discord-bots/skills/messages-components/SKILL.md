---
name: messages-components
description: Send Discord messages that the API accepts and that look right - content (2000 characters), embeds (10 per message, 6000 characters in total; title 256, description 4096, 25 fields of 256/1024, footer 2048, author 256), allowed_mentions so a bot never pings @everyone by accident, splitting long text without breaking code blocks, legacy components (5 action rows of 5 buttons or 1 select; custom_id 1-100 and unique; button styles and link/premium rules; select options 25 of 100 characters), Components V2 with the IS_COMPONENTS_V2 flag (sections, text displays up to 4000 characters, containers, media galleries, separators, files; 40 components; no content or embeds), modals, and polls (question 300, 10 answers of 55, up to 32 days). Includes a tested payload checker and splitter. Use when someone builds embeds, buttons, menus, Components V2 layouts or polls, or gets 400 "Invalid Form Body" errors.
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/discord_message_check.py *)
---

# Messages, embeds and components

Discord answers an oversize or malformed message with `400 Invalid Form Body`
and a nested error object. Checking the payload before sending saves a round
trip and, at scale, protects you from the invalid-request limit
(`rate-limits-scale`). Facts checked 7 December 2026 against Discord's
message, component and poll docs; sources in `reference.md`.

## Tool

```bash
python ${CLAUDE_SKILL_DIR}/scripts/discord_message_check.py check payload.json
python ${CLAUDE_SKILL_DIR}/scripts/discord_message_check.py split long_report.txt --limit 2000
```

`check` takes the JSON body you send to Create Message (or an interaction
response's `data`). `split` breaks long text on line boundaries and closes and
reopens ``` code blocks across messages.

## Limits

| Part | Limit |
|---|---|
| `content` | 2000 characters |
| Embeds | 10 per message; 6000 characters across all titles, descriptions, field names and values, footers and authors |
| Embed title / description | 256 / 4096 |
| Embed fields | 25; name 256, value 1024 (both required) |
| Footer text / author name | 2048 / 256 |
| Stickers | 3 |
| Legacy components | 5 action rows; each 5 buttons **or** 1 select menu |
| `custom_id` | 1-100 characters, unique within the message |
| Button label | 80 characters |
| Select menu | 25 options; label, value, description 100 each; min/max values 0-25 |
| Components V2 | 40 components in total; text displays 4000 characters in total |
| Poll | question 300, 1-10 answers of 55, duration up to 768 hours (32 days), default 24 |

Embed limits count trimmed text. Files: 20 MiB per file by default (raised
from 10 MiB on 3 September 2026; more with the user's Nitro or server
boosts; interactions report the real cap in `attachment_size_limit`), and a
request is at most 25 MiB. Link-button URLs are up to 512 characters.

## Mentions: never ping by accident

Any `@everyone`, `@here`, `<@id>` or `<@&id>` in content or text displays
pings unless `allowed_mentions` says otherwise. When text comes from users,
an API, or an LLM, send:

```json
"allowed_mentions": {"parse": []}
```

and add explicit `users` / `roles` lists only for the pings you mean.
Defaults differ: normal messages parse users, roles and everyone, while
interaction responses and webhooks parse only users. Pinging a role also
needs the role to be mentionable or the bot to have MENTION_EVERYONE.
discord.py: `allowed_mentions=discord.AllowedMentions.none()`
(or set it on the client); discord.js: `allowedMentions: { parse: [] }`.

## Buttons and selects (legacy layout)

```json
{"content": "Order #1042 filled",
 "allowed_mentions": {"parse": []},
 "components": [{"type": 1, "components": [
   {"type": 2, "style": 4, "label": "Close position", "custom_id": "close:1042"},
   {"type": 2, "style": 5, "label": "Chart", "url": "https://example.com/chart/1042"}]}]}
```

- Styles 1-4 (primary, secondary, success, danger) need a `custom_id` and no
  `url`. Style 5 (link) needs a `url` and no `custom_id`; it sends no
  interaction. Style 6 (premium) needs only `sku_id`.
- Put state in the `custom_id` (`close:1042`), never trust it blindly
  (anyone who sees the button can press it): re-check permissions and
  ownership when the interaction arrives.
- Component interactions have the same 3-second deadline as commands
  (`interactions-commands`); use `DEFERRED_UPDATE_MESSAGE` (type 6) when the
  work is slow.

## Components V2

Set `flags: 32768` (`1 << 15`, IS_COMPONENTS_V2). The message is then built
only from components: Text Display (10), Section (9, one to three text
displays plus a thumbnail or button accessory), Thumbnail (11), Media Gallery
(12, 1-10 items), File (13), Separator (14) and Container (17), plus action
rows. In V2 messages `content`, `embeds`, `poll` and `sticker_ids` are
rejected, attachments only show when referenced by a component, and once a
message has the flag it cannot be removed by editing.

```json
{"flags": 32768, "allowed_mentions": {"parse": []},
 "components": [{"type": 17, "accent_color": 3066993, "components": [
   {"type": 10, "content": "## BTC/USDT long filled\nEntry 97,250 · size 0.05"},
   {"type": 14},
   {"type": 9, "components": [{"type": 10, "content": "Stop 95,800 · target 101,000"}],
    "accessory": {"type": 2, "style": 4, "label": "Close", "custom_id": "close:1042"}}]}]}
```

## Modals

Open with interaction response type 9 (MODAL): a `custom_id` (1-100), a
title (up to 45 characters) and 1-5 components. Wrap each input in a Label
(type 18: label up to 45, description up to 100); Action Row + Text Input in
modals is deprecated. Inputs: Text Input (up to 4000 characters), selects,
File Upload (0-10 files), Radio Group, Checkbox Group and Checkbox. The modal is
the initial response to the interaction, so you cannot defer first and show
a modal afterwards, and a modal submission cannot answer with another modal.

## Formatting reminders

- Timestamps that render in each reader's time zone: `<t:1765100000:R>`
  (styles t, T, d, D, f, F, s, S, and R for relative time such as "in 2 hours").
- Mentions: `<@user_id>`, `<@&role_id>`, `<#channel_id>`, slash command
  mention `</name:command_id>`.
- Ephemeral replies (flag 64) exist only for interaction responses, not
  for normal channel messages.
