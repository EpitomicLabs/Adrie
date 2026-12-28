# Free & Low-Cost Network Alternatives to the Paid Rotating Residential Proxy for Adrie

*Research notes compiled 2026-12-28. Context: Adrie is a self-hosted, non-commercial video-editing agent on a small Linux VPS in Indonesia (datacenter IP). It downloads footage from TikTok, YouTube, X/Twitter, Threads and Instagram via yt-dlp + Playwright/Chromium with logged-in accounts. It currently pays for a DataImpulse rotating residential proxy (port 823, shared by all accounts); the quota ran out (407 TRAFFIC_EXHAUSTED). One YouTube download measured 25–70 MB, so quota burn is large. The VPS datacenter IP alone gets blocked/bot-checked by TikTok and YouTube. Budget target: free or under ~US$5/month; one-time costs noted. All prices checked 2026-12-24…28 unless noted; prices change often, re-verify before purchase. "belum dicek/uncertain" = not verified in this pass.*

## Key Question 1: Which free or cheap proxy services have usable free tiers or very low costs, and do they work for TikTok/YouTube/X/Instagram?

### Takeaway
The only genuinely free tiers (Webshare's 10 datacenter proxies, Proxyium's web proxy, Bright Data's $2–$7 credit trial) are datacenter-class or browser-form-only, so none of them solves the core "YouTube/TikTok/Instagram distrust datacenter IPs" problem. The cheapest *usable* residential-class options in 2026 are: DataImpulse top-up at $1/GB (the incumbent — $50 buys 50 GB, traffic never expires), Proxy-Cheap rotating residential on sale from ~$1.20–1.50/GB, Decodo at $4/GB PAYG with a 3-day/100 MB trial, and — most importantly for Adrie's account-consistency problem — cheap **static residential (ISP) IPs from ~$2.63–3.80 per IP per month**, several with unlimited bandwidth, which fix both the block problem and the rotating-IP problem at once.

### Cited Findings

**What actually gets blocked (baseline for judging every proxy):**

- YouTube's "Sign in to confirm you're not a bot" is triggered by the requesting address; yt-dlp maintainers state datacenter IPs are "susceptible to being blocked. We cannot help with this," and heavy downloading from "a suspicious IP (e.g. a server, VPN, proxy)" gets you banned regardless of cookies — [yt-dlp issue #16147](https://github.com/yt-dlp/yt-dlp/issues/16147) as summarized by [Pipefetch guide](https://pipefetch.com/guides/yt-dlp-sign-in-to-confirm-not-a-bot).
- A 2026-12-23 test from GitHub cloud machines: yt-dlp fetched 1 of 8 public YouTube videos; nine popular fixes applied one by one still yielded the same 1 of 8 — the address is the cause, not the tool — [suprsonic measurement](https://suprsonic.ai/articles/yt-dlp-sign-in-to-confirm-youre-not-a-bot-server).
- A datacenter proxy does not help YouTube: "A cheap 'datacenter' proxy is still a datacenter IP — the same category as your server… You swap one flagged IP for another and still get *Sign in to confirm you're not a bot*" — [ytdlp.org proxy guide](http://ytdlp.org/guides/yt-dlp-proxy).
- TikTok serves an anti-bot captcha challenge page ("Please wait") instead of the video page for flagged IPs/automated access; maintainers call it "not really a shadowban. It's just a captcha challenge," and the fix is to solve the captcha in a browser then pass browser cookies to yt-dlp — [yt-dlp issue #14141](https://github.com/yt-dlp/yt-dlp/issues/14141), [issue #13042](https://github.com/yt-dlp/yt-dlp/issues/13042), [issue #14859](https://github.com/yt-dlp/yt-dlp/issues/14859). Bulk downloading on one IP degrades over time ("renews on different IPs") — [issue #12904 comment](https://github.com/yt-dlp/yt-dlp/issues/12904). TikTok's challenge logic "doesn't seem to be tied to IP, rate limiting, or other static variables per-se — most likely cookies, JavaScript availability, client heuristics" — [issue #15418 (bashonly, 2025-12-27)](https://github.com/yt-dlp/yt-dlp/issues/15418).
- Instagram: "instagram blocks data center IP addresses" (yt-dlp maintainer bashonly) — [issue #9722](https://github.com/yt-dlp/yt-dlp/issues/9722); "Download from a residential IP. If you are using yt-dlp on a data center IP or with a VPN/proxy, you will be blocked if not passing cookies" — [issue #10669](https://github.com/yt-dlp/yt-dlp/issues/10669). Measured 2026: Instagram's own endpoints from a Hetzner IP returned 0 of 11 posts, yt-dlp 0 of 13; every link resolved from a home connection the same day — [saveapi.org measurement](https://saveapi.org/en/guides/datacenter-ip).
- X/Twitter: no IP-class-specific block documented in yt-dlp's extractor; the documented failures are age-restricted tweets (need cookies) and account suspensions from repeated password authentication ("use cookies instead of `--username`/`--password`") — [issue #14742](https://github.com/yt-dlp/yt-dlp/issues/14742), [issue #10754](https://github.com/yt-dlp/yt-dlp/issues/10754), [Big Iron platform matrix](https://www.bigiron.cc/guides/where-to-run-your-media-archiver-home-ip-vs-vps-vs-seedbox). Threads: nothing platform-specific found in this pass — belum dicek.
- Even from a good home IP, YouTube starts refusing after heavy volume: ~300 videos/hour without an account is the rough published figure — [raptordownloader summary of the yt-dlp guide](https://raptordownloader.com/articles/youtube-sign-in-to-confirm-not-a-bot); 429/403 are "soft blocks" fixed by solving a CAPTCHA in a browser and passing cookies — [yt-dlp wiki FAQ](https://github.com/yt-dlp/yt-dlp/wiki/FAQ).
- Proxy IPs wear out: one user saw the YouTube check vanish behind a proxy IP and return hours later (issue #14899); per-job sticky sessions are recommended over rotation — [hproxy yt-dlp proxy guide](https://hproxy.com/blog/proxies-for-yt-dlp).

**Webshare (free tier exists, but it is datacenter):**

- Free plan: 10 shared **datacenter** proxies, 1 GB/month bandwidth, HTTP+SOCKS5, no credit card, no time limit, IPv4 only — [webshare.io/pricing](https://www.webshare.io/pricing), [Webshare Help Center](https://help.webshare.io/en/articles/8375287-do-you-offer-proxies-for-free).
- Paid datacenter: 100 proxies $2.99/mo (250 GB traffic included); 1,000 proxies $26.91/mo — [webshare.io/pricing](https://www.webshare.io/pricing), [hproxy Webshare pricing analysis](https://hproxy.com/blog/webshare-pricing).
- Static residential (ISP): from 20 proxies at $6/mo, 250 GB included — [hproxy pricing analysis](https://hproxy.com/blog/webshare-pricing), [imisofts Webshare pricing](https://imisofts.com/blog/webshare-pricing), [ProxyCorner review](https://www.proxycorner.com/blog/webshare-review-2026-pricing-features-alternatives). Note a conflict: another hproxy comparison lists Webshare ISP at $3.80 per dedicated address / $1.79 at 100 — likely the dedicated vs shared tier difference — [hproxy best ISP proxies](http://hproxy.com/blog/best-isp-proxies). uncertain which tier applies to Adrie's account.
- Rotating residential: 1 GB for $3.50; ~$2.25/GB at 100 GB; unused monthly GB are lost — [imisofts](https://imisofts.com/blog/webshare-pricing), [hproxy](https://hproxy.com/blog/webshare-pricing).

**IPRoyal (no free tier; expensive per GB but traffic never expires; cheap static ISP IPs):**

- Residential pay-as-you-go: 1 GB $7.35, 2 GB $6.25/GB, 10 GB $5.51/GB, 50 GB $5.15/GB; subscription is 5% cheaper; traffic never expires on either — [iproyal.com/pricing/residential-proxies](https://iproyal.com/pricing/residential-proxies/).
- No self-serve free trial (trial only for eligible companies via sales/KYC) — [serpproxies IPRoyal pricing](https://serpproxies.com/pricing/iproyal).
- ISP (static residential) proxies from $2.70 per IP for 30 days; datacenter from $1.57 per IP/30 days (figures as of Oct 2026) — [serpproxies IPRoyal pricing](https://serpproxies.com/pricing/iproyal); another tracker says ISP "from $4 + VAT for 1 IP" — [proxycosts IPRoyal](https://proxycosts.com/providers/iproyal). Conflict noted; uncertain.
- Sticky sessions can last up to 7 days; all clients pass a KYC identity check (third-party comparison, not IPRoyal's own page) — [buyproxy.org comparison](https://www.buyproxy.org/compare/iproyal).

**Decodo (formerly Smartproxy; the "Smartproxy trial" in the task list):**

- Smartproxy rebranded to Decodo; accounts/pricing migrated automatically on 2025-04-22 — [decodo.com/smartproxy](https://decodo.com/smartproxy).
- Current pricing: residential PAYG $4/GB (wallet, whole-dollar tokens only); monthly plans from 3 GB/$11.25 ($3.75/GB) down to 100 GB/$275 ($2.75/GB); all plus VAT; PAYG wallet credit usable 12 months — [decodo.com residential pricing](https://decodo.com/proxies/residential-proxies/pricing), [ProxyFacts Decodo pricing](https://proxyfacts.com/blog/decodo-pricing). (CNET measured $3.50/GB PAYG in Dec 2025 — price appears to have risen since — [CNET Decodo review](https://www.cnet.com/tech/services-and-software/decodo-review).)
- Free trial: 3 days with 100 MB of residential traffic, any plan — [Decodo Black-Friday landing page](https://decodo.com/lp/residential-proxies-discount-bf2025) ("Pick any plan and try all features with a 3-day 100 MB free trial"), [SpeedyHub price index](https://speedyhub.io/residential-proxy-pricing) ("Trial: 100 MB for 3 days"). 100 MB ≈ 1–4 videos at 25–70 MB each.

**Bright Data (free credits exist but residential is gated behind company/KYC):**

- Every account gets 5,000 free credits/month; one docs page says Datacenter/ISP/Residential draw from that shared pool (≈1 GB of residential at the $8/GB PAYG rate), while a newer note on the same page says proxy products are *not* included in monthly free credits and new accounts get a one-time $2 trial credit (7 days) plus a $5 bonus on adding a payment method (30 days) — conflicting statements, both on [docs.brightdata.com free-tier](https://docs.brightdata.com/general/account/billing-and-pricing/free-tier). uncertain which is current.
- Residential requires a verified business email, a payment method, and KYC approval — [docs.brightdata.com free-tier](https://docs.brightdata.com/general/account/billing-and-pricing/free-tier), [Crawlfolio Bright Data pricing](https://crawlfolio.com/bright-data-pricing). For a hobbyist without a company this is a real hurdle.
- Residential PAYG $8/GB list, $4/GB with coupon RESIGB50 for 3 months; cheapest monthly card $499 — [brightdata.com/pricing](https://brightdata.com/pricing), [Crawlfolio](https://crawlfolio.com/bright-data-pricing).
- Shared ISP addresses from $1.80 each (10 for $18/mo, 100 GB fair-use per IP); shared datacenter from $1.40 each (10 for $14/mo) — [hproxy Bright Data pricing](http://hproxy.com/blog/bright-data-pricing).

**Proxy-Cheap (cheapest rotating residential on sale; very cheap static ISP IPs):**

- Rotating residential sale prices (checked 2026-12-25): 3 GB $4.50 ($1.50/GB, −50%), 4 GB $4.80 ($1.20/GB, −60%), 51 GB $39.78 ($0.78/GB, −70%); regular list $2.99/GB from 3 GB — [ProxyRanks Proxy-Cheap](https://proxyranks.com/providers/proxy-cheap), [ProxyCalc cheapest-residential guide](https://proxycalc.com/journal/cheapest-residential-proxies-per-gb).
- Static residential (ISP) IPv4: Basic (shared by up to 3 users, 1 GB/month bandwidth) from $2.63–2.71/mo; 7-day trial $1.99; Dedicated (1 user, **unlimited bandwidth**, 100+ Mbps) $2.87/mo ($2.73 on 3-month, $2.44 on 12-month) — [proxy-cheap.com ISP proxies page](https://www.proxy-cheap.com/services/isp-proxies), [ProxyRanks](https://proxyranks.com/providers/proxy-cheap), [CleanProxies pricing analysis](https://www.cleanproxies.com/blogs/proxy-cheap-pricing).
- Static residential IPv6 from $0.52/mo; datacenter from ~$1.16–1.35/IP/mo — [blackhatreview Proxy-Cheap review](https://blackhatreview.org/reviews/proxy-cheap), [CleanProxies](https://www.cleanproxies.com/blogs/proxy-cheap-pricing).
- Caveat for video: the $2.63 Basic plan includes only 1 GB/month — at 25–70 MB per video that is roughly 14–40 videos before it stops; the $2.87 Dedicated plan has unlimited bandwidth — [proxy-cheap.com ISP page](https://www.proxy-cheap.com/services/isp-proxies) + task context (25–70 MB/video).

**NodeMaven (paid trial only; traffic rolls over):**

- No free trial; paid trial = 750 MB for $3.50, one per account, no date expiry — [docs.nodemaven.com free-trial](https://docs.nodemaven.com/billing/free-trial).
- Residential monthly from 2 GB/$8.50 ($4.25/GB); PAYG from 2 GB/$10; unused traffic rolls over on every plan — [nodemaven.com/pricing](https://nodemaven.com/pricing), [WebScrapingCost NodeMaven pricing](https://webscrapingcost.com/proxies/nodemaven-pricing).
- Dedicated ISP proxies $3.80 per IP per 30 days with unlimited traffic — [WebScrapingCost](https://webscrapingcost.com/proxies/nodemaven-pricing).

**Proxyium (free, but not usable by yt-dlp/Playwright):**

- Free ad-supported *web* proxy: paste-a-URL form only; three server options (Poland/France, US, Singapore), all datacenter exits (MEVSPACE Poland, DigitalOcean US); no account needed — [Shifter Proxyium review](https://shifter.io/web-proxy/reviews/proxyium), [Loopway Proxyium review](http://loopway.io/web-proxy/proxyium).
- "No public proxy endpoints for other applications" — i.e., no HTTP/SOCKS5 endpoint to hand yt-dlp or Chromium — [Emadar Proxyium review](https://emadar.com/proxyium-review-features-security-and-alternatives).
- Terms: large files are cut off at an unpublished size; automated scraping/bot calls are restricted — [Proxyium web-proxy policies quoted by RolaIP review](https://rola-ip.co/blog/proxyium-review).
- One reviewer's test: player loaded but YouTube playback did not work through it — [Shifter review](https://shifter.io/web-proxy/reviews/proxyium).

**DataImpulse (the incumbent — cheapest big-name residential per GB, keep as fallback):**

- Residential $1/GB; one-time Intro pack for new customers $5 = 5 GB; top-ups from $50 = 50 GB; traffic never expires — [dataimpulse.com/residential-proxies](https://dataimpulse.com/residential-proxies), [DataImpulse help: minimum payment and plan sizes](https://help.dataimpulse.com/en/articles/15930995-minimum-payment-and-plan-sizes-explained), [ProxyTicker DataImpulse index](https://proxyticker.com/providers/dataimpulse).
- Conflict: a second DataImpulse site (dataimpulse.ai) lists a different catalog "from US$7.00 per GB" (1 GB $7, 3 GB $18, 10 GB $54, 25 GB $130) — [dataimpulse.ai/pricing](https://dataimpulse.ai/pricing). uncertain which storefront Adrie's account uses; the $1/GB ladder is the one indexed by third-party trackers.
- DataImpulse's own guidance: mobile proxies have "higher trust score" for social media account management (lower ban risk) — [DataImpulse help: pricing and plans](https://help.dataimpulse.com/en/articles/15931005-pricing-and-plans-how-to-choose-the-right-one).

**Even cheaper per-GB newcomers (2026):**

- Evomi: Core Residential from $0.99/GB PAYG (from 15 GB), free trial advertised; $0.49/GB at 100 GB — [SpeedyHub price index](https://speedyhub.io/residential-proxy-pricing), [NodeMaven 15-provider price comparison](https://nodemaven.com/blog/proxy-prices) (Evomi "15 GB for $14.85").
- Geonode: from $0.88/GB (10 GB for $8.80), purchased bandwidth does not expire — [SpeedyHub price index](https://speedyhub.io/residential-proxy-pricing).
- These per-GB rates are all third-party-tracker figures; verify on their pricing pages before buying — belum dicek directly.

**Platform suitability of each service (TikTok/YouTube/X/Instagram specifically):**

- No provider publishes per-platform success rates for these exact sites; the general rule from yt-dlp evidence is: residential/mobile exit IPs clear YouTube's bot check, datacenter exits do not — [ytdlp.org guide](https://ytdlp.org/guides/fix-sign-in-to-confirm-not-a-bot), [InterAPI guide](https://interapi.dev/en/guides/yt-dlp-sign-in-to-confirm-not-a-bot).
- Webshare free tier = datacenter IPs ⇒ expected to behave like the VPS itself on YouTube/TikTok/Instagram (still blocked) — inference from [webshare.io/pricing](https://www.webshare.io/pricing) + [issue #9722](https://github.com/yt-dlp/yt-dlp/issues/9722).
- Whether Proxy-Cheap/NodeMaven/Evomi/Geonode pools specifically satisfy TikTok's captcha heuristic: belum dicek (no 2025–2026 community measurement found in this pass).

### Inferences

- For Adrie's two distinct problems, a **static residential (ISP) IP per account** is the best-matched cheap paid option: it looks residential (clears the datacenter distrust) and never rotates (accounts stop seeing constant IP changes). At $2.63–3.80/IP/month it fits the ~$5 budget for 1–2 accounts, and Proxy-Cheap's Dedicated tier's unlimited bandwidth removes the per-GB quota problem that killed the DataImpulse plan (25–70 MB/video × unlimited downloads).
- The free tiers are mostly decoys for this use case: Webshare's free 1 GB is datacenter (same block class as the VPS), Proxyium has no machine-readable endpoint, Bright Data's credits require business email + KYC and amount to ~1 GB of residential at best.
- If Adrie keeps paying per GB, DataImpulse at $1/GB is already the cheapest mainstream rate ($50 = 50 GB ≈ 700–2,000 videos); the failure was quota exhaustion, not price. Buying a $50 top-up is the zero-setup-effort stopgap.
- Rotating residential proxies actively work *against* logged-in accounts (IP changes mid-session); if one is kept, use sticky sessions (e.g., IPRoyal sticky up to 7 days per third-party comparison) or one IP per account.

### Gaps

- No direct 2025–2026 community measurement of Proxy-Cheap/NodeMaven/Evomi/Geonode success rates on TikTok vs YouTube vs Instagram specifically (belum dicek).
- Webshare static-residential tier ambiguity ($6/20 shared vs $3.80 dedicated) unresolved — needs an account/login to confirm (belum dicek).
- IPRoyal ISP price conflict ($2.70 vs $4 + VAT per IP/30d) unresolved.
- Bright Data free-tier docs contradict themselves on whether proxies draw from the 5,000 monthly credits; current behavior unclear.
- Whether any of these providers' pools include Indonesian IPs (Adrie's accounts are presumably Indonesian) was not checked — many budget pools are US/EU-heavy; country targeting may matter for TikTok/IG account trust.
- Proxyium "free proxy list" (if any exists beyond the web form) not confirmed.

## Key Question 2: Can the VPS exit through the user's home connection instead? (WireGuard/Tailscale, Cloudflare Tunnel/ZeroTier, downloader-on-home-PC)

### Takeaway
Yes — and it is the only option that is both free and structurally solves *both* problems (residential-looking home ISP IP + one stable IP per account). Tailscale's free Personal plan ($0, up to 6 users, unlimited devices, subnet routers/exit nodes/Funnel included) makes a home Raspberry Pi or any always-on home Linux box an exit node the VPS can route through over WireGuard, working even behind home CGNAT because the home side dials out. The main costs are operational: home upload bandwidth, home uptime, and the home IP changing when the router/ISP reassigns it (which itself can trip platform "changed address mid-session" checks).

### Cited Findings

**Tailscale (recommended free tunnel):**

- Personal plan: $0 forever, up to 6 users (raised from 3 in the April 2026 pricing update), unlimited user devices, and it explicitly includes subnet routers, exit nodes, MagicDNS, ACLs and Funnel; non-commercial use only — [tailscale.com/pricing](https://tailscale.com/pricing), [Tailscale pricing-update blog (2026-04-08)](https://tailscale.com/blog/pricing-v4), [Tailscale docs: free plans](https://tailscale.com/docs/account/manage-plans/free-plans-discounts). (An older docs FAQ page still says "3 users and 100 devices" — [tailscale.com/kb/1251/pricing-faq](https://tailscale.com/kb/1251/pricing-faq); the newer pricing page and blog supersede it.)
- Subnet routers: any home device running Tailscale advertises its LAN (e.g. `192.168.1.0/24`) with `tailscale set --advertise-routes=...`, IP forwarding enabled, then the route is approved in the admin console; SNAT is on by default — [Tailscale docs: subnet routers](https://tailscale.com/docs/features/subnet-routers), [Waikey VPS+NAS guide](https://www.waikey.com/knowledgebase/tailscale-private-network-vps-nas-subnet-router-exit-node).
- Exit nodes (all VPS traffic egresses through the home device's public IP): `tailscale up --advertise-exit-node` on the home box, approve in console, then on the VPS select it as exit node — [VMHeaven Tailscale exit-node guide](https://vmheaven.io/blog/guides/tailscale-exit-node-vps), [Buckhost guide](https://buckhost.com/guides/tailscale-exit-node).
- Tailscale "works through NAT and firewalls automatically… no port forwarding required" — so a CGNAT'd home connection is fine as long as the home device initiates the tunnel — [Tailscale homelab use-case page](https://tailscale.com/use-cases/homelab).
- Server caveat: disable node-key expiry for the home Pi/VPS or the device gets logged out periodically — [Buckhost guide](https://buckhost.com/guides/tailscale-exit-node).
- Cost: $0/month + one-time cost of an always-on home device if the user doesn't own one (a Raspberry Pi ~US$40–80 one-time; price belum dicek against current Indonesian retail).

**ZeroTier (alternative):**

- New free "Personal" tier: 10 devices, 1 network, non-commercial; existing legacy free accounts keep 25 nodes — [zerotier.com/pricing](https://www.zerotier.com/pricing), [ZeroTier Essential announcement](https://www.zerotier.com/blog/introducing-our-new-usage-based-pricing-model-zerotier-essential), [V2EX thread on the new free tier (2025-12-10)](https://www.v2ex.com/t/1178126). Enough for VPS + home Pi + PC, but tighter than Tailscale.

**Cloudflare Tunnel:**

- Cloudflare Tunnel is primarily an *ingress* mechanism (publish home services to the internet through the CF edge). Using it as an *egress* path for the VPS means running a proxy (e.g., an HTTP CONNECT/SOCKS proxy) on the home side and exposing it through the tunnel; the VPS then points yt-dlp/Chromium at it. Feasible and free, but the streaming/large-file behavior of a tunnel-proxied yt-dlp download was not measured here — belum dicek. (No primary source fetched in this pass; flagged as uncertain.)

**Downloader-on-home-PC (run yt-dlp/Playwright at home, serve files to the VPS):**

- Measured platform matrix from a residential IP (2026-10): YouTube 2/2 OK, TikTok 2/2 OK (needed curl impersonation), Instagram 2/2 public posts OK; from datacenter: YouTube bot-checks, TikTok has a dedicated "Your IP address is blocked from accessing this post" status — [Big Iron: where to run your media archiver](https://www.bigiron.cc/guides/where-to-run-your-media-archiver-home-ip-vs-vps-vs-seedbox).
- yt-dlp's own guidance for servers: "To keep self-hosting, run the download on a home connection, or add cookies and slow your requests down" — [ytdlp.org: works locally but not on my server](https://ytdlp.org/guides/yt-dlp-blocked-on-server).
- What works from a home IP is not unlimited: YouTube refuses after roughly 300 videos/hour without an account; the same command that works at home can still be refused if the home address itself gets hot — [raptordownloader](https://raptordownloader.com/articles/youtube-sign-in-to-confirm-not-a-bot).
- Even home connections get flagged after bursts; "an address that changes in the middle of a session" is listed as a trigger signal, with the advice "keep one stable IP per account" — [proxy302 guide](https://proxy302.com/guides/youtube-sign-in-to-confirm-youre-not-a-bot).

**Risks of the home-exit approach:**

- Home IP changes: Indonesian fixed-broadband IPs are dynamic and can be reassigned on router reboot/PPPoE reconnect (specific ISP behavior — IndiHome/Biznet/First Media — belum dicek). Each change looks to the platforms like a new address; TikTok/IG are more sensitive to sudden IP changes than YouTube — [proxy302 guide](https://proxy302.com/guides/youtube-sign-in-to-confirm-youre-not-a-bot) (signals list) — mitigation: keep the router up, accept occasional re-auth, or pin per-account cookies.
- Upload bandwidth: every downloaded video must traverse the home uplink (25–70 MB each). Indonesian home upload speeds (typically 1:10 to 1:50 asymmetry on fiber/DSL) were not measured for this user — belum dicek; this is the binding constraint on throughput, not the VPS.
- Home uptime: if the Pi/PC/router is off, Adrie's downloads stall; a VPS-side fallback (small DataImpulse top-up) degrades gracefully.
- CGNAT: fine for this direction of travel because the home device dials out to the coordination servers/VPS (Tailscale/ZeroTier are designed for it) — [Tailscale homelab page](https://tailscale.com/use-cases/homelab); but the home side has no public inbound IP, so anything that needs the *VPS* to reach *inbound* to home must use the tunnel.

### Inferences

- Best architecture for Adrie within budget: home Raspberry Pi (or any always-on home Linux box) as a **Tailscale exit node**; the VPS routes only the downloader/Playwright traffic through it (policy routing or `--proxy socks5://100.x.y.z:1080` on the Pi), keeping the VPS's own IP for everything else. Cost $0/month, one-time ~US$40–80 if a Pi is needed.
- This solves both problems better than any paid proxy: the exit IP is a genuine home ISP IP (residential class, Indonesian geo — matching the accounts' presumed locale) and it is stable per account as long as the router stays up.
- The "run the downloader on the home PC and rsync/scp files to the VPS over the tailnet" variant avoids tunnel-bandwidth double-handling for browser sessions but splits the stack (Playwright at home, orchestration on the VPS); it is operationally simpler to reason about but makes the home machine a hard dependency for every job.
- Volume limits still apply even at home (~300 videos/hour YouTube without account) — so batching + cookies + `-t sleep` remain necessary regardless of exit IP.

### Gaps

- Whether the user's Indonesian home ISP gives a static or dynamic IP, and whether it is CGNAT — belum dicek (depends on ISP: IndiHome/Biznet/First Media/etc.).
- Home uplink throughput measurement — belum dicek.
- Cloudflare Tunnel as an egress proxy path (large-file streaming behavior, SOCKS support details) — belum dicek; no primary source fetched this pass.
- Raspberry Pi current retail price in Indonesia — belum dicek.
- Whether TikTok/Instagram flag a *changing* Indonesian home IP more or less aggressively than a rotating foreign residential proxy — no direct community measurement found.

## Key Question 3: Would plain IPv6 on the VPS help avoid blocks? Do TikTok/YouTube/X treat IPv6 datacenter ranges differently?

### Takeaway
Plain IPv6 is not a reliable fix by itself: YouTube treats datacenter IPv6 ranges with the same suspicion as IPv4 (and yt-dlp maintainers even list IPv6 as a 403 cause, suggesting `--force-ipv4`). What *does* work is **IPv6 rotation** — a /64 gives ~1.8×10¹⁹ addresses, so a server can rotate its source IPv6 per request/session to escape per-address blocks; this is documented and used in production by Invidious against YouTube. Evidence for TikTok/X/Threads/Instagram treating IPv6 differently: none found — belum dicek.

### Cited Findings

- Invidious runs an "IPv6 rotator" specifically to escape YouTube blocking: "Thanks to IPv6 you can easily escape this block because there are many IP addresses in a single /64 IPv6 range (18,446,744,073,709,551,616)"; requires a provider that hands out IPv6 — [Invidious docs: Rotate your IPv6 address](https://docs.invidious.io/ipv6-rotator).
- "It is known that YouTube block datacenter and VPN IP addresses" — Invidious error docs, listed as a cause of player failures on server IPs — [Invidious docs: YouTube errors explained](https://docs.invidious.io/youtube-errors-explained).
- yt-dlp maintainers list being on an IPv6 address as one of the 403 causes and suggest `--force-ipv4`; "YouTube flags some IPv6 ranges harder than IPv4, so a machine that reaches YouTube over IPv6 can get challenged while the same connection over IPv4 passes" — [Big Iron matrix](https://www.bigiron.cc/guides/where-to-run-your-media-archiver-home-ip-vs-vps-vs-seedbox) and [ytdlp.org fix guide](https://ytdlp.org/guides/fix-sign-in-to-confirm-not-a-bot) (add `-4`).
- A proxy vendor's own datacenter IPv6: "Ours are datacenter IPv6 addresses, and YouTube is stricter with datacenter ranges than with home connections" — [111proxy yt-dlp proxy guide](https://111proxy.com/blog/yt-dlp-proxy).
- Big Iron measured: "The test connection for this guide was IPv4-only, so this wasn't measured here" — i.e., the IPv6-vs-IPv4 differential is documented but not independently re-measured — [Big Iron matrix](https://www.bigiron.cc/guides/where-to-run-your-media-archiver-home-ip-vs-vps-vs-seedbox).

### Inferences

- If the VPS already has (or can get) a public IPv6 /64 (many providers, e.g. Hetzner/Contabo-style, include one), enabling source-IP rotation for yt-dlp (`--source-address` per run, or a rotating local bind address) is a zero-cost experiment that may reduce per-IP blocks on YouTube — cheap to test, but not a guarantee, and it does nothing for TikTok/IG unless those also key on IPv6 address reputation (belum dicek).
- Because YouTube's decision also weighs PO-tokens/client signals and request volume, IPv6 rotation alone will not fix a heavily-flagged provider range; combine with cookies/impersonation.
- Practical test order for Adrie (zero cost): (1) `yt-dlp -4` vs default on the VPS; (2) if IPv6 exists, pin downloads to distinct addresses from the /64; measure success rate on 8–10 videos before/after.

### Gaps

- Whether Adrie's VPS provider actually provides IPv6 and a routable /64 — belum dicek (depends on provider).
- TikTok, X/Twitter, Threads, Instagram behavior on datacenter IPv6 ranges specifically — no source found; belum dicek.
- Whether Indonesian VPS providers hand out IPv6 at all — belum dicek.

## Key Question 4: Other alternatives — Cloudflare Workers as a proxy, changing VPS provider/region, dedicated cheap residential IPs, mobile-carrier IP (USB tethering / 4G-5G modem)?

### Takeaway
Of the "other" options, only **cheap dedicated static residential (ISP) IPs** (~$2.44–3.80/IP/month, some unlimited bandwidth) and a **mobile-carrier IP via 4G/5G modem or phone tethering on the VPS host** plausibly solve both problems; Cloudflare Workers-as-proxy is free but exits through Cloudflare's own datacenter ranges (same block class, unverified for TikTok/YouTube); changing VPS provider is whack-a-mole against burned ranges; and note the incumbent DataImpulse $50/50 GB top-up remains the cheapest per-GB stopgap.

### Cited Findings

**Cloudflare Workers as a proxy:**

- Workers Free: 100,000 requests/day per account (reset midnight UTC), 10 ms CPU time per invocation, 128 MB memory, 50 subrequests per invocation, no charge/limit for duration, **no egress charges**; Workers Paid $5/mo adds 10M requests + 30M CPU-ms — [Cloudflare Workers limits](https://developers.cloudflare.com/workers/platform/limits), [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing), [Socket Journal free-tier analysis](https://socketjournal.com/cloudflare-workers-free-tier).
- A Worker can act as an HTTP proxy (fetch-and-relay), and waiting on `fetch()` does not count against the 10 ms CPU budget — so relaying a 25–70 MB video is not obviously CPU-blocked — [Socket Journal](https://socketjournal.com/cloudflare-workers-free-tier) (CPU accounting), inference on relay feasibility.
- But the exit IP is a Cloudflare datacenter address; datacenter ranges are the class YouTube/TikTok/IG distrust — [ytdlp.org proxy guide](http://ytdlp.org/guides/yt-dlp-proxy), [Invidious error docs](https://docs.invidious.io/youtube-errors-explained). Whether Cloudflare's specific ranges are extra-flagged (or extra-trusted, given CF sits in front of many sites) for YouTube/TikTok: belum dicek.
- The 100k-requests/day cap is shared account-wide and a 1,000 req/min burst limit applies — [chengbuwan free-tier analysis](https://www.chengbuwan.com/post/cloudflare-workers-free-limits-explained) (third-party measurement write-up).

**Changing VPS provider / region:**

- Datacenter ranges "start out under suspicion" — AWS, GCP, Azure, Hetzner, DigitalOcean, Vercel functions all named as distrusted classes; "a few requests a day may get through; past a few hundred, most of them won't" — [prepublish guide](http://prepublish.ai/guides/yt-dlp-captions-blocked-datacenter-ip), [dev.to field report](https://dev.to/yyildiz/yt-dlp-works-on-my-laptop-but-not-on-my-server-heres-whats-actually-going-on-2a75).
- "A lot of those ranges are already burned because everyone and their scraper runs from them" — same dev.to report; provider-hopping is reactive: proxy IPs themselves wear out and get re-flagged within hours (issue #14899) — [hproxy yt-dlp guide](https://hproxy.com/blog/proxies-for-yt-dlp).
- No 2025–2026 evidence found that an *Indonesian* VPS region's IP ranges are treated more leniently by TikTok/YouTube than US/EU ranges — belum dicek.

**Dedicated (non-rotating) cheap residential / ISP IPs:**

- Proxy-Cheap Dedicated ISP: $2.87/IP/mo (1-month), $2.73 (3-month), $2.44 (12-month), 1 user, unlimited bandwidth, 100+ Mbps, 100+ threads; Premium tier $7.99/mo — [proxy-cheap.com ISP page](https://www.proxy-cheap.com/services/isp-proxies), [CleanProxies pricing](https://www.cleanproxies.com/blogs/proxy-cheap-pricing).
- NodeMaven dedicated ISP: $3.80 per IP per 30 days, unlimited traffic — [WebScrapingCost NodeMaven](https://webscrapingcost.com/proxies/nodemaven-pricing).
- IPRoyal ISP: from $2.70/IP/30 days (Oct 2026 figure; conflicting $4+VAT figure on another tracker) — [serpproxies IPRoyal](https://serpproxies.com/pricing/iproyal), [proxycosts IPRoyal](https://proxycosts.com/providers/iproyal).
- Bright Data shared ISP: from $1.80/IP (10 for $18/mo), 100 GB fair-use per IP — [hproxy Bright Data pricing](http://hproxy.com/blog/bright-data-pricing).
- Webshare static residential: from 20 IPs at $6/mo (250 GB included) — [hproxy Webshare pricing](https://hproxy.com/blog/webshare-pricing).
- These are "real ISP" addresses (static residential = hosted inside ISP ASN space), which is the class that clears datacenter-based distrust on YouTube/Instagram per the yt-dlp evidence — [ytdlp.org guide](https://ytdlp.org/guides/fix-sign-in-to-confirm-not-a-bot), [issue #10669](https://github.com/yt-dlp/yt-dlp/issues/10669). TikTok-specific success with ISP IPs: belum dicek.
- Whether these providers offer *Indonesian* ISP IPs (matching Adrie's account locale) — belum dicek; Proxy-Cheap states "country and ISP level targeting" on its ISP plans — [proxy-cheap.com ISP page](https://www.proxy-cheap.com/services/isp-proxies).

**Mobile-carrier IP (4G/5G modem or USB tethering on the VPS host):**

- Mobile proxies are the platform-recommended class for social account management: DataImpulse's own help page says mobile proxies have "higher trust score reduces the risk of account bans" for social media account management — [DataImpulse help](https://help.dataimpulse.com/en/articles/15931005-pricing-and-plans-how-to-choose-the-right-one).
- Provider mobile-proxy pricing for comparison: DataImpulse mobile $2/GB (min $5/2.5 GB) — [DataImpulse help: minimum payment](https://help.dataimpulse.com/en/articles/15930995-minimum-payment-and-plan-sizes-explained); Proxy-Cheap rotating mobile $5.99/GB flat — [CleanProxies](https://www.cleanproxies.com/blogs/proxy-cheap-pricing); NodeMaven mobile from $2.20–5/GB — [WebScrapingCost](https://webscrapingcost.com/proxies/nodemaven-pricing).
- A physical alternative: plug an Indonesian prepaid 4G/5G modem (or tether the VPS host to a phone) and route the downloader traffic through the carrier CGNAT egress. Indonesian prepaid data tariffs (Telkomsel/Indosat/XL/xl-axis, ~tens of thousands of rupiah for tens of GB) — belum dicek against current prices; one-time modem dongle cost — belum dicek.
- Mobile egress is CGNAT-shared and changes on reconnect, so it does not give per-account IP stability; it trades the datacenter-block problem for a shared-IP-volume problem — inference from CGNAT behavior + [proxy302 signals list](https://proxy302.com/guides/youtube-sign-in-to-confirm-youre-not-a-bot).

**Non-proxy mitigations that reduce how much proxy Adrie needs (relevant to every option above):**

- Pass browser cookies (after solving any captcha in a real browser) — the documented fix for TikTok's challenge page and Instagram's login wall — [yt-dlp issue #14141](https://github.com/yt-dlp/yt-dlp/issues/14141), [issue #9722](https://github.com/yt-dlp/yt-dlp/issues/9722), [yt-dlp wiki FAQ](https://github.com/yt-dlp/yt-dlp/wiki/FAQ).
- YouTube PO-token problem: without a Proof-of-Origin token some clients are refused; the yt-dlp PO-Token Guide (updated July 2026) covers providers; clients `tv`, `web_embedded`, `android_vr` reportedly need no token, though all were still refused from a flagged datacenter address in one 2026-12-21 test — [111proxy guide](https://111proxy.com/blog/yt-dlp-proxy), [raptordownloader test](https://raptordownloader.com/articles/youtube-sign-in-to-confirm-not-a-bot), [yt-dlp wiki PO-Token-Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide).
- Slow down (`-t sleep`) and avoid bulk bursts; datacenter refusals are volume-dependent ("an address that was fine yesterday is challenged after enough requests") — [Tornado API blog](https://tornadoapi.io/blog/sign-in-to-confirm-you-are-not-a-bot), [pipefetch](https://pipefetch.com/guides/yt-dlp-sign-in-to-confirm-not-a-bot).

### Inferences

- Ranked fit-for-Adrie (cost vs solving both problems):
  1. **Home exit via Tailscale ($0/mo)** — solves both; operational caveats (uptime, uplink, IP reassignment).
  2. **1–2 dedicated ISP IPs (~$2.5–4/IP/mo, unlimited bandwidth on Proxy-Cheap Dedicated)** — solves both if the IP's country/ASN matches the accounts; best paid option.
  3. **DataImpulse $50 top-up ($1/GB, never expires)** — solves the quota outage immediately, keeps the rotating-IP inconsistency problem; use sticky sessions per account if the provider supports it.
  4. **4G/5G modem egress** — solves datacenter block, partially solves consistency; needs Indonesian tariff check (belum dicek).
  5. **IPv6 rotation on the VPS ($0)** — free experiment, partial help on YouTube only.
  6. **Cloudflare Workers proxy ($0)** — probably does not solve the block (CF = datacenter class); only worth testing for API-ish traffic, not video streams.
  7. **VPS provider change** — weakest; burned-range whack-a-mole.
- A hybrid is realistic: home exit as primary + a small DataImpulse balance as fallback when the home line is down (graceful degradation per repo convention), and ISP IPs later if per-account stability becomes critical.

### Gaps

- Cloudflare Workers' actual success rate against YouTube/TikTok/Instagram endpoints in 2025–2026 — belum dicek (no measurement found).
- Current Indonesian prepaid data tariffs and USB-modem one-time cost — belum dicek.
- Availability of Indonesian-geo ISP IPs from Proxy-Cheap/NodeMaven/IPRoyal/Webshare — belum dicek.
- Whether any cheap ISP pool's ASN is itself burned on TikTok (ISP ≠ automatically trusted by TikTok's heuristic) — belum dicek.
- Threads (Meta) specific blocking behavior — no source found; assumed similar to Instagram, belum dicek.

## Key Question 5: For each option, does it solve BOTH "datacenter IP blocked" and "account looks like it changes IP constantly"?

### Takeaway
No single free option solves both perfectly; the two that do (by design) are the **home-connection exit** (free, but home-IP reassignment and uptime caveats) and **dedicated static residential/ISP IPs** (~$2.5–4/IP/month, some unlimited bandwidth). Rotating residential proxies solve the block but worsen the changing-IP problem; datacenter-class free tiers solve neither.

### Cited Findings

- The "changing IP" problem is real for platforms: a sudden change of address mid-session is a listed bot-check signal, with the advice "keep one stable IP per account and sign in from the same browser profile" — [proxy302 guide](https://proxy302.com/guides/youtube-sign-in-to-confirm-youre-not-a-bot).
- Rotating pools change IP between requests/jobs; per-job sticky lines are recommended instead, and even those wear out (check vanishes/returns within hours, issue #14899) — [hproxy yt-dlp guide](https://hproxy.com/blog/proxies-for-yt-dlp).
- IPRoyal supports sticky sessions up to 7 days (third-party comparison) — [buyproxy.org](https://www.buyproxy.org/compare/iproyal); DataImpulse's product page advertises "rotate or stay sticky" on its residential pricing site — [dataimpulse.ai/pricing](https://dataimpulse.ai/pricing) (sticky duration belum dicek).
- Static ISP IPs are by definition one fixed address per account — [proxy-cheap.com ISP page](https://www.proxy-cheap.com/services/isp-proxies), [WebScrapingCost NodeMaven](https://webscrapingcost.com/proxies/nodemaven-pricing).
- Home IP stability: stable while the router/PPPoE session persists; reassignment on reboot/ISP events is the failure mode (Indonesian ISP specifics belum dicek) — see Q2 findings.
- Datacenter free tiers (Webshare free 10 proxies) are the same IP class as the VPS, so neither problem is solved — [webshare.io/pricing](https://www.webshare.io/pricing) + [issue #9722](https://github.com/yt-dlp/yt-dlp/issues/9722).

### Summary matrix (evidence-backed cells only)

| Option | Cost | Solves "datacenter blocked"? | Solves "IP changes constantly"? | Key evidence |
|---|---|---|---|---|
| Webshare free tier (10 DC, 1 GB/mo) | $0 | ❌ (still datacenter) | ✅ (static per proxy) but moot | [webshare pricing](https://www.webshare.io/pricing), [ytdlp.org](http://ytdlp.org/guides/yt-dlp-proxy) |
| Proxyium | $0 | ❌ (DC exits, no API endpoint, big files cut) | ❌ (shared) | [Shifter review](https://shifter.io/web-proxy/reviews/proxyium), [Emadar](https://emadar.com/proxyium-review-features-security-and-alternatives) |
| Cloudflare Workers proxy | $0 (100k req/day) | ❓ probably ❌ (CF = DC class) — belum dicek | ✅ (CF egress stable-ish) | [CF limits](https://developers.cloudflare.com/workers/platform/limits), [Invidious](https://docs.invidious.io/youtube-errors-explained) |
| DataImpulse top-up (rotating) | $50 / 50 GB, $1/GB, no expiry | ✅ | ❌ unless sticky used | [dataimpulse.com](https://dataimpulse.com/residential-proxies), [hproxy](https://hproxy.com/blog/proxies-for-yt-dlp) |
| Rotating residential w/ sticky (IPRoyal ≤7d) | $7.35/GB min | ✅ | ⚠️ partial (sticky ≤7d) | [iproyal pricing](https://iproyal.com/pricing/residential-proxies/), [buyproxy](https://www.buyproxy.org/compare/iproyal) |
| Decodo PAYG | $4/GB + 3-day/100 MB trial | ✅ | ❌ unless sticky | [decodo pricing](https://decodo.com/proxies/residential-proxies/pricing), [Decodo LP](https://decodo.com/lp/residential-proxies-discount-bf2025) |
| Proxy-Cheap rotating | ~$1.20–1.50/GB (sale) | ✅ (claimed) — TikTok specifics belum dicek | ❌ unless sticky | [ProxyRanks](https://proxyranks.com/providers/proxy-cheap) |
| **Dedicated ISP IP (Proxy-Cheap $2.87/mo unlimited; NodeMaven $3.80/30d; IPRoyal ~$2.70–4/30d)** | ~$2.5–4/IP/mo | ✅ (residential ASN class) | ✅ (fixed IP) | [proxy-cheap ISP](https://www.proxy-cheap.com/services/isp-proxies), [WebScrapingCost](https://webscrapingcost.com/proxies/nodemaven-pricing), [serpproxies](https://serpproxies.com/pricing/iproyal) |
| Webshare static residential (20/$6, 250 GB) | $6/mo | ✅ | ✅ | [hproxy](https://hproxy.com/blog/webshare-pricing) |
| **Home exit via Tailscale exit node/subnet router** | $0 (+ Pi one-time) | ✅ (home ISP IP, local geo) | ✅ mostly (changes on reboot/ISP reassign; ~300 vid/hr YouTube cap) | [tailscale pricing](https://tailscale.com/pricing), [Big Iron](https://www.bigiron.cc/guides/where-to-run-your-media-archiver-home-ip-vs-vps-vs-seedbox), [raptordownloader](https://raptordownloader.com/articles/youtube-sign-in-to-confirm-not-a-bot) |
| Downloader on home PC + file sync to VPS | $0 | ✅ | ✅ | [ytdlp.org server guide](https://ytdlp.org/guides/yt-dlp-blocked-on-server), [Big Iron](https://www.bigiron.cc/guides/where-to-run-your-media-archiver-home-ip-vs-vps-vs-seedbox) |
| IPv6 rotation on VPS | $0 | ⚠️ partial (YouTube documented; others belum dicek) | ⚠️ (rotates by design; can pin per account) | [Invidious IPv6 rotator](https://docs.invidious.io/ipv6-rotator), [ytdlp.org](https://ytdlp.org/guides/fix-sign-in-to-confirm-not-a-bot) |
| 4G/5G modem / phone tethering on VPS host | Indonesian tariff belum dicek + dongle one-time | ✅ likely (mobile ASN, "higher trust" per DataImpulse help) | ⚠️ (CGNAT IP changes on reconnect) | [DataImpulse help](https://help.dataimpulse.com/en/articles/15931005-pricing-and-plans-how-to-choose-the-right-one) |
| Change VPS provider/region | $0 (migration effort) | ⚠️ whack-a-mole; ranges burn | ✅ (fixed) | [dev.to report](https://dev.to/yyildiz/yt-dlp-works-on-my-laptop-but-not-on-my-server-heres-whats-actually-going-on-2a75), [issue #14899 via hproxy](https://hproxy.com/blog/proxies-for-yt-dlp) |

### Inferences

- The matrix confirms the strategic answer: **stop buying rotating residential GBs for account-based work**. Rotating pools fight the block problem but feed the changing-IP problem. Adrie's accounts need either a stable home IP (free) or a stable cheap ISP IP (~$3/IP/mo).
- Keep a tiny rotating-residential balance (DataImpulse $50) purely as fallback for the days the home line is down, and use sticky sessions so fallback downloads don't churn IPs per request.
- Whatever the exit is, layer the free mitigations (cookies after captcha-solve, `-t sleep`, client/impersonation options) — they reduce how fast any single IP burns out and are required even on home connections.

### Gaps

- TikTok's tolerance of ISP-class (vs true residential) IPs — the captcha heuristic is not documented by TikTok; belum dicek.
- Sticky-session duration and per-account IP pinning capabilities of DataImpulse/Proxy-Cheap/NodeMaven dashboards — belum dicek (docs not fetched this pass).
- Real-world ban-risk of running logged-in TikTok/IG accounts from a shared CGNAT mobile IP or a shared ISP IP (up to 3 users on Proxy-Cheap Basic) — belum dicek.
