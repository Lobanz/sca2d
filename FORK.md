# This fork

A fork of [SCA2D](https://gitlab.com/bath_open_instrumentation_group/sca2d),
the OpenSCAD static analyser, kept so SCA2D works on current OpenSCAD
development snapshots and on BOSL2. Every change here is meant to go upstream;
the fork exists until upstream has them. It is maintained for a private
project's needs, without promises of support: issues are read, but fixes
follow that project's needs.

## Branches

- `master` — mirror of upstream `master`. Never committed to here.
- `fix/*`, `feat/*` — one change each, branched from `master`, with its own
  tests, so each can become one upstream merge request.
- `lobanz` — `master` plus every `fix/*` and `feat/*` branch merged. This is
  what consumers pin, by commit.

Each change has a GitHub issue in this repository describing the problem,
the cause, and the fix. Issues labelled `upstream-candidate` have not yet been
offered upstream.

## Updating from upstream

```sh
git fetch upstream
git checkout master && git merge --ff-only upstream/master
# rebase each fix/feat branch on master, then rebuild lobanz from master by
# merging them again; drop branches upstream has accepted
```

## Tests

`python -m pytest --ignore=tests/integration_test.py` (the integration test
needs upstream's GitLab access).
