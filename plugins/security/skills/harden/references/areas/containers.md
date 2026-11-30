# Containers

Requirements: CIS Docker Benchmark 1.9.0 (images and build files, container
runtime); Kubernetes Pod Security Standards (`restricted`); ASVS 5.0 V13; Top
10:2025 A02.

Boundary: `/repo:init` builds, pushes, signs and attests the image and keeps
base image digests updated through Renovate. This skill hardens what is in
the image and how it runs, and adds the image scan.

## Image

| Check | From | Evidence |
| --- | --- | --- |
| The final stage runs as a **non-root** user (numeric UID), set in the image | L1 | `final_user`, rule `container-runs-as-root` |
| The runtime base is minimal: chiseled, distroless or an equivalent hardened image with no shell or package manager, when the application allows it | L2 | `hardened_base` |
| Multi-stage build: SDKs, compilers and build secrets stay in build stages | L1 | Stages of the Dockerfile |
| Base images pinned by digest (Renovate updates them: `/repo:init`) | L2 | `pinned_by_digest`, rule `container-base-unpinned` |
| `COPY`, not `ADD` with a URL; no `curl ... \| sh` | L1 | Rules `container-add-remote-url`, `container-pipe-to-shell` |
| No secret in `ENV`, `ARG` or a layer; build secrets through BuildKit secret mounts | L1 | Rule `container-secret-in-env-or-arg` |
| `.dockerignore` excludes `.git`, local settings, `.env` files, build output | L1 | File present |
| A health endpoint exists (for the orchestrator's probes; distroless images have no shell for `HEALTHCHECK` commands) | L2 | `healthcheck`, health check signal |
| The image is scanned for known vulnerabilities before it is pushed, with fixable critical and high findings failing the build, and rescanned on a schedule | L2 | `repo_init.image_scanning` |

## Runtime (any orchestrator)

| Check | From | Evidence |
| --- | --- | --- |
| Read-only root filesystem, with explicit writable volumes (`/tmp`) where needed | L2 | `readOnlyRootFilesystem`, `read_only: true` |
| All Linux capabilities dropped; none added back unless justified | L2 | `drop-all-capabilities` |
| No privilege escalation (`allowPrivilegeEscalation: false`, `no-new-privileges`) | L1 | Workload manifests |
| Never privileged, never the Docker socket, no host network or PID namespace | L1 | Rules `k8s-privileged`, `k8s-host-namespace`, `compose-privileged`, `compose-docker-socket`, `compose-host-network` |
| Seccomp `RuntimeDefault` | L2 | `seccomp-runtime-default` |
| CPU and memory limits | L1 | `resource-limits` |

Compose files used only for local development (Aspire or `compose.yaml`) are
held to the "never" rules only.

## Image scanning

Add one job behind `gate` (the CI rules of `/repo:init`: least-privilege
permissions, actions pinned by full SHA with a version comment) that scans the
image built by the container workflow before it is pushed, plus a weekly
scheduled scan of the deployed digest. Options:

- **Trivy** (Apache-2.0): `aquasecurity/trivy-action`, pinned by full SHA,
  with the Trivy version pinned in its input. On 2026-03-19 an attacker
  rewrote the tags of `trivy-action` and `setup-trivy` to malicious commits
  and published a malicious Trivy 0.69.4: anything that ran a tag reference in
  that window must treat its runner secrets as exposed
  ([GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)).
  Resolve the current safe release at run time and check the advisory.
- **Grype** (Apache-2.0): `anchore/scan-action`, pinned the same way.

Fail on fixable critical and high vulnerabilities; record accepted ones in
the scanner's ignore file with a reason and an expiry date.

## Verify

- `docker run --rm --read-only --cap-drop ALL --security-opt no-new-privileges <image>`
  starts and answers its health endpoint.
- `docker inspect --format '{{.Config.User}}' <image>` is a non-root UID.
- The scan job fails on a known-vulnerable test image and passes on the
  application's.

## Sources

[CIS Docker Benchmark](https://www.cisecurity.org/benchmark/docker),
[Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/),
[OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html),
[Docker build secrets](https://docs.docker.com/build/building/secrets/).
