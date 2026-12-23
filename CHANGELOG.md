# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.1] - 2026-12-23

### Added
- A README inside the plugin folder: what it runs, reads and sends, example requests and help.

## [1.0.0] - 2026-12-07

### Added
- `discord-bots` Claude Code plugin with 6 skills: `bot-setup-gateway`,
  `interactions-commands`, `messages-components`, `permissions-roles`,
  `rate-limits-scale`, `policy-security`, checked against Discord's API docs
  as of 7 December 2026.
- `discord_message_check.py`: checks message payloads against content, embed,
  component, Components V2 and poll limits, warns about unintended pings, and
  splits long text without breaking code blocks.
- `discord_perms.py`: decodes and encodes permission bitfields, builds install
  links, and explains effective channel permissions with Discord's algorithm.
