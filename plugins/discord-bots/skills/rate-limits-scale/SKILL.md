---
name: rate-limits-scale
description: Keep a Discord bot inside the rate limits and running at scale - per-route buckets and the X-RateLimit-* headers (Limit, Remaining, Reset, Reset-After, Bucket, Scope, Global), the 429 body and retry_after, the global limit of 50 requests per second (interaction endpoints exempt), the invalid-request limit of 10,000 401/403/429 responses per 10 minutes per IP that triggers a temporary Cloudflare ban, gateway limits (120 sends per minute, identify buckets, request-all-members once per 30 s per guild, 1000 identifies a day), never retrying dead webhooks, caching instead of polling, broadcasts and bulk role changes. Use when a bot gets 429s, temporary Cloudflare bans, "You are being rate limited", slow mass DMs or role updates, or grows to many servers.
---

# Rate limits and scale

Discord limits per route, per bot globally, and per IP for failed requests.
The limits change, so the docs say **do not hard-code them: read the
headers**. Most bans come from error storms (a retry loop on 403 or 401),
not from traffic. Facts checked 7 December 2026 against Discord's rate-limit
and gateway docs; sources in `reference.md`.

## The numbers that matter

| Limit | Value |
|---|---|
| Global | 50 requests per second per bot (per IP without auth); interaction endpoints are exempt |
| Invalid requests | 10,000 responses with 401, 403 or 429 per 10 minutes per IP, then a temporary Cloudflare ban; 429s with `X-RateLimit-Scope: shared` do not count |
| Per route | from the headers; buckets are per route, method and top-level resource (channel, guild, webhook) |
| Gateway sends | 120 events per connection per 60 s; going over disconnects you |
| Identify | `max_concurrency` per 5 s; 1000 per 24 h (more resets the token) |
| Request all guild members (op 8) | once per guild per 30 s |

Discord does not document limits for channel renames, presence updates or
webhook execution: rely on the headers and on 429 handling.

## Reading the headers

```text
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 0
X-RateLimit-Reset-After: 1.2
X-RateLimit-Bucket: abcd1234
```

When `Remaining` is 0, wait `Reset-After` seconds before using that bucket
again. A 429 carries `Retry-After` and a JSON body with `retry_after`
(seconds, float) and `global`; `X-RateLimit-Scope` is `user`, `global` or
`shared` (a busy resource, not your fault). Wait exactly that long, then
retry once; never retry in a tight loop.

discord.py and discord.js already queue requests per bucket and honour 429s.
Problems start when code bypasses them (raw `requests`/`fetch` calls, several
processes sharing one token without a shared limiter), or retries errors
the library surfaces.

## Avoid invalid requests

- **401**: stop all requests when the token is invalid (reset it; do not loop).
- **403**: check permissions before acting (`permissions-roles`); cache
  "cannot post here" per channel instead of retrying every message.
- **404 on a webhook**: it was deleted; drop it, never retry it.
- **429**: wait as told. Log your 4xx rate; past about 16 per second for 10
  minutes you are at the ban line.

## Patterns for scale

- **Cache gateway state** (guilds, channels, roles from READY, GUILD_CREATE
  and update events) instead of fetching it repeatedly; `MESSAGE_CREATE`
  already carries the author's member object.
- **Prefer single lookups** (`Get Guild Member`, `Search Guild Members`) to
  downloading member lists, which also avoids needing the privileged
  GUILD_MEMBERS intent.
- **Broadcasts**: post to a channel (or use an announcement channel) rather
  than DMing every member. Unsolicited DMs are also against the Developer
  Policy (`policy-security`).
- **Bulk role changes**: queue them and let the library pace them; spread
  across time instead of firing thousands at once.
- **Bulk delete**: one call for 2-100 messages younger than 2 weeks
  (`MANAGE_MESSAGES`), not a delete per message.
- **Several processes, one token**: share a rate-limit store (for example a
  Redis-backed REST proxy) or the global limit is exceeded without any single
  process noticing.
- **Sharding** past 2500 guilds and identify pacing: `bot-setup-gateway`.

## When you are banned

The restriction is temporary (Discord does not publish how long) and
applies to the whole IP, so every bot on that server is affected. Stop all
traffic from that IP, find the error loop in your logs,
and fix it before restarting. If normal operation of a very large bot needs
more than 50 requests per second, ask Discord via https://dis.gd/rate-limit.
