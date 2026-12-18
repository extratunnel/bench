# Releasing (for maintainers)

This repository is exported from ExtraTunnel's private monorepo, which is the source of truth (see [CONTRIBUTING.md](../CONTRIBUTING.md#pull-requests)). Releases are tagged here, on a "Sync from monorepo" commit.

A release is a set of results, named by month: `2026.12`, tagged `v2026.12`.

1. **Rerun.** Rerun the tools that changed (`bash bench/run_december.sh` or one runner at a time), then `python3 bench/score.py` and `python3 bench/report.py`.
2. **Check.** `python3 bench/check.py` passes, and `git diff bench/results/summary.json` shows only the changes you expect. Update `bench/results/notes.md` where the story changed, including **Where ExtraTunnel loses**.
3. **Chart.** Redraw `docs/images/benchmark-heldout-leak.png` from `summary.json` if the held-out numbers moved.
4. **Changelog.** Move the `Unreleased` entries in [CHANGELOG.md](../CHANGELOG.md) under the new month and date.
5. **Tag and publish.** Tag `v<month>` and create a GitHub release with the changelog section and the headline table.

## One-time repository setup

- **CLA signatures:** create the `cla-signatures` branch (`git switch --orphan cla-signatures && git commit --allow-empty -m "CLA signatures" && git push origin cla-signatures`), protect it from force-pushes and deletion without requiring pull requests, and allow Actions read and write permissions (see `.github/workflows/cla.yml`).
- **Required checks on `main`:** CI and `CLAAssistant`.
- **Private vulnerability reporting:** on, in Settings > Code security.
