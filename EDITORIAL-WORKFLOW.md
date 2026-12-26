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


## Mandatory topic rotation (56 distinct editorial lanes)

- Read `data/editorial-policy.json` and its `topic_rotation` taxonomy before selecting a story. The taxonomy contains 56 distinct primary topics across SPISOQ's editorial scope.
- Review at least the last 30 published editions and classify each by its real dominant subject. Keep a rolling topic ledger in the run notes.
- Every article must have exactly **one** primary topic. In the current article JSON schema, put that single topic in `category`; never concatenate broad tags such as `Music · Technology · Archives`.
- Never repeat the same primary topic on consecutive days or the same broad subject family on consecutive days. Do not repeat an exact primary topic within 30 days. Avoid repeating a broad family for at least 3 editions and aim for 5 days between family repeats.
- Treat related themes as one family for rotation (for example music/sound/audio; film/cinema/moving image; fashion/streetwear/textiles; technology/AI/computing; museums/exhibitions/archives/heritage). Do not evade rotation by changing a label while retaining the same central subject.
- Cross-cutting words such as archives, technology, culture, memory, platforms and sound are not default primary topics. Classify by what the story is fundamentally about, not by a secondary method, context or keyword.
- If the first candidate repeats a recent family, continue research across other topics, regions, specialist sources and institutions until a strong alternative is found. Daily publication remains mandatory; do not fill the slot with weak or fabricated content.
- The 56 topics are a coverage map, not a quota that justifies weak stories. Over a rolling 56-day period, seek broad coverage where genuinely newsworthy and verifiable stories exist.
- Before committing, check the proposed primary topic and family against recent editions. If it violates rotation, reject the candidate and select another story.
