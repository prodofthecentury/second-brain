# Round-2 note for H-20261209-record-verdicts-9-10-11

The card itself is left as committed (`aebbf6c2`). This note records where PR #102 now differs from it, after the Overseer FAILED round 1 and gork relayed the round-2 instructions (9 Dec 2026).

- Card §2 ("not seen"; REPRODUCED by precedent): the Overseer re-ran all three reviews (relayed by gork). Review files in gork's `/workspace/second-brain-specs/`: `pr11-ab0e650-and-pr9-f51d45a-review.md` and `pr10-03a7d4c6-review.md`. The drafting author still cannot read them. The drafts keep claim_status REPRODUCED on that basis. In round 1 they were briefly set to UNVERIFIED, which `buildlog.py add` rejects for WORKED.
- New rulings at the merged heads (relayed by gork), recorded in the drafts:
  - #10: WORKED at ea4f2628, with a ci.yml-bypass residual noted.
  - #9: WORKED at 3d11c555, conditional on CI 12/12 plus a Red-team GO. CI 12/12 on 3d11c555 is shown (runs 46903073774, 46903073706). The Red-team GO is not shown.
  - #11: WORKED at ab0e650b, the merged head.
- Card §4 intended ids (L-0081..L-0083, with slots for #92, #91, #94, #97..#99): dropped. Ids are assigned at `add` time in merge order. #94 gets no slot.
- PLAN.md names the reviewed sha and the merged sha for each of #9, #10 and #11.
