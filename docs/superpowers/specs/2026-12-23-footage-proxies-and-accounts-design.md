# Shared proxies, known accounts and X proxy failures

Date: 2026-12-23. Approved by the operator in chat the same day, implemented inline.

## Why

The first run with footage on the public host (`wf_a68bd3d8822cbe6140089ddd`) kept 0 clips. X and
YouTube failed on their proxies (407), TikTok answered one of five searches, and the context card
knew the subject's own account, `tiktok.com/@sicontoh`, but nothing opened it.

## What changes

1. **One proxy, many platforms.** A proxy may serve one account per platform instead of one account
   in all. Two accounts on the same platform still never share one: the platform could link them.
   - Migration 0041 replaces `UNIQUE (proxy_id)` with `UNIQUE (platform, proxy_id)`.
   - `GET /source-proxies` gains `accounts`, every account behind the proxy. `account_id`,
     `account_platform` and `account_label` stay and name the first one, for older clients.
   - The dashboard offers a proxy unless an account of the same platform holds it, and the pool
     lists every holder. A proxy with any holder still cannot be deleted.
   - A proxy that fails its test still pauses every account behind it.
2. **The subject's own accounts are opened.** After the credits in captions, the footage trace lists
   the accounts the card gives `people[0]`.
   - A URL (`tiktok.com/@name`) names its platform; a bare `@name` is on the post's platform.
   - Skipped: an account marked uncertain (`?`), the reposter, the post's own account on its own
     platform, and an account already listed. The limit of 3 listings per run is shared with the
     caption credits, which go first. A run with a full queue opens none.
   - Its uploads pass the same story, duplicate and frame checks as any traced clip.
   - An account written as a URL now also counts when a clip's owner is matched to the person.
3. **X proxy failures are recorded.** An X search that dies on the proxy tests the proxy once, as the
   other platforms do. A failing test marks the proxy and records `proxy_failed`; the account does
   not cool down. A passing test records nothing.

## Approaches

- **Reuse the bare handle on every platform** (rejected): the same name elsewhere is often somebody
  else.
- **Drop the proxy rule entirely** (rejected): two accounts of one platform behind one address.

## Not in this change

A TikTok keyword search that answers nothing still does not lease an account. The proxies' own
credentials are the operator's to fix.

## Rollback

Older images work with migration 0041. Before restoring the old constraint, give each account its
own proxy again.
