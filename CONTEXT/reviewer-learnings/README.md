# Reviewer learnings: mesh-maker

What past reviews taught about this repo, kept in the repo so a reviewer reads a settled rule
instead of re-deriving it or re-raising an argument the maintainer already closed. `/pr-review`
reads this directory before every round; `/triage-pr-comments` and `/full-send` keep it current.
The method that uses it lives in `~/.claude/skills/pr-review/SKILL.md` ("Reviewer-learnings
library").

CodeRabbit and Greptile are being phased out. Their output below is a frozen import. Everything
reviews learn from now on goes into the two hand-maintained files.

## Files

| File | Written by | Holds |
|---|---|---|
| `local-learnings.md` | hand, by the agent that settles a rule | Rules our own reviews and triage established since 2026-12-16. Survives every import. |
| `superseded.md` | hand | Corrections: entries in the generated files that live code has moved past. Wins every conflict. |
| `false-positive-log.md` | mined once, then appended by hand | Findings a reviewer raised and then withdrew, with the reason. |
| `learnings.md` | `import-coderabbit-csv.py`, never by hand | The CodeRabbit learnings export (36 rules, export of 2026-12-16), grouped by area. |
| `finding-index.md` | `mine-bot-reviews.py` | Past bot findings by file: which files keep breaking. |
| `learnings-mined.md` | `mine-bot-reviews.py` | Learnings scraped from bot comments: a noisier superset; `learnings.md` wins. |
| `greptile/` | captured from Greptile (date in `greptile/index.md`), corrected in place | Greptile subsystem dossiers. `greptile/index.md` routes a path to its dossier. |

## Read order for a review

1. `superseded.md`, whole. It is short and it overrides everything below it.
2. `local-learnings.md`, whole.
3. `learnings.md`: the "Codebase-wide conventions" section, then only the `### <area>` sections
   whose area prefixes a changed path. `grep -n "<changed path or basename>"` finds the rest.
4. `false-positive-log.md` and `finding-index.md`: grep for each changed path.
5. `greptile/index.md`, then the dossier for each touched subsystem. The dossiers are a dated
   capture that drifts as the code moves; check `git log --since=<capture date> -- <subsystem path>`
   before citing one.

A learning is a lead, not proof. Verify it against live code before citing it, and never cite one
against code that contradicts it: record the contradiction in `superseded.md` instead.

## Keeping it current

- **A rule settled in review or triage** (the maintainer or the evidence decides that this repo
  does something deliberately, or a finding exposes a repo-specific invariant a future reviewer
  would otherwise miss): append one bullet to `local-learnings.md` in the format that file shows.
- **A finding withdrawn** with a reason: append it to `false-positive-log.md`.
- **A learning or dossier that live code contradicts**: add a dated section to `superseded.md`
  naming the entry it overrides and the `file:line` that proves the current rule. Correct a
  dossier under `greptile/` in place.
- **Not a learning**: a one-off bug fix, a style preference, anything already enforced by lint,
  a hook or a test. Prefer encoding a rule as one of those over writing it here.
- Ledger edits ride in the PR's normal fix pushes, so the reviewed candidate carries them. For
  that reason a blind `/full-send` reviewer reads this library at the PR's base commit, never at
  the reserved head, so it never sees this candidate's own withdrawals. Blind reviewers never write here; they may list candidate learnings in their verdict for the primary
  agent to record.
- `learnings.md` changes only by re-running the importer against a new export:
  `python3 ~/.claude/skills/pr-review/scripts/import-coderabbit-csv.py --csv <export>.csv --repo mesh-maker --out CONTEXT/reviewer-learnings`.
  Move any hand correction into `superseded.md` first; the importer overwrites the file.
- `finding-index.md` and `learnings-mined.md` change only by re-running the miner:
  `python3 ~/.claude/skills/pr-review/scripts/mine-bot-reviews.py --repo nsaw/mesh-maker --out CONTEXT/reviewer-learnings`.
  Its `.mine-cache/` is ignored by `.gitignore`.
