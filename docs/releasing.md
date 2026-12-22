# Releasing

Each plugin is versioned on its own (semver) by
[release-please](https://github.com/googleapis/release-please) in manifest mode.
There is nothing to run by hand.

## Flow

1. PRs merge into `main` with Conventional Commit titles (squash merge).
2. On every push to `main`, the Release workflow opens or updates one release PR
   per plugin with changes, for example `chore(main): release dotnet 1.1.0`. It
   bumps `version` in `plugins/<plugin>/.claude-plugin/plugin.json` and updates
   `plugins/<plugin>/CHANGELOG.md`.
   All release PRs share `.release-please-manifest.json`: `always-update`
   regenerates each of them on every push, so merging one does not leave the
   others in conflict.
3. Merging a release PR tags `<plugin>-v<version>` (for example `dotnet-v1.1.0`)
   and creates the GitHub release as a draft.
4. The `pack` job packages the plugin's portable skills into
   `<plugin>-<skill>.zip` files, for claude.ai uploads, and records their
   SHA-256 digests. It holds no credential.
5. The `publish` job runs in the `release` environment and waits for the
   maintainer's approval (**Actions** > the run > **Review deployments**).
   Once approved, it:
   - checks the digests recorded by `pack`;
   - attests the zips (signed build provenance, `actions/attest`) and attaches
     them, with the attestation bundle, to the draft;
   - publishes the release. The repository has immutable releases enabled, so
     files cannot be attached once a release is published: that is why
     release-please creates drafts (`draft` and `force-tag-creation` in
     `release-please-config.json`). If the job fails, the release stays a
     draft; fix the cause and re-run the failed job;
   - uploads skills that target `api` to the Claude API (`/v1/skills`): a new
     version when a custom skill with the same name exists, a new skill
     otherwise. Skipped when the `ANTHROPIC_API_KEY` environment secret is not
     set. Uploading runs no model and consumes no tokens.

Claude Code users get the new version when their marketplace refreshes: the
version in `plugin.json` is what Claude Code compares.

Evals are recommended before merging a release PR that changes skills, but not
required: see [testing](testing.md).

## Versions

What each commit type releases is in
[CONTRIBUTING](../CONTRIBUTING.md#pull-request-titles-conventional-commits).

New plugins start at 0.1.0; `dotnet` starts at 1.0.0. To force a version, add
`"release-as": "x.y.z"` to the package in `release-please-config.json`, then
remove it after the release.

## One-time GitHub setup

See [How to set up GitHub for releases](release-setup.md).
