# Contributing

Thanks for helping people build Discord bots that keep working and stay within the rules. Fixes, new skills,
better checklists and corrections are all welcome.

## Ways to help

- **Fix a fact.** Discord changes its API often; link the Discord developer docs
  (or the discord-api-docs repository) for every fact. If a limit, flag or rule is out of date, open a PR with
  a link to the official source.
- **Improve a skill.** Each skill is a folder in `plugins/discord-bots/skills/`
  with a `SKILL.md` (YAML frontmatter `name` + `description`, then instructions).
- **Add a skill.** Same layout. Keep `SKILL.md` under 500 lines; put long
  reference material in a separate file linked from it.
- **Improve the scripts** in `messages-components/scripts` and `permissions-roles/scripts`.
  They must stay standard-library only, make no network calls, and keep `--self-test` passing.

## Before you open a PR

```bash
python tests/validate_repo.py
python plugins/discord-bots/skills/messages-components/scripts/discord_message_check.py --self-test
python plugins/discord-bots/skills/permissions-roles/scripts/discord_perms.py --self-test
```

Bot code must run as written against a test server (say so if an example was not run); never include bot
tokens, client secrets, webhook URLs or anyone's data.

## Ground rules

- Accuracy over volume: cite the Discord developer docs for platform facts.
- Policy notes are general information, not legal advice.
- No self-bots or anything that automates a user account.
