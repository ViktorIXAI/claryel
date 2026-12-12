# Support Chat + Telegram Support — deploy rules (CLARYEL shops)

Version 1 · 2026-12-12 · owner: Viktor Khudiakov · enforced by the CLARYEL Hermes coordinator (brain-opus).
Public, sanitized summary. The internal runbook with hosts, paths and service names lives in the private CLARYEL git (`claryel-microstores`,
`docs/rules/SUPPORT_CHAT_AND_TELEGRAM_DEPLOY_RULES.md`) and in the Hermes skill `shop-support-chat-deploy`. No secrets, hostnames or IPs here.

## Incident (2026-12-12)
A signed-in customer on a shop site saw "Support chat is connecting" and "Your personal Telegram link is being prepared".
The live support client had been deployed correctly; a later deploy was built from an outdated source tree that still contained the
placeholder handlers (always HTTP 503) and silently replaced it. Backend, tunnel, bots and environment variables were healthy throughout.
Fix: the live client was moved into the source, redeployed, and a mandatory live gate was introduced.

## Architecture (abstract)
- Shop site (Cloudflare Pages/Workers): `/api/support/chat` and `/api/support/telegram-link`. Guests get 401 before any backend call (0 LLM tokens).
- Signed-in requests are HMAC-signed per store and sent through a Cloudflare Tunnel protected by Cloudflare Access service auth, path-restricted to the chat routes.
- Support backend (one active node): web chat + one Telegram long-polling bot per store, unified per-customer history (web + Telegram), output guard against brand/infrastructure leaks.
- Telegram deep link: `https://t.me/<StoreBot>?start=<signed one-time token>` (HMAC, 15-minute expiry, store-bound). Unlinked Telegram chats get a static sign-in text (0 LLM tokens).

## Iron rules
1. No production deploy of a site with the Support widget without the gate: a pre-deploy check that refuses placeholder builds, and a post-deploy live smoke test
   (guest 401 on both routes; signed-in Telegram link = real `t.me/<StoreBot>?start=…`; signed-in chat HTTP 200 with a real branded answer in English and Russian; zero brand/infrastructure leaks; homepage 200).
   FAIL = immediate rollback to the previous deployment and escalation.
2. Build only from committed source. A hand-patched build output is never the source of truth.
3. Placeholder texts are allowed only while a store is genuinely not wired; production stores must have all support environment variables set before the widget goes live (env changes apply only to the next deployment).
4. Guests consume 0 LLM tokens on web and Telegram.
5. Customers never see internal names (company infrastructure, agent framework, ticketing, CDN, model vendors) or other shops.
6. Exactly one poller per Telegram bot token. Moving bots = stop the old node first, then start the new one, then verify no 409 conflicts.
7. Secrets are never printed, committed or pasted. Per-store secrets differ; site and backend values must match.
8. Infrastructure changes (tunnels, moving the backend/bots, new access tokens, new bots) are decided by the coordinator and approved by Viktor.

## Adding a store (e.g. Wave 2 bots #6–#10) without breaking the others
1. Create the store bot; store the token only in the backend secret store; delete any webhook; never reuse a token.
2. Generate the store's link-signing and web-chat HMAC secrets (unique per store) on the backend; restart the backend; confirm the new poller is active and logs are clean.
3. Set the store site's support environment variables (names only in logs).
4. Port the live support client into the store's source and commit it.
5. Pre-deploy gate -> deploy -> create the store's QA test customer session (kept only in the secret store) -> post-deploy gate PASS -> announce.
6. Re-run the gate for all wired stores to prove nothing else regressed.
