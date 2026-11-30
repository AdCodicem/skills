# Guide: nuget.org trusted publishing, step by step

Walks the maintainer through the part of NuGet trusted publishing that only
they can do, on nuget.org and on GitHub, one step at a time. Use it:

- at step 8 of the workflow, for every repository whose .NET module publishes
  to nuget.org ([ecosystems/dotnet.md](../ecosystems/dotnet.md));
- when the user asks only for this ("set up trusted publishing for my NuGet
  package", "stop using our NuGet API key", "configure le trusted publishing
  NuGet");
- when `scripts/detect.py` reports a workflow whose `registry_secrets` lists a
  `NUGET_*` secret: that workflow pushes with a long-lived API key, so propose
  the migration (section "Migrating from an API key").

How it works: the publish job asks GitHub for an OIDC token, `NuGet/login`
exchanges it at nuget.org for an API key valid one hour, and the job pushes with
it. nuget.org accepts the exchange only when the token matches a **trusted
publishing policy** naming the repository owner, the repository, the workflow
file and, optionally, the environment
([trusted publishing](https://learn.microsoft.com/nuget/nuget-org/trusted-publishing)).
No secret is stored anywhere. API keys, by contrast, are capped at 30 days for
keys created since 2026-08-17, and every older key expired on 2026-11-01
([NuGet blog, 2026-08-03](https://devblogs.microsoft.com/dotnet/strengthening-nuget-supply-chain-security-reducing-api-key-lifetime/)):
a workflow that still reads one fails within a month of its last rotation.

## How to guide

- **One step per message.** Give the exact values to type (never "your
  repository name": the repository name), say what the user should see when the
  step worked, then wait for their answer before the next step.
- **Verify what can be verified** from here: files with the tools, GitHub with
  `gh`, nuget.org with its public APIs. Ask for the rest (a status text, a
  screenshot).
- **The user does every action on nuget.org**, and every deletion of a secret
  or a key, even when `gh` could do it: deleting a secret breaks the old
  workflow, so do it only after they say yes, and only after the first trusted
  publish succeeded.
- Never ask for, read or paste an API key, password or one-time code.
- Keep a short checklist of the steps at the top of the conversation and tick
  them as they pass; resume from it if the user comes back later.

## Before the first step: compute the values

Collect these yourself, then show them as one table the user will copy from:

| Value | Where it comes from |
| --- | --- |
| Repository owner and name | `git remote get-url origin` (`detect.py`'s `git.github`) |
| Workflow file | `release.yml` for stable releases, `preview.yml` for previews (complete tier): the file **name only**, never `.github/workflows/...` |
| Environment | `release` (and `preview`): the `environment:` of the job that runs `NuGet/login` |
| Visibility | `detect.py`'s `github.visibility`: a private repository changes step 4 |
| Package IDs | `<PackageId>` (or the project names) of every project with `<IsPackable>true</IsPackable>` |
| Package owner on nuget.org | existing packages: `https://azuresearch-usnc.nuget.org/query?q=packageid:<id>&prerelease=true` (field `owners`); new packages: the account or organization that should own them |

Check the workflow side matches before the user creates anything:

- the job that runs `NuGet/login` has `permissions: id-token: write` and
  `environment: release`, in the workflow file named above (with a reusable
  workflow, name the file that defines the job and test the first publish
  carefully: the docs do not say which of the two files the policy matches);
- `NuGet/login` is pinned by SHA and its step runs right before the push (the
  key lives one hour);
- `{{nuget-user}}` is still a placeholder in `release-publish.yml`: step 2
  fills it.

## Step 1: the nuget.org account

Ask the user to sign in on <https://www.nuget.org> with the account that owns
(or will own) the packages and to confirm two-factor authentication is on
(account settings). If the packages belong to a nuget.org **organization**, the
user must be an active member of it: a policy owned by an organization goes
inactive when its creator leaves the organization.

## Step 2: the profile name

Ask for the nuget.org **profile name** (the name in
`https://www.nuget.org/profiles/<name>`), never the email address. Check it:
`https://www.nuget.org/profiles/<name>` answers 200, and
`https://azuresearch-usnc.nuget.org/query?q=owner:<name>&prerelease=true`
lists the packages it owns. Write it into `release-publish.yml` in place of
`{{nuget-user}}` (and in the preview fragment). It is public information: a
repository variable is not needed. `NuGet/login` sends it with the token; it
names the user whose policy the token must match.

## Step 3: create the policy

Tell the user, with the values filled in:

1. On nuget.org, open the account menu (the profile name, top right), then
   **Trusted Publishing**, and create a new policy.
2. **Policy owner**: the account itself, or the organization that owns the
   packages. The policy covers every package of that owner.
3. **Repository Owner**: `{{owner}}`. **Repository**: `{{repo}}`.
4. **Workflow File**: `release.yml`. **Environment**: `release`.
5. If the form offers scopes or a package glob, restrict it to the package IDs
   from the table (for example `{{package}}.*`), and allow pushing new packages
   if a package has never been published.
6. Save, and report the status nuget.org shows for the policy.

At the complete tier, repeat with **Workflow File** `preview.yml` and
**Environment** `preview`. The values are case-insensitive.

## Step 4: the policy status

- **Active**: go on.
- **Temporarily active (7 days)**, usual for a private repository: nuget.org
  does not know the repository's GitHub IDs yet. The first successful publish
  within 7 days locks the policy to this repository and owner (so a deleted and
  recreated repository with the same name cannot reuse it). If the window ends
  first, the user restarts it from the policy page; plan the first release
  inside it.
- **Inactive**: the creator left the owning organization, or the organization
  is locked. Fix the membership, or recreate the policy under the right owner.

## Step 5: the GitHub environment

Check with `gh api repos/{{owner}}/{{repo}}/environments/release`: the
environment exists, has the required reviewer and is limited to `main`
(`scripts/github_settings.py` creates it; [settings](../settings.md)). The
policy's environment and this one must have the same name.

## Step 6: the first trusted publish

Start a release as [release](../areas/release.md) describes (the approved
dispatch of `release.yml`). In the run of the publish job, check:

- **NuGet login** succeeded (it prints no key: the output is masked);
- **Push to nuget.org** pushed every `.nupkg` and `.snupkg`;
- the version appears on `https://www.nuget.org/packages/<id>` (indexing can
  take a few minutes), and a temporarily active policy now shows **Active**.

| Symptom | Cause and fix |
| --- | --- |
| `NuGet/login` cannot get an OIDC token | the job lacks `permissions: id-token: write` |
| The token exchange is refused (401 or 403) | no policy matches: compare owner, repository, workflow file name and environment with the run; check the `user` input is the profile name of the policy's owner (or of a member of the owning organization); the repository was renamed or transferred after the policy was locked: create a new policy |
| The push is refused (403) | the package belongs to another owner than the policy's, the policy's scope or glob excludes it, or someone else reserved the ID prefix |
| The push fails with an expired or invalid key | more than one hour passed between login and push: keep the login step right before the push |
| The policy went inactive later | the 7-day window ended before a publish, or the creator left the organization (step 4) |

## Migrating from an API key

For a repository that already publishes with a `NUGET_*` secret:

1. Run steps 1 to 5 first: the old workflow keeps working meanwhile.
2. Replace the push steps that read the secret with the `release-publish.yml`
   fragment of the .NET module (login, then push with the short-lived key), in
   a pull request of its own (`ci: publish to nuget.org with trusted
   publishing`).
3. After the first trusted publish succeeded (step 6), and only then, ask the
   user before each deletion:
   - the GitHub secret: `gh secret list` (repository), `gh secret list --env
     release`, and organization secrets the repository can read; delete with
     `gh secret delete NUGET_API_KEY [--env release]` once they agree;
   - the API key on nuget.org (account menu, **API Keys**, **Delete**): the
     user does it. An expired key still shows there until deleted.
4. Run `scripts/detect.py` again: no workflow lists a `NUGET_*` secret in
   `registry_secrets`, and the publishing workflow lists `nuget` in
   `trusted_publishing`.

## Optional: reserve the ID prefix

A reserved prefix shows the verified mark on nuget.org and in Visual Studio,
and refuses packages under that prefix from anyone else. The user applies by
email to `account@nuget.org` with the owner's display name and the prefixes
(for example `{{package}}.*`). nuget.org refuses prefixes shorter than four
characters or made of generic words, and expects the packages to use a license
expression and an embedded icon
([ID prefix reservation](https://learn.microsoft.com/nuget/nuget-org/id-prefix-reservation)).
A prefix can be marked public, which keeps the mark but lets other owners
publish under it.

## Done when

- One active policy per publishing workflow (`release.yml`, and `preview.yml`
  at the complete tier), owned by the packages' owner.
- `release-publish.yml` has the profile name, no placeholder.
- A release published through trusted publishing.
- No `NUGET_*` secret in GitHub and no API key left on nuget.org for this
  repository.
