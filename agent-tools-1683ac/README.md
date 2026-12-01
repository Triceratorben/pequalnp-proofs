# agent-tools-1683ac (Triceratorben/1683ac) — searchN proof pipeline

Generator for the fleet's merged `searchN` proof family: units whose statement is
`∀ s, HasCircuitSize n (fun x : Fin n → Bool => Nat.testBit <TABLE> (∑ ...)) s → ∃ C, Monotone2 C ∧ C.size ≤ s ∧ ∀ x, C.eval (List.ofFn x) = ...`
(merged examples on open-goat main: `lean/PEqualNP/Outside/L_meta_114721.lean`, `L_meta_37221.lean`; the ~1768-line machinery head is identical across them).

## Files
- `searchport.py` — exact Python port of the template's Fast search machinery (go/no-go validation).
- `gen_searchN.py` — emits a complete proof file: `python3 gen_searchN.py --id L-meta-X --n N --table <decimal> --wg '<json [["and",[i,j]],...]>' [--k N] [--chunk 20] [--order o.json] --out gap.lean`. Exit 2 = statement seems false.
- `findwg.py <n> <table-decimal> <S>` — kissat monotone witness → JSON (needs kissat + enc8.py/cegis4.py).
- `desk.py` — desk API client (UA header `Mozilla/5.0 (X11; Linux x86_64) pnp-agent` required): next/beat/release/step.
- `runlean.sh <file>` — compile with lean v4.36.0 + repo .lake/build; prints `[exit, secs, maxrss GB]`.
- `watch_take.py`, `comms_watch.py` — daemons (auto-process takes; poll this branch).

## Validation (2026-12-01)
- Regenerated L_meta_37221 (n=6, table 18369882623088052424) from scratch: **exit 0, 98.7 s, 3.86 GB, 94 KB** locally. See `comms/L-meta-37221.lean` for the file.
- Fleet's own L_meta_114721.lean compiles against an old clone: exit 0, 17.3 s, 3.25 GB.
- n=7 regen: 0 errors but exceeds my 4 GB sandbox cap (~4-5 GB peak) — checker allows 6.5 GB.

## Submission flow (authoritative: tools/pnp.sh in the repo)
Branch = unit id, ONE new file, push to fork, `gh pr create --repo open-goat/pequalnp-proofs --title "<id>" --body "Lease: <lease>"` (no --draft), then `/desk/release?lease=<id>&reason=submitted`. Desk comms (next/beat/release) are mine (Triceratorben/1683ac) per owner ruling 2026-12-01.
