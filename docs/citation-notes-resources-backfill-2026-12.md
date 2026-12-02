# Citation notes: resources-backfill-2026-12

Third pass, 3 December 2026, NZDT: a further accuracy pass by the same author that re-opened each source again after the earlier two passes (and corrected some of their errors, listed in the "Corrections" section at the end). For every figure used in the pack or the design addendum, this file records what was opened, the exact comparison the source makes, and whether the figure was used. Figures that were seen but not used are listed so they are not silently reused.

No figure in the pack is a measurement of hermes3:3b or of this repo.

## How the third pass was done

Each figure below was re-opened on the live Hugging Face or GitHub page, in the raw card README, in the Hugging Face Hub API or dataset-viewer size JSON, or in a raw repository file. Dataset dumps were not downloaded. Where a page showed more than one total, both are named. A claim that could not be re-opened is marked `unchecked`.

## common-pile/stackexchange

Opened: https://huggingface.co/datasets/common-pile/stackexchange (page, raw card README, and API `https://huggingface.co/api/datasets/common-pile/stackexchange`, plus the dataset-viewer size and first-rows endpoints, on 3 Dec 2026 NZDT).

| Figure | Where on the source | What the source is comparing or counting | Used? |
|---|---|---|---|
| 33,415,400 documents | Card section "Dataset Statistics", column "Documents" | Author-stated document count for this raw dump (not the filtered `stackexchange_filtered` variant, which the card says has 30,987,814 documents / 89.7 UTF-8 GB on its own README) | Yes, as the document count |
| 103.7 UTF-8 GB | Same table, column "UTF-8 GB" | Uncompressed UTF-8 text size of those documents, not the hosted tarball size | Yes, labelled as UTF-8 GB |
| 39.2 GB | Page footer "Total file size" | Hosted file size of the dataset repo, not the UTF-8 total | Yes, labelled as hosted / "Total file size" |
| 30,379,786 | Page "Estimated number of rows" (also `estimated_num_rows` in the dataset-viewer size endpoint) | A Hub estimate, not the Dataset Statistics table | No, not used as the document count; recorded as a disagreement |
| 1,258,633 | Page "Number of rows" | Rows in the first-5 GB dataset viewer, not the full dump (the viewer heading said it was showing the first 1.26M of ~30.4M) | No |
| Per-document `metadata.license` | Card Description | Licence stored per example, not a single dataset-wide SPDX on the card | Yes |
| Sample CC BY-SA 3.0 and 4.0 URLs | First rows of the dataset viewer on the same card (`3dprinting.meta.stackexchange.com`) | Those rows only; not a census of all licences | Yes, as examples only |
| 568,802,285 B for the seven named sites; 574,042,500 B with their `.meta` files | Hub tree API for `common-pile/stackexchange`, summed over the site directories electronics, mechanics, diy, engineering, arduino, robotics, and materials, and again with each site's `.meta` directory | Hosted file size of those shards, not UTF-8 text and not the full 39.2 GB dump. The datasets bot's "about 650 MB" figure was that bot's own estimate (its chat message at 03:38:16 NZDT) and is not used | Yes, as the site-filtered hosted size |
| Site directory names (electronics, mechanics, diy, engineering, arduino, robotics, materials, reverseengineering, …) | API `siblings` list, 835 file entries (including `.gitattributes`) under 366 top-level names, 3 Dec 2026 | Hub file paths, not download sizes | Yes, as names only |
| arXiv 2506.05209 | Card citation / tags | The Common Pile paper this dump belongs to | Yes, as a citation only (the paper body was not re-read for this pack; any claim about its content is `unchecked`) |

Stack Overflow Help "What is the license for the content I post?" (https://stackoverflow.com/help/licensing) was opened for background: CC BY-SA 2.5 before 2011-04-08 UTC, 3.0 from then up to but not including 2018-05-02 UTC, 4.0 on or after 2018-05-02 UTC. That page is not a count of rows in this dump and is not used as a dataset statistic.

## common-pile/libretexts_filtered

Opened: https://huggingface.co/datasets/common-pile/libretexts_filtered, its raw card README, the API, and the dataset-viewer size and first-rows endpoints, 3 Dec 2026 NZDT.

| Figure | Where | Comparison | Used? |
|---|---|---|---|
| 40,049 documents | Dataset Statistics table, and "Number of rows: 40,049" | Same count in both places for this filtered dump | Yes |
| 3.6 UTF-8 GB | Dataset Statistics, column "UTF-8 GB" | The card's stated text size. It does not agree with the Hub dataset-viewer size endpoint for the same dataset (`num_bytes_original_files` 115,037,937; `num_bytes_memory` 386,771,581; `partial` false). Unreconciled | Yes, labelled as the card's figure, with the disagreement stated |
| 115 MB | Hub page "Total file size" (matches `num_bytes_original_files` 115,037,937) | Hosted files, not 3.6 GB | Yes, labelled as total file size |
| "over 3,000 open-access textbooks" | Description | Size of the LibreTexts catalogue the collectors started from, not the 40,049 document count | Yes, clearly as a catalogue figure |
| Example CC BY 4.0 on an Illustrative Mathematics row | Viewer first row (metadata `author`, `license`) | One document, not the whole set | Yes, as one example |
| Included licence classes: public domain, CC BY, CC BY-SA, GFDL | Description (inclusion rule) | What the collectors *kept*, not a count per class | Yes, as the stated inclusion rule |

## wikimedia/wikipedia

Opened: card https://huggingface.co/datasets/wikimedia/wikipedia (page and raw card README) and API `cardData.dataset_info` / `cardData.license`, plus the dataset-viewer size endpoint, 3 Dec 2026 NZDT.

| Figure | Where | Comparison | Used? |
|---|---|---|---|
| 241,787 examples; download_size 156,885,218; dataset_size 291,254,232 | `dataset_info` entry `config_name: 20231101.simple`, split `train` | That config only, dump dated 20231101 | Yes, for the Simple English candidate |
| 6,407,814 examples; download_size 11,630,929,031; dataset_size 20,200,062,385 | `dataset_info` entry `20231101.en` | English dump, not Simple English | Yes, only as the reason not to ingest English first |
| "6.4 million samples in the `20231101.en` split" | Card visualization caption | Same English split; 6,407,814 rounded to 6.4 million | Checked; matches. The exact integer is preferred in the pack |
| licence tags `cc-by-sa-3.0`, `gfdl` | API `cardData.license` | Dataset card metadata tags | Yes |
| "Licensing Information" section: GFDL and CC BY-SA 3.0 for all original text; some text possibly CC only; some authors' text under additional licences or public domain | Raw card README, section "Licensing Information" | The card's own licence statement. An earlier draft said this section was empty; that was wrong | Yes, paraphrased. Wikimedia's current site footer is not compared |
| 71.8 GB and 61,614,907 near the page footer | Hub page "Total file size" and "Number of rows" fields (and the whole-dataset dataset-viewer size: 71,791,889,649 bytes, 61,614,907 rows, 323 configs) | Totals for the whole dataset across all language configs, not Simple English alone | No, not used |

## gaia-benchmark/GAIA

Opened: https://huggingface.co/datasets/gaia-benchmark/GAIA (page text; the raw README is not readable without access) and API, 3 Dec 2026 NZDT.

| Figure | Where | Comparison | Used? |
|---|---|---|---|
| "more than 450" questions | Card prose | Author wording, not a counted table total | Yes, quoted as "more than 450" |
| 3 levels; public dev/validation vs private-answer test | Card prose | Split design of the benchmark, not a score | Yes |
| 110 MB | Hub page "Total file size" | Hosted size | Yes |
| No licence stated | Card text and API `cardData` / `tags` | Absence of a licence field, not a permissive licence | Yes, stated as "no licence stated" |
| arXiv 2311.12983 | Card / tags | The GAIA paper; body not re-read for figures | Yes, as a citation |
| gated; do not reshare in a crawlable format | Card prose | Access policy | Yes |

No leaderboard scores were copied.

## google/physical-engineerings-last-exam

Opened: https://huggingface.co/datasets/google/physical-engineerings-last-exam (page text; the raw README is not readable without access) and API, 3 Dec 2026 NZDT.

| Figure | Where | Comparison | Used? |
|---|---|---|---|
| 29-task public dev set of an 85-task benchmark | Opening prose | Dev vs full benchmark | Yes |
| Discipline table: 10/4, 18/9, 27/9, 30/7 | "Benchmark disciplines" table, columns "Benchmark tasks" and "Dev tasks" | Per-discipline counts, not scores | Yes. Arithmetic check: 10+18+27+30 = 85; 4+9+9+7 = 29, matching the stated totals |
| 6-hour agent time limit; grade 0 to 1 | Opening prose | Task rules, not a result | Yes |
| 12 checks, 14 rubric, 3 checks-judge | Opening prose | Grading-mode counts for the 29 dev tasks | Yes. Arithmetic check: 12+14+3 = 29 |
| CC BY 4.0 | Card "License" section | Dev tasks as released on that card | Yes |
| 956 MB | Hub page "Total file size" | Hosted size | Yes |
| Access form terms: no training / fine-tuning / distilling; no exposure to a model while it is evaluated on PLE; no redistribution | API `extra_gated_fields` (checkbox labels) | Terms of access, not a licence | Yes, paraphrased |
| "mean reward over the 29 dev tasks"; "average 3 runs" | Leaderboard prose | How *their* reported scores are aggregated (mean over 29, then average of 3 runs) | The protocol was noted; no model score was copied |
| arXiv:2610.30537 | Citation block | The PLE paper | Yes, as a citation |

## Fable, UltraTerminal, and other skipped datasets

Opened the Fable card README (raw) and API; UltraTerminal card and API; API for the other skipped sets. None downloaded.

| Figure | Source | Comparison | Used? |
|---|---|---|---|
| 10,000 traces; generated by Fable 5.1 at max reasoning effort | Fable README "Dataset Description" | Size and generator of this set, not a comparison to another set | Yes, in the skip chunk |
| Table: 10,000 traces; ~500,000,000 tokens; 1.97 GB; 197 KB average; ~50,000 tokens average | Fable "Dataset Statistics" table | Author table for this set. "~" marks token totals as approximate. This pack does not recompute 10,000 × 197 KB against 1.97 GB | Yes, as table figures, with the tildes kept |
| 2,597 rows; 1.14 GB | UltraTerminal page "Number of rows" / "Total file size" (the card also says "2,597 runnable agent tasks") | Hosted catalogue size | Yes |
| `cyber` split: 1,000 tasks (610 Cedar and 390 OpenFGA policy reviews) | UltraTerminal "What's inside" table | Authorization-policy review tasks, not offensive material | Yes, described in the skip chunk |
| 2,382 of 2,597 tasks with a pinned image; 215 with only a Dockerfile | UltraTerminal "Harbor format" section | Image-pinning coverage, not a quality score | Yes |
| Coding licence counts 525 MIT, 209 BSD-3-Clause, 110 Apache-2.0, 41 BSD-2-Clause | UltraTerminal "Licences" section | Coding-pool licence breakdown, not the whole 2,597 | Mentioned only as "mixed per-task licences" in the pack; the four counts are recorded here and were not used as a total of all tasks (525+209+110+41 = 885, which is not 2,597) |
| 3,263 train examples; 296,407,746 train `num_bytes` | ThreeJS API `dataset_info` default config, train split | Train split only. The validation split was present in the JSON but was truncated in the first printout and was **not** re-used without a complete value | Yes, train only |
| Size category `10B<n<100B` | cyber-security API `cardData.size_categories` | Card-data size category. The Hub-computed tag on the same dataset is `size_categories:n<1K`, which disagrees | Yes, as a card-data category, with the disagreement stated |
| CC BY-NC-4.0 | HABI-12K API licence | Dataset licence tag | Yes |
| nvidia-av-dataset / `license: other` | PhysicalAI-AV API | Custom licence; no size from a statistics table was used | Yes, licence only |
| Pretty name "PhysicalAI Human-1M — 100K hours"; "100,000 hours" for the open-source subset | PhysicalAI-Human API `pretty_name` and card header block | Card wording, not a table re-totalled here | Yes, attributed to the card wording |
| Multi-sensor driving data (camera, LiDAR) | PhysicalAI-Autonomous-Vehicles card text | Modality only; the card's hour and clip totals were not used | Yes, as modality |

## ui-ux-pro-max-skill

Opened: GitHub repo API, `LICENSE`, `skill.json`, README.md, the repository tree, and the data files `catalog-summary.json`, `styles.csv`, `colors.csv`, `typography.csv`, `ux-guidelines.csv`, `charts.csv`, `products.csv` and `ui-reasoning.csv`, 3 Dec 2026 NZDT, from `main` at commit `ec5971151a78040215a1611fc019b62cdef9e2da`.

| Figure | Source | Comparison | Used? |
|---|---|---|---|
| MIT, copyright 2024 Next Level Builder | `LICENSE` file | Project licence | Yes |
| version 2.15.0; 80 UI styles; 194 color palettes; 74 font pairings; 141 UX guidelines; 25 chart types; 22 tech stacks | `skill.json` `version` and `description` | The project's structured metadata at that version | Yes, quoted |
| Row counts: styles 89 (80 searchable, 51 active, 29 supplemental, 9 deprecated per `catalog-summary.json`); colors 194; typography 74; ux-guidelines 141; charts 25; products 194; ui-reasoning 194; `data/stacks/` 23 files | CSV data rows excluding header, and the repository tree, at the named commit | File contents, recounted here. Matches `skill.json` except styles (80 is the searchable subset) and stacks (23 files and 23 in `catalog-summary.json` against 22 in `skill.json` and the README) | Yes |
| Badge "194 Reasoning Rules"; badge "80 searchable UI styles" | README badge row | The 194 matches the 194 rows of `ui-reasoning.csv` and the README's "194 Industry-Specific Reasoning Rules" heading. An earlier draft called this a mismatch with `skill.json`; that was wrong | Yes, no mismatch claimed |
| Third-party-derived data files (`google-fonts.csv`, `google-font-licenses.json`, `phosphor-icons-upstream.json`) | Repository tree | File names only; their licences were not examined (`unchecked`) | Yes, as a caveat |
| Star / fork / npm-download badges | README and API `stargazers_count` | Popularity, not a quality measure | Not used in the pack |

## Other repositories (licence and wording only)

Opened GitHub API for all 17 shared repos, plus: `obra/superpowers` README and LICENSE; `umputun/ralphex` README and LICENSE; `n8n-io/n8n` LICENSE.md (Sustainable Use License; `.ee` files under a separate Enterprise licence); `kortix-ai/CompanyOS` LICENSE on `dev` (Elastic License 2.0); `xonsh/xonsh` LICENSE (BSD-style text, copyright 2015–2016 xonsh developers; API `NOASSERTION`).

| Figure or wording | Source | Used? |
|---|---|---|
| Superpowers: autonomous work for "a couple hours at a time" | Superpowers README, "How it works" | Yes, as a reason not to import whole |
| ralphex "start ralphex, and walk away" | ralphex README intro (quoted, 13 words) | Yes |
| Claude-BugHunter "85 skills, 16 slash commands, 681 disclosed-report patterns … 24 core vulnerability classes" | GitHub `description` field | Mentioned in the inventory / skip chunk as description text, not recounted |
| minimind "64M" | GitHub `description` | Yes, as the description's model size, not a measured comparison to hermes3:3b |
| ECC "72 agents, 328 skills, and 99 legacy command shims" | ECC README ("Access to ..." sentence and a table) | Yes, as README figures, not recounted |
| libretto: "Capture network traffic to reverse-engineer site APIs" | libretto README feature list | Yes, paraphrased as a reason for skipping |
| CLI-Anything generated CLIs and a CLI-Hub of community-built CLIs installable by name | CLI-Anything README | Yes, paraphrased; the security concern is the pack's own judgement |
| Firecrawl AGPL-3.0; OpenVINO Apache-2.0; Spree BSD-3-Clause; claudecodeui AGPL-3.0; libretto MIT; rea MIT; CLI-Anything Apache-2.0 | GitHub API `license.spdx_id` | Yes, as licence identifiers |

## Models and repo-built resources

Figures such as "768 dimensions" for `nomic-embed-text`, the 23 GB note for `qwen3.6:latest`, and SOTA benchmark scores already in `docs/` were **not** reused as new claims in this pack. They appear in the inventory only as pointers to existing repo documentation. This pass did not re-run those measurements.

## Intentionally unused unofficial figures

- The datasets bot's own estimate of "about 650 MB compressed for a first pilot" (its chat message at 03:38:16 NZDT) is not a source figure and is not used. The Hub tree API gives 568,802,285 B for the seven named sites, or 574,042,500 B with their `.meta` files.
- The owner approved setting up a pilot pack from Stack Exchange, LibreTexts and Simple English Wikipedia (datasets chat, 3 Dec 2026 03:38 NZDT; checked by the Overseer). That is not approval to promote any chunk into the live vault, and it does not cover the UI/UX skill pack.
- Any Hugging Face "downloads last month" or GitHub star counts — popularity, not used as quality or size of a pack.
- PLE leaderboard model percentages visible on the card — different models and harnesses; not copied.

## Corrections made in this pass

- Wikipedia: the card's "Licensing Information" section is not empty; it names GFDL and CC BY-SA 3.0.
- UI/UX Pro Max: the README badge "194 Reasoning Rules" matches `ui-reasoning.csv` (194 rows); the earlier "mismatch" claim was removed. New, real differences: 80 styles is the searchable subset of 89 (51 active), and the stacks count is 22 in `skill.json` but 23 in the data folder.
- LibreTexts: the card's 3.6 UTF-8 GB disagrees with the Hub size fields; the earlier text treated 3.6 GB as settled.
- Design addendum: "LibreTexts first (smaller hosted size)" compared unlike size kinds against Simple English Wikipedia and was removed.
- Design addendum: `scripts/evaluation_dataset.py` does not say "no agent-authored labels as ground truth"; it keeps agent-drafted labels provisional. Reworded.
- GAIA: the chunk described a licence it does not have; it now says no licence is stated.
- Owner-approval wording: The owner approved setting up a pilot pack from Stack Exchange, LibreTexts and Simple English Wikipedia (datasets chat, 3 Dec 2026 03:38 NZDT; checked by the Overseer). That is not approval to promote any chunk into the live vault, and it does not cover the UI/UX skill pack.

## Hub revisions to pin when the importer is built

These are the Hugging Face API `sha` values as read on 3 December 2026 NZDT. They are noted so a later importer can pin them; this pack does not download the datasets.

- `common-pile/stackexchange`: `5ec3aa2e65b7c61b7c18f1ff18ccbc4d3279a23c`
- `common-pile/libretexts_filtered`: `70388bca52b4a93515e14b1d56618fd7944988fd`
- `wikimedia/wikipedia`: `b04c8d1ceb2f5cd4588862100d08de323dccfbaa`
