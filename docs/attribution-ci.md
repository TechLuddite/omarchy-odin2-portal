# Attribution CI standard (proposal)

Status: proposed 2026-11-07, backlog U3.
Goal: this project's repositories become the reference implementation of
attribution CI that the maintainer can apply to past and future projects.

## Starting point

- This repository already has the richest attribution data of any
  TechLuddite repository: `sources.json` (source URL, pinned revision,
  per-file sha256), `CREDITS.md` (people and contributions) and `licenses/`
  (verbatim license texts). No check validates any of it. The pre-commit
  hook `scripts/audit-public-tree.py` covers privacy only.
- The five published plugin repositories (Scout, Gestures, PXE Dust, Jeans
  Instability, Voice OSD) have no attribution CI. Their repository tests
  check that `LICENSE` exists and that `manifest.json` has `author` and
  `license`. Voice OSD alone has `THIRD_PARTY.md` and `licenses/`, kept by
  hand (review of 2026-11-07).
- The kernel drafts (C030, C031) carry credit only in commit messages.

## Principles

1. One machine record per repository is the source of truth. Prose files
   (`CREDITS.md`, `THIRD_PARTY.md`, media credits) are generated from it or
   checked against it.
2. Offline and self-contained. CI fetches nothing from other repositories at
   run time and syncs nothing from them. The checker is one standard-library
   Python file, copied into each repository with its version and sha256
   recorded, and updated by an explicit commit.
3. Every claim is pinned: a full commit hash or a release with an archive
   hash. Branch names and "latest" are rejected.
4. Credit people, not just projects, and keep the original license text with
   anything copied or adapted.
5. Fail closed: a file that looks third-party and has no record fails CI.

## The record

`attribution.json` (or a versioned schema for the existing `sources.json`):

| Field | Meaning |
|---|---|
| `id` | Stable identifier referenced from files and commits |
| `relation` | `copied`, `adapted`, `rewrite-of`, `informed-by`, `dependency`, `media`, `data` |
| `upstream` | Project name, URL, pinned revision |
| `people` | Names (and verified handles) to credit |
| `license` | SPDX identifier of the upstream material |
| `license_file` | Path to the retained verbatim text, required for copied, adapted, rewrite-of and media |
| `files` | Paths in this repository, with upstream path and upstream sha256 where verbatim |
| `notes` | What was taken and what changed |

Own work is declared too: `own` entries cover the repository's original files
and generated media, so every file is accounted for.

## Checks

| Code | Check |
|---|---|
| A1 | Record matches the schema |
| A2 | Every `license_file` exists, and every file in `licenses/` is referenced |
| A3 | Every in-file marker (`Attribution: <id>`, "adapted from", "based on", "ported from", SPDX lines naming another holder) resolves to a record, and every record's `files` exist |
| A4 | Revisions are full commit hashes or hashed archives |
| A5 | `copied` files still match the recorded upstream sha256. A changed copy must be reclassified as `adapted` |
| A6 | Every image, video, font and audio file is covered by a `media` or `own` record. Screenshots must name any wallpaper or artwork they show |
| A7 | Generated `CREDITS.md` and `THIRD_PARTY.md` are up to date |
| A8 | `LICENSE` holder matches the manifest or package author |
| A9 | License compatibility: upstream licenses are on the allowlist for the repository's own license (GPL material in an MIT repository fails) |
| A10 | Commit trailers: commits that touch recorded third-party files keep their credit, and the project's co-author trailer rule holds. Kernel branches instead use the kernel disclosure format and preserve original `From:` authorship |
| A11 | Optional compatibility with the REUSE specification (SPDX headers and a `LICENSES/` directory), so `reuse lint` passes where a project adopts it |

## Rollout

1. Implement the checker and schema here, convert `sources.json`,
   `CREDITS.md` and `licenses/`, and run it in the pre-commit hook and CI.
2. Apply it to this project's forks and drafts (kernel fork branches,
   controller and plugin forks) and to the kernel outreach tracker.
3. Apply it to the five plugin repositories. Resolve wallpaper credit first: Omarchy keeps
   no artist or license record for its wallpapers, so screenshots showing them
   need a source from the Omarchy maintainers or a retake.
4. Publish the checker as its own repository once stable.

## Open questions

- Q1 (maintainer): adopt full REUSE (SPDX header in every file) or keep the
  record-only model with A11 as optional?
- Q2 (maintainer): new `attribution.json` or a versioned `sources.json`?
- Q3 (maintainer): canonical home of the checker once it leaves this
  repository.
