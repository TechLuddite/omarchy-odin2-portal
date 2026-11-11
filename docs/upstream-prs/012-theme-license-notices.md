# C012: Clarify license notices for cached theme plugins

Target: [omacom/omarchy-pkgs](https://github.com/omacom/omarchy-pkgs).
Status: `research_only`. Priority: 3. Initial evidence October 13, reviewed
October 15, 2026. Not submitted.

## Finding

The inspected Neovim plugin cache has five theme repositories without standalone
root license files: ethereal.nvim, hackerman.nvim, lumon.nvim, vantablack.nvim
and white.nvim. White and vantablack declare MIT in their README. No license line
was found in the other three root READMEs. Source headers were not exhaustively
reviewed. All five author trees were rechecked at their unchanged pins on
October 15, 2026, with the same result. Their source and READMEs remain
installed.

## Proposed change

Record each plugin's actual declaration and source revision in package
provenance. Coordinate author-supplied notices where needed. Do not assign a
license or copyright grant on an author's behalf. A missing standalone file is
not proof that no permission exists. Review the current author repository trees
before a patch.

The known metadata corrections for MIT, Apache-2.0, GPL-3.0 and CC0 are a
separate [C006](006-nvim-build-pin.md) draft.

## Evidence

Upstream `master` was `ccdf1bde657c5840506ee9bb259bde339b80dfd4`. See
[source pins](../../sources.json), the
[package recipe](../../native/packages/omarchy-nvim/PKGBUILD) and the
[upstream review record](upstream-review.json).

## Credits

Original theme authors and Omarchy packaging contributors keep their credits and
notices.
