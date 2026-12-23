<div align="center">

<img src=".github/social-preview.png" alt="Claude Discord Bot Skills: Discord bots that answer in time, stay in limits and never leak a token." width="100%">

# Claude Discord Bot Skills: discord.js, discord.py and the API

Claude Code skills for Discord bots and apps, current to December 2026.

**Gateway and intents · slash commands and interactions · embeds and Components V2 · permissions · rate limits · developer policy**<br>
Privileged intents moved to a 10,000-user review, channels the bot can't see are now hidden, and interactions still give you 3 seconds. Your bot needs to know.

[![Stars](https://img.shields.io/github/stars/Viprasol-Tech/claude-discord-bot-skills?style=for-the-badge&logo=github&color=d9ae58)](https://github.com/Viprasol-Tech/claude-discord-bot-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-25342f?style=for-the-badge)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude_Code-skills_%2B_plugin-d97757?style=for-the-badge)](https://code.claude.com/docs/en/skills)
[![Skills](https://img.shields.io/badge/skills-6-765820?style=for-the-badge)](#-whats-inside)
[![CI](https://img.shields.io/github/actions/workflow/status/Viprasol-Tech/claude-discord-bot-skills/ci.yml?branch=main&style=for-the-badge&label=tests)](https://github.com/Viprasol-Tech/claude-discord-bot-skills/actions/workflows/ci.yml)

[Quick start](#-quick-start) · [What's inside](#-whats-inside) · [Examples](#-just-ask) · [Scripts](#-bundled-scripts) · [Questions](#-questions-people-ask) · [Changelog](CHANGELOG.md)

</div>

---

## 💬 Just ask

Install once, then talk to Claude Code normally. The right skill loads by itself.

```text
> Build a discord.py bot with a /signal command that posts an embed with buttons.
> My bot says "The application did not respond". Fix the handler.
> Why can't my bot post in this thread? Here are the roles and overwrites.
> Move my bot to an HTTP interactions endpoint on FastAPI with signature checks.
> We just passed 10,000 users. What happens to our privileged intents?
> Add a premium tier with Discord's Premium Apps.
```

## 📦 What's inside

| Skill | What it does |
| --- | --- |
| 🔌 **`bot-setup-gateway`** | API v10, tokens and installs (server and user), the **gateway lifecycle**, **intents and the June 2026 privileged-intent rule**, sharding, **channel obfuscation**, current library versions. |
| ⚡ **`interactions-commands`** | Slash and context-menu commands, limits, registration (PUT overwrites everything), contexts for user-installable apps, the **3-second deadline and deferral**, **Ed25519-verified HTTP endpoints**. |
| 🧱 **`messages-components`** | Content, **embed limits**, `allowed_mentions`, buttons and selects, **Components V2**, modals, polls, files. Ships a **payload checker and splitter**. |
| 🛡️ **`permissions-roles`** | The **permission bitfield**, how overwrites combine, implicit denials, threads, timeouts, role hierarchy, 2FA, install links. Ships a **permissions calculator**. |
| 🚦 **`rate-limits-scale`** | Buckets and headers, 429 handling, the **global limit**, the **10,000-invalid-requests ban**, gateway limits, patterns for scale. |
| 📜 **`policy-security`** | Developer Policy and Terms (data, **AI training**, DMs, deletion), **no self-bots**, token and webhook secrets, verification, **Premium Apps** monetization. |

Facts come from Discord's official API documentation (the discord-api-docs
repository, checked 7 December 2026), the Developer Policy and Terms, and the
library registries, and are linked in every skill's `reference.md`. Not legal
advice.

## ⚡ Quick start

**Option A: Claude Code plugin (recommended)**

```bash
claude plugin marketplace add Viprasol-Tech/claude-discord-bot-skills
claude plugin install discord-bots@claude-discord-bot-skills
```

Skills are then available as `/discord-bots:<skill>` and load automatically
when your request matches.

Want every Viprasol plugin? Add the [Viprasol marketplace](https://github.com/Viprasol-Tech/claude-plugins) once:
`claude plugin marketplace add Viprasol-Tech/claude-plugins`, then
`claude plugin install <plugin>@viprasol`.

**Option B: the open `skills` installer** ([skills.sh](https://skills.sh), needs Node.js)

```bash
npx skills add Viprasol-Tech/claude-discord-bot-skills --agent claude-code
```

Choose all skills when it asks: some of them share a script.

**Option C: installer** (copies the skills to `~/.claude/skills`, replacing
any existing skills with the same names)

```bash
git clone https://github.com/Viprasol-Tech/claude-discord-bot-skills
cd claude-discord-bot-skills
bash install.sh                                        # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1   # Windows
```

The scripts need only Python 3.10+, make no network calls and never need a bot token.

## 🧰 Bundled scripts

**`discord_message_check.py`** - catch `400 Invalid Form Body` before Discord does. Given this payload:

```json
{
  "content": "@everyone New signal: BTC/USDT long",
  "embeds": [
    {
      "title": "BTC/USDT long",
      "description": "Entry 97,250 · stop 95,800 · target 101,000",
      "fields": [
        {
          "name": "Risk",
          "value": "1%"
        },
        {
          "name": "Notes",
          "value": ""
        }
      ]
    }
  ],
  "components": [
    {
      "type": 1,
      "components": [
        {
          "type": 2,
          "style": 1,
          "label": "Copy trade",
          "custom_id": "copy:1042"
        },
        {
          "type": 2,
          "style": 5,
          "label": "Chart",
          "url": "https://example.com/chart/1042",
          "custom_id": "chart"
        },
        {
          "type": 2,
          "style": 2,
          "label": "Mute",
          "custom_id": "copy:1042"
        }
      ]
    }
  ]
}
```

```text
$ python discord_message_check.py check signal.json
ERROR embed 0 field 1: value is required and cannot be blank
ERROR link button (style 5) needs url and cannot have a custom_id
ERROR custom_id 'copy:1042' is used twice in one message
WARN  the text contains @everyone/@here or user/role mentions and no allowed_mentions: they will ping (send allowed_mentions {"parse": []} unless pinging is intended)
3 error(s), 1 warning(s)
```

**`discord_perms.py`** - explain why the bot can't post. The member can view and send in
the server, but a role overwrite denies Send Messages and the channel is a thread:

```text
$ python discord_perms.py explain state.json --need send_messages embed_links
note: channel overwrites changed the guild permissions
note: no SEND_MESSAGES, so these are implicitly denied: EMBED_LINKS
effective: VIEW_CHANNEL, READ_MESSAGE_HISTORY
MISSING: SEND_MESSAGES, EMBED_LINKS
```

It also decodes and encodes permission integers and builds install links with only the
permissions you need:

```text
$ python discord_perms.py invite --client-id 157730590492196864 view_channel send_messages send_messages_in_threads embed_links read_message_history
https://discord.com/oauth2/authorize?client_id=157730590492196864&scope=bot+applications.commands&permissions=274877991936&integration_type=0
```

## ❓ Questions people ask

### Why does my Discord bot disconnect with close code 4014?

Close code 4014 (`DisallowedIntents`) means a privileged intent is not both switched on in the portal and requested in code. Enable it under Bot > Privileged Gateway Intents and request it in code. An invalid intent bit closes with 4013 instead. Do not reconnect until you fix the cause.
[More on this](plugins/discord-bots/skills/bot-setup-gateway/SKILL.md)

### Why does Discord show "The application did not respond" for my slash command?

Discord requires an initial response to an interaction within 3 seconds. Otherwise it shows that message and the token dies. For slow work, send a deferred reply (callback type 5, which shows thinking) and follow up later. After a response, the token stays valid for 15 minutes for followups and edits.
[More on this](plugins/discord-bots/skills/interactions-commands/SKILL.md)

### What changed for Discord privileged intents in June 2026?

Since 10 June 2026, Discord privileged intents are free to toggle until the app reaches 10,000 unique users. Past that, Discord notifies you, you must apply within 90 days and re-apply every year. Intent review is now separate from App Verification, though older pages still mention 100 servers.
[More on this](plugins/discord-bots/skills/bot-setup-gateway/SKILL.md)

### What gets a Discord bot's IP banned by Cloudflare for invalid requests?

Discord applies a temporary Cloudflare ban after 10,000 responses with 401, 403 or 429 per 10 minutes per IP. Most bans come from error storms, such as a retry loop on 403 or 401. The ban covers the whole IP, so every bot on that server is affected. Discord does not publish how long it lasts.
[More on this](plugins/discord-bots/skills/rate-limits-scale/SKILL.md)

Answers come from the linked skills, checked in November and December 2026. Rules, fees and limits change, so confirm one before you rely on it.

## 🗂️ Repository layout

```text
.claude-plugin/marketplace.json          marketplace manifest
plugins/discord-bots/
  .claude-plugin/plugin.json             plugin manifest
  skills/<skill>/SKILL.md                one folder per skill
  skills/<skill>/reference.md            sources
  skills/messages-components/scripts/discord_message_check.py
  skills/permissions-roles/scripts/discord_perms.py
tests/validate_repo.py                   CI: manifests, frontmatter, links, scripts
```

## ⚠️ Disclaimer

Follow Discord's Developer Policy and Terms: no self-bots, no scraping, no
training AI on message content without permission, delete data on request.
Limits and rules change: check Discord's docs before relying on a number.
Viprasol Tech is not affiliated with Discord.

## 🤝 Contributing

Corrections that link Discord's developer docs are the most valuable
contribution: the API changes every month. See
[CONTRIBUTING.md](CONTRIBUTING.md) and run `python tests/validate_repo.py`
before opening a PR. More free Claude Code packs from Viprasol:
[claude-image-editing-skills](https://github.com/Viprasol-Tech/claude-image-editing-skills) ·
[claude-youtube-analytics-skills](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills) ·
[claude-mt5-skills](https://github.com/Viprasol-Tech/claude-mt5-skills) ·
[claude-trading-risk-skills](https://github.com/Viprasol-Tech/claude-trading-risk-skills) ·
[claude-execution-tca-skills](https://github.com/Viprasol-Tech/claude-execution-tca-skills) ·
[claude-telegram-bot-skills](https://github.com/Viprasol-Tech/claude-telegram-bot-skills) ·
[claude-whatsapp-business-skills](https://github.com/Viprasol-Tech/claude-whatsapp-business-skills) ·
[claude-voice-agent-skills](https://github.com/Viprasol-Tech/claude-voice-agent-skills) ·
[claude-crypto-bot-skills](https://github.com/Viprasol-Tech/claude-crypto-bot-skills) ·
[claude-freqtrade-skills](https://github.com/Viprasol-Tech/claude-freqtrade-skills) ·
[claude-trading-skills](https://github.com/Viprasol-Tech/claude-trading-skills) ·
[claude-tradingview-automation-skills](https://github.com/Viprasol-Tech/claude-tradingview-automation-skills) ·
[claude-ai-trading-agent-skills](https://github.com/Viprasol-Tech/claude-ai-trading-agent-skills) ·
[claude-backtesting-skills](https://github.com/Viprasol-Tech/claude-backtesting-skills) ·
[claude-broker-api-skills](https://github.com/Viprasol-Tech/claude-broker-api-skills) ·
[claude-prediction-market-skills](https://github.com/Viprasol-Tech/claude-prediction-market-skills) ·
[claude-options-trading-skills](https://github.com/Viprasol-Tech/claude-options-trading-skills) ·
[claude-prop-firm-skills](https://github.com/Viprasol-Tech/claude-prop-firm-skills) ·
[claude-market-data-skills](https://github.com/Viprasol-Tech/claude-market-data-skills) ·
[claude-ml-trading-skills](https://github.com/Viprasol-Tech/claude-ml-trading-skills) ·
[claude-fintech-skills](https://github.com/Viprasol-Tech/claude-fintech-skills) ·
[claude-india-stack-skills](https://github.com/Viprasol-Tech/claude-india-stack-skills) ·
[claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills) ·
[claude-audio-editing-skills](https://github.com/Viprasol-Tech/claude-audio-editing-skills).

## 📬 Contact — Viprasol Tech Private Limited

Need a Discord bot, a trading-signal bot or a community integration built? We build them.

- 🌐 Website: [viprasol.com](https://viprasol.com)
- ✉️ Email: [support@viprasol.com](mailto:support@viprasol.com)
- 💬 Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) · 📱 WhatsApp: +91 96336 52112
- 🐙 GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) · 💼 [LinkedIn](https://www.linkedin.com/in/viprasol/) · 𝕏 [@viprasol](https://twitter.com/viprasol)

## License

[MIT](LICENSE) © 2026 Viprasol Tech Private Limited
