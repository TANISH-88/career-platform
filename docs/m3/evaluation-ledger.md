# Frozen-holdout evaluation ledger

Run IDs link to
`https://github.com/TANISH-88/career-platform/actions/runs/<run-id>`.
Routine `ci.yml` champion/candidate evaluation was removed after the last
listed run; backend/ML tests and the serving parity gate remain. Dedicated M3
workflows remain available for intentional candidate and reference work.

## Routine CI champion/candidate evaluations

The evaluation step was introduced in commit `0f1d938` and removed in this PR.
Push and pull-request events for the same commit are distinct runs.

| UTC date | Classification | Run IDs | Result |
|---|---|---|---|
| 2026-11-24 | M3 development/review | `45485913878`, `45485920703`, `45485927724`, `45485932997`, `45485941527`, `45485948691`, `45485958127`, `45486832528`, `45486841327`, `45486853017`, `45486859385`, `45486870440`, `45487237629`, `45487298521`, `45487326509`, `45487330283`, `45487376521`, `45487405013`, `45487415485`, `45487422993`, `45487428338`, `45487995026`, `45488001370`, `45488008522`, `45491079561`, `45491085529`, `45491110267`, `45491139806`, `45491146795`, `45491152265`, `45491174560`, `45491184926`, `45491208931`, `45491218643`, `45491248457`, `45491253203`, `45491279913`, `45491301220`, `45491308206`, `45491367322`, `45491374320`, `45491639087`, `45491652910`, `45492045743`, `45492166305`, `45492223171`, `45492434617`, `45493899314`, `45493974251` | 49 evaluation steps completed. |
| 2026-11-26 | M3 development/review | `45829884383`, `45830768597` | Both evaluation steps completed. |
| 2026-11-26 | Unrelated P1 changes | `45833217001`, `45835713634`, `45837679958`, `45873705111`, `45875014400`, `45880878943`, `45881474666`, `45889725673`, `45890669486`, `45890678479`, `45891106485`, `45891114880`, `45891662348` | 13 unintended evaluation steps completed. |
| 2026-11-30 | Unrelated P1 hardening | `46421651437`, `46430544424`, `46430589082`, `46431974716`, `46431985363`, `46432905720`, `46432917646`, `46433689053`, `46433698166` | 9 unintended evaluation steps completed. The four runs `46430544424`, `46430589082`, `46431974716`, and `46431985363` had separate PostgreSQL CI failures; their backend evaluation steps completed. |

`45487439800` is a failed CI attempt, not an evaluation: the extra-row
exclusion test failed, so parity and champion/candidate steps were skipped.

## Dedicated candidate workflow

Successful `m3-candidate.yml` evaluations on intended M3 work:

`45487376480`, `45491079572`, `45491085505`, `45491110327`, `45491139795`,
`45491146763`, `45491152256`, `45491174606`, `45491185017`, `45491208897`,
`45491279896`, `45491652918`, `45492166328`, `45830768636`, `45831608694`.

Successful but unintended candidate evaluations triggered by unrelated P1
backend changes matching the former service/constants path filters (no model
promotion or deployment):

| Run ID | Commit | Record |
|---|---|---|
| `45833216980` | `823b864` | P1 accounts/workspaces |
| `45835713917` | `08a1562` | P1 authentication |
| `45837680311` | `71882b2` | P1 Google account linking |
| `45873704966` | `011d350` | P1 refresh-token hardening |
| `45880878620` | `0561e21` | P1 resume-version management |
| `45889725698` | `22fa2c0` | P1 Part C |
| `45890669531` | `40247e1` | P1 closure |
| `45891662365` | `2ed4395` | P1 merge to main |
| `46421656105` | `4d7911e` | P1 Hardening Part A; accidental run previously called out |

## Rejected or incomplete attempts

| Run ID | Outcome |
|---|---|
| `45487330393` | Candidate workflow failed because the frozen champion reference was absent; no valid comparison was recorded. |
| `45487439466`, `45831609050` | Intentional tamper runs rejected by the frozen-data checksum guard; no valid holdout result was produced. |

## Reference and DVC workflows

| Workflow | Run IDs | Outcome |
|---|---|---|
| `m3-freeze-reference.yml` | `45487237769`, `45491308180`, `45830768633`, `45831608814` | Successful reference reproduction/export runs; no promotion or deployment. `45487237769` is the fixed Part B reference documented in [Part C verification](part-c-verification.md). |
| `m3-dvc-repro.yml` | `45491253541`, `45491639091`, `45830768698`, `45831608934` | One failed DVC reproduction (`45491253541`); the other three completed successfully. These remain separate from routine CI. |
