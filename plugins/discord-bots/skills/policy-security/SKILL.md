---
name: policy-security
description: Keep a Discord bot within Discord's rules and safe to run - the Developer Policy and Developer Terms (use data only for the app's stated purpose, no scraping, no training AI models on message content without permission, no selling data, no unsolicited DMs, a privacy policy with a deletion route, deleting data on request, encrypting data at rest), self-bots (automating user accounts) being forbidden, bot token handling (environment variables, reset on leak, never in repos or chats, revoked after 30 days unused), webhook URLs as secrets, app verification and the App Directory, and Premium Apps monetization (SKUs, entitlements, premium buttons, eligibility, US/EU/UK payouts). Use when someone plans data storage, AI features, DMs, scraping, monetization or verification for a Discord app, asks about self-bots, or leaks a token.
---

# Policy and security

Discord can remove an app, revoke its token or terminate the developer's
account. The rules most often broken are about data (storing or using
messages beyond what the app needs) and automation of user accounts.
Policy notes are general information, not legal advice. Facts checked
7 December 2026 against the Discord Developer Policy and Developer Terms
(both effective 8 July 2024) and the API docs; sources in `reference.md`.

## Never build these

- **Self-bots**: automating a normal user account (user tokens, "selfbot"
  libraries) is forbidden and can get the account terminated. Use a bot
  account or a user-installable app.
- **Scrapers**: mining or scraping data available through Discord.
- **Unsolicited DMs**, ads or marketing messages, fake engagement or
  activity to keep a server "alive".
- Anything that asks users for their password or token, or acts for a user or
  server without their explicit permission.

## Data rules (Developer Policy and Terms)

- Use API data only for the functionality you describe (and Discord approved
  in review). Improvements may use aggregated or de-identified data only.
- **Do not train AI or ML models, including LLMs, on message content**
  without Discord's express permission. Sending a message to an LLM to answer
  a user's command is processing, not training: keep it to what the feature
  needs, do not retain it longer, and say so in your privacy policy.
- Do not sell, license or share API data with data brokers or ad networks,
  profile users, or try to re-identify anonymised data. Nothing about users
  under 13 or sensitive data (health, finances).
- Publish a **privacy policy** (linked in the portal and the app) that says
  what you collect, why, who receives it, and how users ask for deletion.
- **Delete data promptly** when it is no longer needed, when a user or
  Discord asks, or when you stop running the app. Encrypt stored data and
  report security incidents to Discord.
- After App Review, material changes in what the app does need another
  review. Paid features in supported regions must also be purchasable through
  Premium Apps, at a price no higher than elsewhere.

## Tokens and secrets

- The bot token is full control of the bot. Keep it in an environment
  variable or secret manager; never in source, a public repo, a screenshot,
  a support ticket or a chat with an assistant. The Developer Terms forbid
  embedding credentials in open-source projects.
- Leaked? Reset it on the Bot page ("Reset Token"), which ends sessions using
  the old one, then check what was done with it (messages, roles, webhooks).
- The Developer Terms (section 9) let Discord revoke credentials that go
  unused for 30 days or more. Over 1000 identifies in a day resets the token
  (`bot-setup-gateway`).
- A **webhook URL is a credential**: anyone with it can post as that webhook.
  Delete and recreate it if exposed.
- HTTP interactions endpoints must verify Ed25519 signatures and reject bad
  ones with 401 (`interactions-commands`).
- Give the bot the minimum permissions; never `ADMINISTRATOR` by default
  (`permissions-roles`).
- Any text from users or an LLM can contain `@everyone`: send
  `allowed_mentions` with an empty `parse` list (`messages-components`).

## Verification and the App Directory

- Past 100 servers an app needs App Verification: the team owner verifies
  their identity (through Stripe), and may need to re-verify later.
- Privileged-intent review is separate (since June 2026: at 10,000 users,
  re-applied yearly; `bot-setup-gateway`).
- The App Directory requires verification, an install link (not "None"),
  public terms of service and privacy policy, no adult, violent, regulated
  goods or gambling content, and no age-restricted commands.

## Monetization (Premium Apps)

- Products are SKUs: durable (2) and consumable (3) one-time purchases, and
  subscriptions (5) per user or per server. Purchases become entitlements;
  listen for `ENTITLEMENT_CREATE` / `_UPDATE` / `_DELETE` and check
  entitlements on the interaction before unlocking a feature.
- Show an upsell with a **premium button** (style 6 with `sku_id`); the
  PREMIUM_REQUIRED response type is deprecated. Create test entitlements
  with `POST /applications/{id}/entitlements` while developing, and consume
  consumables with `POST .../entitlements/{id}/consume`.
- Eligibility: a verified app owned by a team, team owner 18+, verified email
  and 2FA, slash commands (or approved message content), links to terms and
  privacy policy, payouts set up through Stripe (paid after the first
  US$100), and a team owner in the US, EU or UK.
