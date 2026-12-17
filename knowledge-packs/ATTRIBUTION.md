# Knowledge pack attribution

The pack text is NOT in this repository. `scripts/knowledge_pack_importer.py` downloads it from
Hugging Face at the revisions pinned in `sources.json` and writes it only into the owner's local
vault (`<vault>/sources/knowledge-packs/<pack>/`; `brain/` is gitignored). Every chunk it writes keeps
its own licence, source URL and authors in its frontmatter, and these credits travel with it.

| Pack(s) | Source | Licence | Credit |
|---|---|---|---|
| electronics-motor-control, mechanical-fabrication, diy-workshop, science-chemistry | Stack Exchange network posts (electronics, arduino, robotics, mechanics, engineering, materials, 3dprinting, woodworking, diy, sustainability, chemistry), via [common-pile/stackexchange](https://huggingface.co/datasets/common-pile/stackexchange) | CC BY-SA 2.5 / 3.0 / 4.0, per post (in each chunk's `license`) | Each question's and answer's authors, listed in each chunk's `authors`, with a link to the original question (`url`). Content from Stack Exchange Inc. sites, used under CC BY-SA. |
| libretexts-textbooks | [LibreTexts](https://libretexts.org) textbook sections via [common-pile/libretexts_filtered](https://huggingface.co/datasets/common-pile/libretexts_filtered) | Per section: public domain, CC BY, CC BY-SA or GFDL (in each chunk's `license`) | The section author(s) (`authors`) and the section URL (`url`). |
| wikipedia-simple | Simple English Wikipedia, 1 Nov 2023 dump, via [wikimedia/wikipedia](https://huggingface.co/datasets/wikimedia/wikipedia) (`20231101.simple`) | CC BY-SA 3.0 and GFDL | Wikipedia contributors; the article URL is in each chunk's `url` (full history at that URL). |

Dataset compilation credit: The Common Pile v0.1 (Kandpal et al., 2025, arXiv:2506.05209) and the
Wikimedia Foundation. The Common Pile authors note that licence metadata can be wrong for some
documents; the per-document licence is kept so a wrong one can be found and removed.

Share-alike: if any pack text (or a derivative of it) is ever shared outside the owner's machine, it must
keep these credits and the same licence. Brain answers that quote pack text must cite the chunk's `url`.
Pack text is at most `supported`, never `verified` (AGENTS.md R1).
