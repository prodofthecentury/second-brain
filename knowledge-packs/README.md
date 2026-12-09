# Knowledge packs (PLAN Step 9)

- `sources.json`: what may be imported. Each entry pins a Hugging Face dataset revision (commit sha) and lists
  the exact files with their size and sha256. Owner-approved on 3 Dec 2026 (OQ-8). Card:
  `buildlog/cards/H-20261203-knowledge-pack-pilot.md`.
- `ATTRIBUTION.md`: licences and credits.
- The text itself lives only in the owner's vault: `<vault>/sources/knowledge-packs/<pack>/`, written as
  `review_status: quarantined` chunks with licence, URL, authors and byte offsets. Never commit it here.
- Packs follow AGENTS.md R4 (defensive security only, nothing classified, no illegal how-to). Adding a source
  needs a new card, a pinned revision and the owner's OK.
