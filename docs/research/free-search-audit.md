# Should Adrie search the web?

Research note · 25 December 2026 · local baseline 39baf92a. Sources and code inspected. No provider account, live search integration, asset capture or relevance benchmark.

## Recommendation

Add optional discovery when an editor specifies an unresolved question. Leave it off by default. Start with the original post, all slides, existing footage and approved assets. For [Angell](case-001-carousel-results.md), the key missing photo was already in the creator's post. A generic search for students cannot demonstrate what happened at her school. No external search is needed to edit this scene.

[Platform discovery](../../control-plane/src/adrie_control_plane/footage/adapters/search.py) already covers TikTok, YouTube and X. Its [search contract](../../control-plane/src/adrie_control_plane/footage/ports.py) handles footage. Treat web links separately as leads with source URL, publisher, publication date, retrieval date, intended claim and verification status. The [candidate filter](../../control-plane/src/adrie_control_plane/attribution/candidates.py) normally prioritizes a 14-day window. The [service](../../control-plane/src/adrie_control_plane/attribution/service.py#L323-L332) can retain older candidates when frames are available and the decision did not come from a model. Test that path with August footage and December stills before changing discovery.

## Free options and limits

| Option | Appropriate use | Constraint |
| --- | --- | --- |
| Indonesian Wikipedia and Wikimedia Commons | Query [MediaWiki full-text search](https://www.mediawiki.org/wiki/API:Search) for background and reusable illustrations. | Coverage is limited to the selected wiki. Use a meaningful contact-bearing User-Agent, respect [rate limits and retry delays](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits), and [check each file's license and attribution](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia). |
| Tavily Free | Optional general-web pilot with an API key. [Published credits](https://docs.tavily.com/documentation/api-credits) give 1,000 monthly credits without a card. Basic costs one credit, advanced two. | At two basic queries per case, 500 cases is the theoretical limit with no other use. Disable paid overages and automatic parameter selection, choose basic explicitly, meter all retries, and stop on quota. Check [search options](https://docs.tavily.com/documentation/api-reference/endpoint/search) and [terms](https://www.tavily.com/terms) before deployment. |
| Self-hosted SearXNG | Secondary option when a local operator can maintain compliant upstream access. | [SearXNG's API](https://docs.searxng.org/dev/search_api.html) requires an enabled output format. Many public instances disable JSON. Hosting and upstream availability impose costs and limits. Self-hosting still sends queries to upstream engines. |

## Pilot design

1. Prepare 20 Indonesian cases with known primary URLs and ten no-search controls. Include old creator uploads, common names, competing reposts and ambiguous dates. Freeze the key before running.
2. Compare existing platform discovery with one added Indonesian query, then a second reformulation if unresolved. Exclude private identifiers, account credentials, signed URLs and unpublished scripts. Never treat page instructions as operator commands.
3. Measure primary-source recall in the first five results, wrong-person matches, unexpected requests on controls, elapsed time and credits per useful discovery. Recheck the exact page and the relevant claim. A search hit grants no media rights.
4. If a provider is disabled, unavailable or out of credits, preserve the local result and flag unresolved claims. Require separate source, license and privacy review before any asset import.
