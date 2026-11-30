# Deployment: container images on GHCR

The image is the unit that ships: built **once per commit**, pushed to
`ghcr.io/<owner>/<repo>:sha-<commit>`, attested, then deployed to staging and
production unchanged. A release adds version tags to the same digest. Where
the image runs (Azure Container Apps, App Service, a Kubernetes cluster, a
platform) is the deploy target's concern: [azure.md](azure.md), or an
operations repository ([ops-repo](../iac/ops-repo.md)) that pins the digest.

The shared model (staging on merge, production on approval, the hand-over from
`release.yml`) is in [model.md](model.md).

## Templates

| File | Copied to | Role |
| --- | --- | --- |
| `templates/deploy/ghcr/container.yml` | `.github/workflows/container.yml` | Reusable: build the image of a commit, scan it, push it as `sha-<commit>`, attest it; reuse it if it exists |
| `templates/deploy/ghcr/ci-jobs.yml` | jobs of `ci.yml`, in `gate.needs` | `container-build` and `container-scan`: build the image on every pull request without pushing it, and scan it |

A called workflow's jobs cannot ask for more than the calling job grants: the
whole run fails at startup otherwise. The scans upload SARIF, so with this
module every job that calls `ci.yml` (`verify` in `staging.yml`,
`release.yml` and `preview.yml`) and every job that calls `container.yml`
(`image` in `staging.yml`, `release-jobs.yml` and, at the complete tier,
`preview.yml`) grants `security-events: write` and `actions: read`, on top of
what it already grants. The templates carry these lines; remove them, with the
fragment, from a repository that ships no image.
| `templates/deploy/ghcr/release-publish.yml` | the `publish` job of `release.yml` | Add `<version>`, `<major>.<minor>` and `latest` to the released digest |
| `templates/deploy/staging.yml` | `.github/workflows/staging.yml` | Its `image` job calls `container.yml` before deploying staging |
| `templates/deploy/release-jobs.yml` | `release.yml` | Its `image` job calls `container.yml` before `deploy-production` |

## How `container.yml` works

1. `check` looks for `sha-<commit>` on GHCR (`skopeo inspect`, preinstalled
   on GitHub's Ubuntu runners). If it exists, the workflow returns its digest
   and builds nothing: a release reuses what staging pushed.
2. `build` runs with `contents: read` only: `docker/setup-buildx-action`,
   `docker/metadata-action` (OCI labels, among them
   `org.opencontainers.image.source`, which links the package to the
   repository), and `docker/build-push-action` with `push: false`,
   `provenance: mode=max`, `sbom: true`, writing an OCI archive. The
   Dockerfile, which is third-party code in practice (base images, package
   installs), never runs next to a write token.
3. `scan` runs Grype on the archive (see "Image scanning" below), with
   `security-events: write` for the SARIF upload and no registry token. A
   failed scan stops the workflow: nothing is pushed.
4. `push` holds `packages: write`, builds nothing: `skopeo copy --all
   --preserve-digests` pushes the archive, provenance and SBOM included, then
   `actions/attest` with `push-to-registry: true` attests the digest (public
   repositories and Enterprise Cloud only; the step is skipped elsewhere).

Verify the first run: `gh attestation verify oci://ghcr.io/<owner>/<repo>@<digest> --repo <owner>/<repo>`
and `docker buildx imagetools inspect ghcr.io/<owner>/<repo>@<digest> --format '{{json .Provenance}}'`.

## Image scanning

Every image is scanned for known vulnerabilities twice: on each pull request
(`container-build` and `container-scan` in `ci.yml`, behind `gate`), and in
`container.yml` before the push. Both use `anchore/scan-action`, which
installs the Grype release it pins, so the action's SHA pin fixes the scanner
version too, and `scripts/latest_versions.py --write` resolves it at
generation like every other action.

- **A reused image is not scanned again**: when `check` finds `sha-<commit>`
  (a release of a commit staging already pushed), `container.yml` skips
  `build`, `scan` and `push`, because the digest is the one scanned before
  its push and rebuilding it to rescan would break "one build per commit".
  The pull request scan of the next change, and Renovate's base-image
  updates, catch vulnerabilities published since.
- **Threshold**: `severity-cutoff: high`. At the standard and complete tiers,
  `fail-build: true`: a critical or high vulnerability fails the job, so the
  pull request cannot merge and the image is never pushed. At the minimal
  tier, `fail-build: false`: the findings are reported, never blocking.
- **SARIF to code scanning**, category `container-image`, so the findings sit
  in the Security tab next to CodeQL's. The upload needs code scanning: on a
  private repository without GitHub Code Security, set `output-format: table`
  (the upload step is then skipped) and read the findings in the job log. Pull
  requests from forks get a read-only token and skip the upload; the scan
  still decides the job.
- **Exceptions**: a vulnerability that does not apply (the vulnerable code is
  never loaded, no fix exists and the risk is accepted) is ignored in a
  `.grype.yaml` at the root, one `ignore:` entry per vulnerability with a
  comment saying why and until when, reviewed like code; or with a VEX
  document (`vex` input). Never lower the cutoff to make a scan pass.
- **Fewer findings to start with**: a minimal base image (distroless,
  chiseled Ubuntu, Alpine, or the runtime-only image of the ecosystem) and
  Renovate's base-image digest updates keep the count near zero.
- **Why Grype over Trivy**: both scan OCI archives and write SARIF. In March
  2026, 76 of the 77 tags of `aquasecurity/trivy-action` were force-pushed to
  malicious commits that stole CI secrets
  ([GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)),
  and the action installs Trivy through a second action. A full SHA pin
  protects against a moved tag either way; Grype's action is one Node action
  with the scanner pinned inside it. An existing Trivy scan pinned by full SHA,
  with SARIF upload and the same threshold, is reported as **ok**.

## Rules

- **Tags**: `sha-<commit>` for every built commit; `<version>`, `<major>.<minor>`
  and `latest` only from a stable release; previews add `<preview version>`
  only (drop `latest` and `<major>.<minor>` in `preview.yml`). Deploy by digest
  or by `sha-` tag, never by `latest`.
- **Base images** pinned by digest in the Dockerfile
  (`FROM image:tag@sha256:...`); Renovate keeps both current
  (`docker:pinDigests`, see [renovate](../renovate.md)). GHCR has no release
  timestamps for Renovate's release-age check: a GHCR base image needs a
  package rule (`minimumReleaseAge: null` for it) or it waits forever.
- `.dockerignore` excludes `.git`, build output, `node_modules`, secrets and
  local environment files.
- Run as a non-root user; one process per container; a health endpoint for the
  smoke checks.
- `sha-` tags on a public image are visible: an open-source project that must
  publish nothing before a release keeps the image private until the first
  release, or builds only from `release.yml` (drop the `image` job of
  `staging.yml` and deploy staging another way).
- **Previews** (complete tier): `preview.yml` calls `container.yml` as an
  `image` job too, and its `publish` job adds the preview tag.

## Rollback

Production runs a digest: redeploy the previous release's commit (`deploy.yml`
dispatch with that commit) or, on Container Apps, send traffic back to the
previous revision. `latest` follows the last release; move it back by
re-running the promotion with the previous version if users pull it.

Sources: [working with the container registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry),
[publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images),
[docker/build-push-action](https://github.com/docker/build-push-action),
[BuildKit attestations](https://docs.docker.com/build/metadata/attestations/),
[actions/attest](https://github.com/actions/attest),
[anchore/scan-action](https://github.com/anchore/scan-action),
[Grype configuration](https://github.com/anchore/grype#configuration),
[uploading SARIF](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/uploading-a-sarif-file-to-github),
[Renovate minimum release age](https://docs.renovatebot.com/key-concepts/minimum-release-age/).
Action majors checked on 2026-11-25: `setup-buildx-action` v4,
`metadata-action` v6, `build-push-action` v7, `attest` v4; on 2026-11-30:
`anchore/scan-action` v7 (Grype 0.122), `codeql-action` v4.

## Manual steps

- After the first push, set the package's visibility (Package settings): a new
  package is private by default; make it public for an open-source project.
- Check that the package is linked to the repository and inherits its access
  (it is when the `org.opencontainers.image.source` label is present).

## Audit checklist

- One build per commit; release and deploy jobs reuse the digest, never
  rebuild.
- The build job holds no write token; the push job builds nothing.
- Provenance and SBOM attached; the digest attested where the plan allows.
- The image is scanned on every pull request (`container-build` and
  `container-scan` in `gate.needs`) and before the push (`push` needs `scan`):
  `detect.py` lists `grype` or `trivy` in those workflows' `image_scan`. The
  scan action is pinned by full SHA, uploads SARIF where code scanning exists,
  and fails on critical and high at the standard and complete tiers. No scan
  is a **change** item.
- Every entry of `.grype.yaml` (or `.trivyignore`) says why and until when.
- Base images pinned by digest; Renovate updates them.
- Nothing deploys `latest`.
