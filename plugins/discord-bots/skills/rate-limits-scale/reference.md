# Sources (Discord developer docs, checked 7 December 2026)

- Rate limits (headers, 429 body, scopes, global 50/s, interaction endpoints exempt, invalid request limit, webhooks returning 404): https://docs.discord.com/developers/topics/rate-limits
- Gateway (send limit 120 per 60 s, identify and max_concurrency, 1000 identifies per day, sharding, tracking state): https://docs.discord.com/developers/events/gateway
- Gateway events (Request Guild Members, RATE_LIMITED dispatch): https://docs.discord.com/developers/events/gateway-events
- You might not need a privileged intent (single-member lookups): https://docs.discord.com/developers/gateway/you-might-not-need-a-privileged-intent
- Bulk delete messages: https://docs.discord.com/developers/resources/message#bulk-delete-messages
- Change log (request-all-members limit enforced 1 Oct 2025): https://docs.discord.com/developers/change-log

Limits for channel renames, presence updates and webhook execution are not
documented; numbers seen in older guides are deliberately left out.
