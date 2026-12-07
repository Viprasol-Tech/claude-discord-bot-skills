# Sources (Discord developer docs, checked 7 December 2026)

- Permissions (bitwise flags, 2FA marks, hierarchy, overwrite algorithm, implicit permissions, threads, timed-out members): https://docs.discord.com/developers/topics/permissions
- OAuth2 (install links, scopes, two-factor requirement, integration types): https://docs.discord.com/developers/topics/oauth2
- Application installation contexts (guild vs user install): https://docs.discord.com/developers/resources/application#installation-context
- JSON error codes (50001, 50013): https://docs.discord.com/developers/topics/opcodes-and-status-codes#json
- Docs source repository: https://github.com/discord/discord-api-docs (`developers/topics/permissions.mdx`)

The calculator's flag list was compared bit by bit with the permissions table in
that repository (52 flags; bit 47 is unused).
