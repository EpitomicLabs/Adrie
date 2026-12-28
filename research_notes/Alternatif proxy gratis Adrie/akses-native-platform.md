# Access routes per platform for Adrie (search + download public short video, no paid proxy, minimal accounts) — as of Dec 2026

Scope note: all claims below were checked against the linked sources in Dec 2026. Anything marked **"belum dicek"** could not be verified within this research pass. Adrie runs on an Indonesian **datacenter IP**, which matters for every YouTube/TikTok claim below.

---

## 1. YouTube

### Takeaway
YouTube Data API v3 is the only fully official, IP-independent search route (100 searches/day, free), but it returns metadata only — no video files. Downloads still need yt-dlp (bot-checked on datacenter IPs) or a self-hosted Invidious instance, which doubles as both a search and a download proxy.

### Cited Findings — official API
- Since **1 June 2026** the YouTube Data API uses granular quota buckets: `search.list` has its own bucket of **100 calls/day at 1 unit each**, `videos.insert` 100/day, and all other methods share **10,000 units/day** (typical reads like `videos.list` cost 1 unit). Before June 2026 a search cost 100 units out of the shared 10,000 — older guides saying "100 units per search" describe the old system. Quota resets at midnight Pacific; over-limit returns HTTP 403 `quotaExceeded`; invalid requests still cost ≥1 unit; each results page costs another unit. — [Google Quota Calculator](https://developers.google.com/youtube/data/determine_quota_cost); [socialfetch.dev summary, checked 16 Nov 2026](https://www.socialfetch.dev/blog/youtube-data-api-quota-limits); [scrapeio.com, 9 Nov 2026](https://scrapeio.com/blog/youtube-api-quota)
- One `search.list` call returns up to 50 results, so 100 calls/day ≈ up to 5,000 discovered video IDs/day. — [globalcorpora.com, checked 2026-11-23](https://globalcorpora.com/blog/youtube-data-api-quota-vs-yt-dlp-metadata/)
- The Data API returns **metadata/thumbnails only — no downloadable video bytes**. (No file endpoint exists in the v3 surface; download always goes through the player/yt-dlp/Invidious path.) — consistent with the method list in [Google Quota Calculator](https://developers.google.com/youtube/data/determine_quota_cost) (no media endpoint listed). Specific "no file" doc sentence: belum dicek.

### Cited Findings — yt-dlp signed-out reliability
- YouTube blocks anonymous access from many datacenter IPs with "Sign in to confirm you're not a bot"; maintainers state DC IPs are "likely permanently blocked" and cookies/OAuth are the sanctioned fix. — [yt-dlp#10128](https://github.com/yt-dlp/yt-dlp/issues/10128); [yt-dlp#13682](https://github.com/yt-dlp/yt-dlp/issues/13682); [yt-dlp#12475](https://github.com/yt-dlp/yt-dlp/issues/12475)
- yt-dlp wiki ceilings: a **guest session ≈ 300 videos/hour, an authenticated account ≈ 2,000/hour**; DC ranges carry "a wildly disproportionate share of automated traffic". — [charj.it triage guide, 20 Oct 2025](https://charj.it/blog/yt-dlp-sign-in-to-confirm-not-a-bot)
- Community-reported (secondary source, treat as indicative): in Aug 2026 roughly **1 in 4 fresh exit IPs hit the bot wall on first contact**, and IPv6 /64 blocks get flagged as a unit. — [tunelio.dev blog](https://tunelio.dev/blog/yt-dlp-sign-in-to-confirm-not-a-bot)
- Workarounds that survive on servers: PO Token providers (bgutil / `yt-dlp-youtube-oauth2` plugin) help "in some cases" but do not fix a blocked DC IP ([yt-dlp#10128](https://github.com/yt-dlp/yt-dlp/issues/10128), [stackoverflow 79049216](https://stackoverflow.com/questions/79049216/yt-dlp-error-sign-in-required-when-downloading-youtube-video)); switching `player_client` (e.g. `tv_embedded`, `android_vr`, `tv_downgraded`) fixes SABR/403 cases ([ytdlp.org player-client guide](https://ytdlp.org/guides/yt-dlp-youtube-player-client); [yt-dlp-rescue README](https://github.com/CRtheHILLS/yt-dlp-rescue)); pacing with `-t sleep` clears mild cases ([charj.it](https://charj.it/blog/yt-dlp-sign-in-to-confirm-not-a-bot)). Cookie files **rotate and expire** — exported cookies go invalid when the account is used in a browser ([yt-dlp#12475 comments](https://github.com/yt-dlp/yt-dlp/issues/12475)).

### Cited Findings — mirrors & search
- **Invidious**: still maintained; official instance list at api.invidious.io. As of **20 Nov 2026 it names only four clearnet instances** because of "recent YouTube issues", and the docs recommend **self-hosting** ("please host Invidious at home"). — [ithub.directory summary](https://ithub.directory/media-players-streaming/invidious); [iv-org/documentation instances.md](https://github.com/iv-org/documentation/blob/master/docs/instances.md); [api.invidious.io](https://api.invidious.io)
- Piped: current status **belum dicek** (search results only list it among alternatives). — [alternativeto.net](https://alternativeto.net/software/invidious/)
- fixYT / "ytfix" is a lightweight YouTube **UI experiment** (fixyt.com), not a download backend. — [fixyt.com/about (archived)](https://web.archive.org/web/20250815101045/http:/fixyt.com/about)
- **Search-page scraping signed out works**: the results page is reachable logged out; upload-date filters are encoded in the `sp` parameter — verified values: `EgIIAQ%3D%3D` last hour, `EgIIAg%3D%3D` today, `EgIIAw%3D%3D` this week, `EgIIBA%3D%3D` this month, `EgIIBQ%3D%3D` this year. YouTube removed date-based *sorting* (filters remain, results stay relevance-ordered). The exact value `sp=EgQIBBAB` quoted in the task brief: belum dicek (not in the verified table). — [scrape.do YouTube scraper docs](https://scrape.do/documentation/google-scraper-api/youtube); [Apify YouTube search scraper](https://apify.com/p10node/youtube-search-scraper); [sortflare.com](https://sortflare.com/youtube-sort-by-upload-date); [ayewatch.ai on the Jan 2026 sort change](https://ayewatch.ai/blog/how-to-search-youtube-by-upload-date)

### Inferences
- Best stack for Adrie: **Data API `search.list` (100/day, official, IP-independent) for discovery → `videos.list` for metadata → download via a self-hosted Invidious instance** (the instance's IP does the fetching, insulating Adrie's VPS from the bot wall) or yt-dlp with a spare-account cookie + PO token as fallback.
- 100 searches/day is ample for a news-story workflow (a few searches per story); the bottleneck is download, not search.

### Gaps
- No measured signed-out success-rate statistics for yt-dlp on YouTube from a specific IDC range (only anecdotal reports).
- Whether Adrie's exact `sp=EgQIBBAB` filter string is still valid.

---

## 2. TikTok

### Takeaway
There is **no official public search API** available to Adrie (Research API is for approved academic/non-profit researchers in specific regions); the practical free route is the unofficial **TikWM API** (download + community-reported search, ~5,000 req/day/IP) plus yt-dlp for known URLs and Google `site:tiktok.com` for discovery. TikTok web search signed out is limited/login-prompted.

### Cited Findings — official APIs
- **Research API**: for independent/academic **non-profit** researchers; eligibility limited to institutions in the US, EEA, UK, Canada, Switzerland (plus Brazil youth-safety and EU not-for-profit cases); approved applicants get **1,000 requests/day, up to 100,000 records/day** over public videos, comments and accounts. TikTok publishes no fee — the barrier is access approval. — [developers.tiktok.com About Research Tools](https://developers.tiktok.com/docs/en/about-research-api); [Research API FAQ 2026](https://developers.tiktok.com/docs/en/research-api-faq); [postgate.studio](https://postgate.studio/blog/tiktok-api); [lurkapi.com](https://lurkapi.com/blog/tiktok-api)
- **Display API**: only returns data for users who **logged in to your app** (own profile/videos), not public search. — [postgate.studio](https://postgate.studio/blog/tiktok-api); [socialfetch.dev](https://www.socialfetch.dev/blog/tiktok-api-pricing)
- Indonesia is not among the Research API eligibility regions listed → Adrie likely **ineligible** without an institutional affiliation. — [postbase.so](https://postbase.so/blog/tiktok-api); [lurkapi.com](https://lurkapi.com/blog/tiktok-api)

### Cited Findings — yt-dlp & mirrors
- yt-dlp TikTok extractor: **public videos need no cookies**; cookies only for age-restricted/login-only posts. — [ytdlp.org TikTok guide](https://ytdlp.org/guides/yt-dlp-for-tiktok)
- Known breakages: "Unable to extract webpage video data" on 2025-09-23 ([yt-dlp#14409](https://github.com/yt-dlp/yt-dlp/issues/14409)) recurring in [#15418](https://github.com/yt-dlp/yt-dlp/issues/15418) where the reported workaround is **VPN to the US**; age/sensitive-content login wall "This post may not be comfortable for some audiences. Log in for access" ([yt-dlp#17053](https://github.com/yt-dlp/yt-dlp/issues/17053)).
- **TikWM (tikwm.com)**: free unofficial downloader API returning watermark-free video URLs, music and stats; community-documented limits **5,000 requests/day per IP, 1 req/sec**; wrappers exist (Tok-DL, TikTok-Module, Apify actors). One research-skill doc lists "TikWM user & topic search, hot list" among its TikTok access routes (search endpoint exists) — exact current search behavior: belum dicek. — [tikwm.com](https://www.tikwm.com/en/); [Tok-DL README](https://github.com/sweepies/tok-dl); [damirTAG/TikTok-Module](https://github.com/damirTAG/TikTok-Module); [yichen-research access-guide](https://raw.githubusercontent.com/mcncarl/yichen-research-skill/main/skills/yichen-research/references/access-guide.md); [agent-video-downloader research report](https://github.com/hamza140202/agent-video-downloader/blob/main/docs/research-report.md)

### Cited Findings — search signed out
- TikTok's logged-out website gives **limited search and login prompts**; search is more reliable logged in ("Search works logged in, not logged out — login limits for visitors"). — [apidojo.io TikTok search guide](https://apidojo.io/blog/tiktok-search/search-not-working.md); [superlurk.com](https://superlurk.com/blog/search-tiktok-without-account)
- Logged-out users without an account keep getting "log in or give a birthday" prompts even via proxy. — [anyproxy.site proxy test, Dec 2026](https://anyproxy.site/blog/unblock-tiktok)
- Fallback: Google/Bing `site:tiktok.com` searches index public posts. — [rottenwifi.com](https://rottenwifi.com/how-to-use-tiktok-without-an-account); [positioniseverything.net](https://positioniseverything.net/how-to-use-tiktok-without-an-account)

### Inferences
- Ranking for Adrie: (1) **TikWM API** for both search (if its search endpoint still works) and download — free, no account, but a single unofficial dependency with per-IP limits; (2) **Google `site:tiktok.com`** for discovery → resolve URLs → **yt-dlp** download (no cookies for public videos); (3) keep the current logged-in-account Playwright search only as fallback. Research API is not viable (region/eligibility).
- The intermittent DC-IP blocking matches the #14409/#15418 pattern; a US egress (even free-tier VPN on the VPS) is the reported mitigation, but that edges into "paid proxy" territory — mark as unverified for Adrie's exact range.

### Gaps
- TikWM current rate limits and whether its search endpoint is up in Dec 2026 (only community docs).
- TikTok oEmbed availability/limits: belum dicek.
- Quantitative signed-out success rate for yt-dlp TikTok from an Indonesian DC IP: belum dicek.

---

## 3. X (Twitter)

### Takeaway
Logged-out x.com search is **dead** (redirects to login, verified repeatedly in Nov 2026), the official API free tier is **closed to new developers since 6 Feb 2026** (pay-per-use: $0.005/post read, so search costs ~$0.50 per 100 results), and Nitter instances still provide free signed-out search + media but carry an active **cease-and-desist from X Corp (24 Aug 2026)**.

### Cited Findings — official API in 2026
- X moved to **pay-per-use on 6 Feb 2026**; the Free tier (last form: 500 posts/month write, ~100 reads) is **closed to new developers**; Basic ($200/mo) and Pro ($5k/mo) are closed to new signups. — [invisibleapi.ai, 13 Sep 2026](https://invisibleapi.ai/blog/x-api-pricing/); [social-sdk.dev, updated 22 Nov 2026](https://social-sdk.dev/guides/x-api-pricing); [twitterapi.io](https://twitterapi.io/blog/can-you-use-x-api-for-free)
- Pricing: **post read $0.005** (charged per resource returned, deduplicated per UTC day, cap 3M reads/month), user read $0.010, post creation $0.015 ($0.20 with URL). New accounts can earn up to **$70 free credits** ($20 after first card + first purchase since 13 Oct 2026, plus first-recharge match up to $50; expires after 3 months; still rolling out). — [imisofts.com, prices read 8 Oct & re-checked 26 Dec 2026](https://imisofts.com/blog/x-api-pricing/); [social-sdk.dev](https://social-sdk.dev/guides/x-api-pricing)
- Search endpoint exists and is rate-limited: `GET /2/tweets/search/recent` at **450 req/15 min per app, 300/15 min per user**. — [social-sdk.dev rate-limit table](https://social-sdk.dev/guides/x-api-pricing)
- So an official-API search returning 100 posts costs **$0.50** — cheap but not $0; no monthly minimum, $0 if you make zero calls. — [imisofts.com](https://imisofts.com/blog/x-api-pricing/)

### Cited Findings — signed-out routes
- **x.com search signed out → login page**: `x.com/search?q=...` and `/search-advanced` redirect logged-out visitors to sign-in (tested 17 Nov, 24 Nov 2026 by multiple independent testers); single posts and profiles still load logged out. — [weirapp.io](https://weirapp.io/blog/x-search-not-working); [articuler.ai, tested 24 Nov 2026](https://articuler.ai/resources/guides/search-twitter-without-account); [mentio.dev](https://mentio.dev/blog/twitter-advanced-search/index.md); [postory.io](https://postory.io/blog/view-x-without-an-account); [voicemoat.com](https://voicemoat.com/blog/twitter-search-ban)
- **Nitter**: community status tracker status.d420.de listed **9 public instances, 8 healthy on 21 Dec 2026**; a Dec 2026 test found 17 instances working. Instances provide **search, timelines, RSS and media** (mp4/HLS streams); tooling exists for agents (nitter-cli resolves tweet media to direct mp4). — [apidojo.io nitter-instances guide](https://apidojo.io/blog/x-guides/nitter-instances); [ayewatch.ai, 15 Dec 2026](https://ayewatch.ai/blog/other/nitter-instances-that-still-work); [status.d420.net](https://status.d420.net); [nitter-cli](https://github.com/shitianyaa/nitter-cli); [yt-dlp.app nitter download guide](https://yt-dlp.app/how-to-download-Nitter-videos)
- **Risk**: X Corp sent **cease-and-desist letters on 24 Aug 2026** demanding permanent takedown of Nitter instances and the repo; nitter.net went offline before the deadline, but community instances (xcancel.com etc.) persisted into Dec 2026. — [Wikipedia: Nitter](https://en.wikipedia.org/wiki/Nitter); [aiweekly alert](https://aiweekly.co/alerts/xs-cease-and-desist-takes-nitternet-offline-before-deadline); [apidojo alternatives](https://apidojo.io/blog/x-guides/nitter-alternatives/)
- yt-dlp Twitter extractor: single tweets resolve **without auth via the syndication JSON endpoint** (PR #7476), with login-required fallback for authwalled tweets; yt-dlp does **not** provide X search. — [yt-dlp PR #7476](https://github.com/yt-dlp/yt-dlp/pull/7476/files); [yt-dlp twitter.py](https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/extractor/twitter.py)
- Fallback discovery: `site:x.com` + keywords in Google/Bing works for finding public posts logged out. — [postory.io](https://postory.io/blog/view-x-without-an-account)

### Inferences
- Ranking for Adrie: (1) **Nitter instance search** (free, signed out, gives both candidate posts and media URLs) — accept the C&D risk and pin 2–3 instances from status.d420.de with automatic fallback; (2) **official API pay-per-use search** as the reliable paid-ish backup (~$0.50 per 100 results, well within a hobby budget, and the $20–70 starter credits may cover months); (3) Google `site:x.com` for discovery. The current new-account login for search is no longer strictly necessary for *reading*, only for x.com's own search UI.

### Gaps
- Whether Nitter instances still serve **video downloads** reliably at source resolution in Dec 2026 (one gallery-dl issue notes an m3u8/mp4 mismatch in 2026 — [gallery-dl#3912](https://github.com/mikf/gallery-dl/issues/3912)); per-instance video success rate: belum dicek.
- Exact current search-result quality/coverage of `GET /2/tweets/search/recent` (7-day recent search window) for Indonesian news terms: belum dicek.

---

## 4. Threads

### Takeaway
Threads is the **surprise winner**: Meta's official Threads API has a real **`/keyword_search` endpoint** (public posts, up to 100 results/query, 2,200 queries/rolling-24h, filterable by `media_type=VIDEO`, TOP/RECENT, date range) — but it needs the `threads_keyword_search` permission **approved via app review**; without approval it only searches your own posts. Media URLs from the API are signed CDN links that expire after a few days.

### Cited Findings — official API
- `GET https://graph.threads.com/v1.0/keyword_search` — searches **public Threads media** by keyword or topic tag. Limits: **max 2,200 queries per rolling 24h per user** (queries with no results don't count; sensitive keywords return an empty array). Parameters: `q`, `search_type=TOP|RECENT`, `search_mode=KEYWORD|TAG`, `media_type=TEXT|IMAGE|VIDEO`, `since`/`until` (from 2023-07-05 onward), `limit` (default 25, **max 100**), `author_username`. Permissions: `threads_basic` + **`threads_keyword_search`**; *"If your app has not been approved for the `threads_keyword_search` permission, the search is performed only on posts owned by the authenticated user. After approval, public posts are searchable."* — [Meta Threads keyword-search docs](https://developers.facebook.com/documentation/threads/keyword-search)
- Community reports show the permission/approval friction is real: HTTP 403 "Application does not have permission" ([forum 2369674023840723](https://developers.facebook.com/community/threads/2369674023840723/)), HTTP 500 code 1 ([forum 2487267511772561](https://developers.facebook.com/community/threads/2487267511772561/)), 200-OK-but-empty ([forum 4591727967724535](https://developers.facebook.com/community/threads/4591727967724535)), and a case where a valid `threads_keyword_search`-scoped token **still returned only the app owner's posts** ([forum 1127758140209290](https://developers.facebook.com/community/threads/1127758140209290)) — i.e. approval state is the deciding factor.
- Threads API also covers publishing, media/profile retrieval, reply moderation and insights. — [Meta Threads API docs index](https://developers.facebook.com/documentation/threads)
- Media delivery: third-party Threads API wrappers report that media links "expire after a few days" and must be downloaded immediately, not stored. — [fetchlayer.dev Threads media docs](https://fetchlayer.dev/documentation/threads/endpoints/media); [saveapi.org](https://saveapi.org/en/platforms/threads)

### Cited Findings — other routes
- yt-dlp Threads extractor: **belum dicek** (no threads extractor surfaced in this pass; the extractor list was not exhaustively checked).
- Third-party downloaders/viewers exist (threadsmedia.vercel.app, ToolzerHub, Apify actors at ~$1.50/1,000 results). — [reddit r/webdev](https://www.reddit.com/r/webdev/comments/14uxpgv/threadsmedia_a_simple_efficient_videoimage/); [toolzerhub.com](https://toolzerhub.com/blog/download-threads-videos); [Apify Threads Video Downloader](https://apify.com/alpha-scraper/threads-video-downloader/api)
- "rssbt" (mentioned in the brief): belum dicek — no reliable source found for a tool by that name.
- threads.com search signed out: belum dicek.

### Inferences
- Ranking for Adrie: (1) **official Threads API `keyword_search`** — if Adrie's existing Meta app gets `threads_keyword_search` approved, this replaces both the account-based Playwright search and gives structured results (`media_type=VIDEO`, recency filters) at 2,200 queries/day, IP-independent; download the signed media URL immediately after search. (2) Until/unless approval lands, keep the current logged-in-account route (matches the observed "only own posts" behavior pre-approval). (3) Third-party viewers as last resort.

### Gaps
- App-review duration and success rate for `threads_keyword_search` on a small non-commercial app: belum dicek.
- Whether search results include enough metadata (video duration) to pre-filter 15–90 s clips: belum dicek (fields list not exhaustively verified).

---

## 5. Instagram

### Takeaway
Instagram is the weakest platform for Adrie: the Graph API requires a **Business/Creator account** and offers **no public keyword search** of all Instagram; oEmbed (token-free since 15 May 2026) only resolves known post URLs; yt-dlp hits a login wall on most Reels. Realistic route: Google/Bing `site:instagram.com` discovery + cookies-based yt-dlp for known Reels.

### Cited Findings — official API
- Graph API access requires an **Instagram Business or Creator account** (personal accounts cannot authorize at all); publishing is limited to **100 API-published posts per 24h** (50 for some account types). — [zernio.com Graph API guide](https://zernio.com/blog/instagram-graph-api); [Meta Content Publishing docs](https://developers.facebook.com/documentation/instagram-platform/content-publishing); [postzen.dev](https://www.postzen.dev/blog/instagram-api-integration-guide)
- Advanced Access (serving accounts you don't own) requires App Review; own accounts work in dev/test mode without it. — [plugkit.co](https://plugkit.co/blog/instagram-graph-api-2026)
- **oEmbed API can be called without an access token since 15 May 2026** — but it embeds/resolves a *specific* post URL, it does not search. — [socialift.uz Graph API guide](https://socialift.uz/en/blog/instagram-graph-api-guide)
- Public keyword search of all Instagram via Graph API: not offered (no search endpoint over public content surfaced); hashtag/search endpoints' current status: belum dicek.

### Cited Findings — yt-dlp & signed-out web
- Instagram pages are "locked behind the login page" for anonymous yt-dlp; `/p/`, `/reel/`, `/tv/` URLs work anonymously only until Instagram redirects to login (treated as rate limit); stories generally require cookies; recent nightlies (Oct 2026) still show HTML-instead-of-JSON failures on Reels even with cookies. — [yt-dlp#14241](https://github.com/yt-dlp/yt-dlp/issues/14241); [TuvaVideos instagram-auth research](https://raw.githubusercontent.com/IncoherentThoughts/TuvaVideos/research/instagram-auth/docs/research/instagram-auth.md); [yt-dlp#17959](https://github.com/yt-dlp/yt-dlp/issues/17959); [yt-dlp#17755](https://github.com/yt-dlp/yt-dlp/issues/17755)
- cookies-from-browser or a spare-account cookie export is the standard fix. — [ytdlp.org Instagram guide](https://ytdlp.org/guides/yt-dlp-for-instagram)
- snapinsta-type downloader services: current status/limits **belum dicek**.
- Fallback discovery: `site:instagram.com` in Google/Bing (same pattern verified for X/TikTok). — [postory.io](https://postory.io/blog/view-x-without-an-account)

### Inferences
- Ranking for Adrie: (1) **Google `site:instagram.com` / Brave / Bing search** for discovery (Instagram pages are well indexed); (2) resolve candidate Reel URLs → **yt-dlp with a spare-account cookie** (accept account-health risk; IG cookies rotate like YouTube's); (3) oEmbed only for verifying/embedding known URLs. No route gives keyword search without an account — this is the platform where Adrie should lean hardest on search-engine fallback.

### Gaps
- Instagram web search signed-out behavior (login wall?) tested directly: belum dicek.
- Whether IG's anonymous `/reel/` endpoint still works at all from an Indonesian DC IP in Dec 2026: belum dicek.

---

## 6. Cross-platform: search engines as the universal fallback

### Takeaway
Google/Bing/Brave `site:<platform>` search is the only route that works signed-out for **all five** platforms, at zero cost and no account health burn; its weakness is index freshness for breaking news (minutes-to-hours lag) and no video-file access.

### Cited Findings
- Verified working logged-out for X and recommended for TikTok and Instagram discovery. — [postory.io](https://postory.io/blog/view-x-without-an-account); [rottenwifi.com](https://rottenwifi.com/how-to-use-tiktok-without-an-account); [superlurk.com](https://superlurk.com/blog/search-tiktok-without-account)
- YouTube's own results page (with `sp` date filters) is the better in-platform search; Data API is the structured version. — see section 1.

### Inferences
- For Adrie's news-workflow latency requirement, use platform-native search where it exists (YouTube API, Threads keyword_search, Nitter, TikWM) and reserve `site:` search as fallback + discovery supplement, not primary.

---

## 7. Summary ranking for Adrie (search + download, free-first)

| Platform | 1st choice (free) | 2nd choice | Paid fallback | Account needed? |
|---|---|---|---|---|
| YouTube | Data API search (100/day) + self-hosted Invidious for download | yt-dlp w/ PO token + spare cookie, `player_client` switching, `-t sleep` | residential proxy (only if DC IP stays blocked) | no (cookie = optional spare account) |
| TikTok | TikWM API (search+download, ~5k req/day/IP) | Google `site:tiktok.com` → yt-dlp (public vids need no cookies) | — | no |
| X | Nitter instance search (status.d420.de; C&D risk) | Google `site:x.com` → yt-dlp syndication endpoint for media | X API pay-per-use search ($0.005/result ≈ $0.50/100; starter credits $20–70) | no |
| Threads | Official API `keyword_search` (needs `threads_keyword_search` approval; 2,200 queries/day) + immediate CDN download | current logged-in account route | Apify-style actors (~$1.50/1k) | minimal (Meta app; approval gate) |
| Instagram | Google/Brave `site:instagram.com` discovery | yt-dlp + spare-account cookie for known Reels; oEmbed (token-free) for known URLs | — | cookie recommended |

Cross-cutting notes:
- **Stable-IP sensitivity**: YouTube (high — DC IP blocked), TikTok (medium — intermittent, US-VPN reported as workaround), X via API/Nitter (low — API is IP-independent; Nitter instances fetch server-side), Threads API (low — Graph API), Instagram (medium — login wall is account-based, not IP-based).
- **Account health**: every cookie route (YouTube, Instagram) risks account bans per the yt-dlp wiki caution; use throwaway accounts, never the primary. — [charj.it](https://charj.it/blog/yt-dlp-sign-in-to-confirm-not-a-bot)
- Everything above assumes Adrie keeps yt-dlp current (stale builds trigger spurious bot-check errors). — [charj.it](https://charj.it/blog/yt-dlp-sign-in-to-confirm-not-a-bot)
