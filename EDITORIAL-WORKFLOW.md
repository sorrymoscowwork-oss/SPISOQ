# SPISOQ editorial workflow

## What runs automatically

- `SPISOQ editorial discovery` checks the 20 configured RSS/Atom feeds each day.
- The schedule fires at 07:00 and 08:00 UTC; `scripts/discover.py` proceeds only when the local time is 10:xx in `Africa/Cairo`. This handles Cairo's seasonal UTC offset without publishing twice.
- New and recent feed entries are deduplicated into `data/candidates.json`, with source tier, region, date and feed metadata. The queue is discovery material, not approved editorial content.
- No generative AI API is called. The workflow cannot write, translate, fact-check or approve stories automatically.

## Editorial approval and publishing

1. Review `data/candidates.json`, starting with A-tier candidates, then B and C.
2. Open the original reporting and verify the facts. Look for an independent corroborating source where possible.
3. Choose one distinctive story. Reject duplicates, generic announcements and weakly sourced claims.
4. Create `data/articles/<slug>.json` using the existing article schema: metadata plus `translations` for `en`, `ru`, `fr`, `it`, `de`, and `es`. Write original SPISOQ copy; do not translate or reproduce a full source article.
5. Keep the publication text-only. Do not add photographs, illustrations, thumbnails, image embeds or image backgrounds.
6. Commit and push the article JSON. GitHub Actions builds its static article page and updates `data/articles-index.json`; GitHub Pages serves the result.

## Local commands

```sh
python3 scripts/discover.py
python3 scripts/build_site.py
```

The discovery script can be forced during local testing with `FORCE_DISCOVERY=true python3 scripts/discover.py`.

## Format policy

SPISOQ is a text-only publication. Do not add photographs, illustrations, thumbnails, image embeds, image backgrounds or other editorial imagery. The SPISOQ wordmark is the only graphic brand asset. On the homepage, the full lead story card and each archive card are clickable and open the corresponding article.
