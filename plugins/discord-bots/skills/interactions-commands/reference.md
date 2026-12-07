# Sources (Discord developer docs, checked 7 December 2026)

- Application commands (types, limits, naming regex, registration, bulk overwrite, contexts, default_member_permissions, age-restricted commands, autocomplete): https://docs.discord.com/developers/interactions/application-commands
- Receiving and responding (3-second deadline, 15-minute token, callback types, deferral, followups, user-install followup limit, app_permissions): https://docs.discord.com/developers/interactions/receiving-and-responding
- Interactions overview (endpoint URL, PING, Ed25519 verification, removal on failed checks): https://docs.discord.com/developers/interactions/overview
- Rate limits (interaction endpoints and the global limit): https://docs.discord.com/developers/topics/rate-limits
- discord.py app commands (CommandTree.sync, copy_global_to): https://discordpy.readthedocs.io/en/stable/interactions/api.html
- discord.js deploying commands: https://discordjs.guide/legacy/app-creation/deploying-commands
- Change log (context-menu limit 5 -> 15, PREMIUM_REQUIRED deprecated): https://docs.discord.com/developers/change-log

Discord's docs no longer state a propagation delay for global commands, so
none is given here; test with guild commands.
