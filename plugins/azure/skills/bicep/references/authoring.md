# Writing Bicep

Checked on 2026-12-12 against Bicep v0.49.2. Re-check the version with
`az bicep version` and the
[releases](https://github.com/Azure/bicep/releases) before relying on a feature
newer than the one the repository pins.

## Layout and scope

- One entry point per deployment scope: `main.bicep` with
  `targetScope = 'subscription'` when it creates resource groups, budgets or
  subscription-level role assignments; `targetScope = 'resourceGroup'` for a
  site's own resources.
- One `.bicepparam` per entry point and environment (`using 'main.bicep'`):
  every value lives there, `main.bicep` holds no literal region, name or
  amount. A parameter file can `extends` a shared one (Bicep 0.44.1+): one
  `extends`, `base.<param>` to reuse a parent value, and every intermediate
  file says `using none`
  ([extend](https://learn.microsoft.com/azure/azure-resource-manager/bicep/bicep-extend)).
- `modules/` for local modules once a file grows; a module call at another
  scope uses `scope: resourceGroup(name)`.
- Give a resource type that exists in few regions **its own location
  parameter** (`staticWebAppLocation`), never `resourceGroup().location`.

## Azure Verified Modules

- `br/public:avm/res/<provider>/<type>:<x.y.z>`, pinned to an exact version.
  Modules at 0.x may break in a minor: read the module's changelog before a
  minor bump ([AVM](https://azure.github.io/Azure-Verified-Modules/)).
- Latest tags: `https://mcr.microsoft.com/v2/bicep/avm/res/<path>/tags/list`,
  or the `use-recent-module-versions` linter rule.
- A raw `resource` only where no module fits: role assignments, custom roles,
  child records the module does not expose, a property the module lags on.
- When an AVM module hides a property you need (a DNS record's TTL, a
  database's `useFreeLimit`), check the module's `main.json` parameters first;
  if absent, write the raw resource rather than patching around the module.

## Language features worth using

Versions are those in which the feature became generally available
([feature availability](https://learn.microsoft.com/azure/azure-resource-manager/bicep/feature-availability)).

| Feature | Since | Use it for |
| --- | --- | --- |
| User-defined types, `@export()` / `import` | 0.25.3 | Typed parameters (`type site = { name: string, ... }`) shared across files |
| User-defined functions | 0.26.54 | Naming conventions computed once |
| Secure outputs (`@secure()` on an output) | 0.35.1, language version 2.0 | Passing a secret between modules without logging it |
| `@onlyIfNotExists()` | 0.38.3, language version 2.0 | Create once, never overwrite (a seed secret) |
| Multi-line interpolated strings | 0.40.2 | KQL, scripts |
| `bicep snapshot` | 0.41.2 | Diff the compiled intent of a change without Azure access |
| Extendable `.bicepparam` | 0.44.1 | Shared values plus per-site overrides |
| `@retryOn([codes], count)` | 0.45.6 | Replication-delay errors such as `PrincipalNotFound` (resources only, not modules) |
| `@nullIfNotFound()` on `existing` | 0.48.1 | Optional lookups; compare to `null`, `.id` is computed statically and is never null |

- `deployer()` returns `{ objectId, tenantId, userPrincipalName }`; the user
  principal name is empty for a managed identity
  ([deployment functions](https://learn.microsoft.com/azure/azure-resource-manager/bicep/bicep-functions-deployment)).
- On a `module`, only `@batchSize` and `@description` are allowed (BCP128
  otherwise).
- `@batchSize(1)` on a loop serializes it: required for federated credentials
  of one identity ([identity](identity-and-rbac.md#federated-credentials)).

## Linter

Warnings do not fail `az bicep build`: set the rules that must block to
`error` in `bicepconfig.json`
([linter](https://learn.microsoft.com/azure/azure-resource-manager/bicep/linter)).

- Turn on (off by default): `no-hardcoded-location`,
  `no-loc-expr-outside-params`, `explicit-values-for-loc-params`,
  `use-user-defined-types`, `what-if-short-circuiting`,
  `no-hardcoded-outputs`, `use-resource-id-functions`.
- Make errors: `secure-parameter-default`, `use-secure-value-for-secure-inputs`,
  `secure-params-in-parameters-file`, `outputs-should-not-contain-secrets`,
  `no-unused-params`, `no-unused-vars`, `use-stable-resource-identifiers`.
- Keep as warnings (they turn red with time, not with a change):
  `use-recent-api-versions`, `use-recent-module-versions`.

## Idempotence rules

- Names are deterministic: `guid(scope, principalId, roleDefinitionId)` for a
  role assignment, never `newGuid()` outside a parameter default.
- No `utcNow()` in a resource property: every deployment would change it. Use
  it only as a parameter default, and never for a budget's `startDate`
  ([budgets](monitoring-and-cost.md#budgets)).
- Secrets: never a parameter default, never an output without `@secure()`;
  prefer managed identities over secrets altogether.
- Child resources of a resource managed elsewhere (a record in a zone created
  by another stack) are declared through `existing` and the child's `parent`.

## Validate locally

```bash
az bicep lint --file main.bicep
az bicep build --file main.bicep --stdout > /dev/null
az bicep build-params --file main.bicepparam --stdout > /dev/null
az bicep format --file main.bicep        # CI: run it per file and fail on a diff
```

Then preview against Azure: what-if at the stack's scope
([stacks](stacks-and-pipeline.md#what-if)).
