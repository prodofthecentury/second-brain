VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261216-surfacing-date-baseline.md` is commit `4cc27d9e965d` (17 Dec 2026, 8:41 am NZDT). That commit contains only the card. The first program commit is `05d9288c6c6c` (17 Dec 2026, 8:43 am NZDT). Its parent is the card commit, and it adds `scripts/surface_dates_family.py` and edits `scripts/test_all.py`. The head is a merge of master `9fde568`; that merge does not change the card-before-code order.
Head reviewed: `2e8f1db26e7ef76e1b3a77ff472e08a1f5e2ecc3` (PR #162).
The card measure line still says NOT MEASURED. The proposed vault-copy command was not run. No vault copy was used, and no vault atoms were invented.
`python3 scripts/surface_dates_family.py` exited 0, SEED 20261216, FAMILY_OK, modes identical. GitHub check runs on this head: 12 success. Proposed gates S1-S7 are in force only with no Red-team STOP and a ledger record. A ledger search for the surfacing family returned no row in the earlier pass.
Not measured: `python3 scripts/surface_dates.py --vault-copy <VAULT_COPY> --as-of <YYYY-MM-DD>`, the baseline counts, and usefulness on owner notes.
