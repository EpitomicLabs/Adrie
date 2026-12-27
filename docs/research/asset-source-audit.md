# Reusable visual and sound assets for Adrie

Research only · 2026-12-25 · [Angell revision](case-001-carousel-revision.md)

## Recommendation

Start with a small, reviewed collection that works offline. Expand discoverable metadata separately from the files Adrie may embed, modify or redistribute. Track permission for each operation. A search result alone does not establish permission. No assets, license archives or account data were retrieved for this study. Source counts below come from publishers.

## Sources and boundaries

| Source | What it offers | How to use it |
| --- | --- | --- |
| [Open Doodles](https://www.opendoodles.com/about) | The creator releases the illustrations under CC0 for reuse and modification. | Build original reaction layouts from selected drawings and Indonesian captions. Keep the original creator and source link for provenance. |
| [Untamed Pixels](https://untamedpixels.itch.io/gamesoundeffects) | The publisher offers 800 effects in a free pack and reports CC0 terms. Examples include cloth, paper, footsteps and short interface sounds. | Candidate for a manual pack import. Verify the included LICENSES.txt against each contributing source before enabling files. Exclude music and unverified entries. |
| [The Met Open Access](https://github.com/metmuseum/openaccess) | A free CSV with more than 470,000 collection records. Images are excluded from that dataset. | Search descriptions locally for visual analogies. Check the actual image for the museum's CC0 mark before acquiring it. Keep an object ID and credit. |
| [Smithsonian Open Access](https://github.com/Smithsonian/OpenAccess) | The institution publishes over 11 million metadata records, including bulk distribution options. | Consider selected museum units only after measuring relevance. Count records separately from usable images. |
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reuse) | File-specific terms including attribution, share-alike and public domain. | Inspect the file page, creator, permitted derivatives and other rights. Generate the [credit line](https://commons.wikimedia.org/wiki/Commons:Credit_line) from reviewed fields. Route share-alike and unclear cases to review. |
| [Freesound](https://freesound.org/docs/api/terms_of_use.html) | Free API access is limited to noncommercial use. Commercial access requires an agreement independent of each recording's license. | Keep commercial API use disabled without an agreement. The [terms](https://freesound.org/help/tos_api/) prohibit scraping and building a similar database. Do not mirror the service. |
| [GIPHY](https://developers.giphy.com/docs/api/best-practices/) | Standard integration rules restrict local storage of assets, responses and URLs, proxying and mixed results. | Exclude from local ingestion and offline video export by default. Do not treat popular GIFs as licensed meme templates. |
| [Sonniss GDC agreement](https://sonniss.com/gdc-bundle-license/) | Version 2 permits commercial synchronization without credit and restricts supplying effects as assets, AI development and training. Terms depend on download date. | Keep out of the shared catalog and AI development experiments without explicit permission. A rendered video and an editable project containing raw files have different licensing needs. |

[CC0](https://creativecommons.org/publicdomain/zero/1.0/) generally permits commercial adaptation without credit. Check privacy, publicity, trademarks, author authority and endorsement risks separately. A public post should remain bound to its case unless broader reuse is documented.

## Fit with the existing library

[Project asset registration](../../control-plane/src/adrie_control_plane/application/sfx_library.py) already copies library media into a project and reuses ready items by checksum. Its [provenance constant](../../control-plane/src/adrie_control_plane/application/editor_asset_uploads.py) identifies a Studio upload. Keep a server-side rights record linked to the source and checksum through export. The same bytes can arrive under different agreements. Preserve the [locator-free client boundary](../../control-plane/src/adrie_control_plane/domain/editor_assets.py).

1. Record source item, creator, original page, acquisition date, license URL and version, evidence, attribution, allowed operations, review status and takedown status. Keep uncertain assets unavailable to automatic rendering.
2. Annotate editorial intent, Indonesian synonyms, emotion, context to avoid, intensity and last use. For SFX store transient offset, tail duration and measured level. Separate visual reactions from factual evidence and music from effects.
3. Retrieve approved local matches first. When coverage is poor, show a small set of source links for review if the provider permits it. Retain only permitted metadata. Export credits and exclude files lacking redistribution rights from editable bundles.
4. Pilot 30 reaction layouts and 60 reviewed nonmusical effects. Judge useful matches among the first three, false associations, repeated use, rights failures and cases where silence or the original image wins. Expand by missed editorial needs before expanding by file count.

For Angell, compare the silent reveal against one short, restrained accent after the role becomes visible. Keep the creator's own filtered picture for the joke. Avoid added crowd reactions or applause that could imply endorsement. This is an experiment design, with no listener results.
