# Password Sign-In Lockout Design

Date: 2026-12-22. Status: draft for operator approval. Size: small change.

## Intent

`app.adrie.ai.id` is public behind Cloudflare since 2026-12-22, and the Caddy basic-auth gate in front
of it was removed at the operator's request. The only lock left is the env username and password sign-in
(`POST /api/v1/auth/password`). Today a wrong guess waits 1 second (`FAILED_PASSWORD_DELAY`), but parallel
guesses do not queue, nothing is counted and nothing locks; `auth.py` itself says a lockout must come
before the route is exposed. This change adds that lockout.

## Goals

- Guesses queue: at most about one wrong guess per second from the whole internet.
- One address that fails 5 times within 15 minutes is refused for 15 minutes.
- 50 failures within 1 hour, from any addresses, close password sign-in for 1 hour (operator chose the
  safest option on 2026-12-22, accepting that an attacker can trigger it; existing sessions keep working
  and an api restart reopens it).
- A refused address or a closed sign-in is refused before the password is compared, so a correct password
  from a locked address still fails and the answer reveals nothing about the guess.
- A warning at start when password sign-in is on, the site origin is https and the password is shorter
  than 16 characters.

## Non-goals

- Counts that survive an api restart or span several api processes (the api runs one uvicorn process).
- Cloudflare rate-limiting rules or SSL settings (the operator's dashboard).
- Replacing the env password with emailed codes or a provider (the route still calls itself
  "for development only"; a later decision).
- Locking email-code or provider sign-in, which already have their own limits.

## Anti-goals

- Never say which half (username or password) was wrong.
- Never let one address lock other addresses out; only the global close does that.
- Never trust a client-supplied address header outside the Cloudflare path.

## Approaches

1. **In-memory guard in the api process** (chosen). A small guard object with an injectable clock holds a
   lock, per-address failure times and global failure times. No migration. Counts reset on restart.
2. Postgres-backed counts. Same rules, survives restarts and many processes; needs a table and a
   migration, about three times the code. Not needed while the api is one process.
3. Cloudflare rate limiting only. No code, but the free rule is coarse and does not stop guesses spread
   over many addresses. Kept as an extra layer the operator may add.

## Design

- **Address.** `CF-Connecting-IP`, parsed with `ipaddress`; absent or invalid falls back to one shared
  key. Cloudflare always overwrites this header, and since 2026-12-22 only Cloudflare can reach the VPS
  (Caddy `@outside` plus the host firewall). On the local stack the header is absent, so every attempt
  shares one key.
- **Order in the route.** Same-site check and `not_configured` as today, then: if the sign-in is closed,
  answer 429 `sign_in_paused`; if the address is locked, answer 429 `password_locked` (not `too_many_attempts`, which the emailed-code page already uses with other copy). Only then take the
  guard's lock, compare in constant time, and on failure record it and sleep `FAILED_PASSWORD_DELAY` while
  still holding the lock, so parallel guesses wait in line. On success clear that address's failures
  (not the global count).
- **Windows.** Per address: 5 failures in 15 minutes locks it for 15 minutes from the fifth. Global: 50
  failures in 1 hour closes for 1 hour from the fiftieth. Old failure times are pruned on every record,
  and the per-address map is capped (oldest dropped) so a flood of addresses cannot grow memory.
- **Logs.** Warning when an address is locked (with the address) and when the sign-in closes; the existing
  "password sign-in refused" warning stays.
- **Start-up warning.** Next to the existing "for development only" warning in `create_app`: password
  shorter than 16 characters on an https origin.
- **Dashboard.** `LoginPage` accepts the two new codes, with English and Indonesian text: "Too many
  attempts. Try again in 15 minutes." and "Sign-in is paused for an hour after too many failed attempts."

## Left to the builder

- Module and class names (for example `auth/password_guard.py`), and how the guard reaches the route
  (`app.state`).
- Exact test layout: guard unit tests on a fake clock, route tests for queueing, the address lock, the
  global close, a correct password refused while locked, a missing or invalid header, and the dashboard
  messages.
