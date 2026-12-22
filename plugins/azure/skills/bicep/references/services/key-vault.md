# Key Vault

Checked on 2026-12-12.

- First ask whether a vault is needed: a managed identity to SQL, Storage or
  another Azure service needs no secret. A vault is for third-party secrets
  (an OAuth client secret for Google or Apple sign-in, an SMTP password).
- **RBAC model.** From API `2026-02-01`, a new vault gets
  `enableRbacAuthorization: true` by default; set it explicitly anyway.
  Control-plane API versions before 2026-02-01 retire on 2027-02-27
  ([default](https://learn.microsoft.com/azure/key-vault/general/access-control-default)).
- Under RBAC, Owner and Contributor cannot read secret values: the app's
  identity needs *Key Vault Secrets User* (`4633458b-17de-408a-b874-0445c86b69e6`),
  a person setting secrets *Key Vault Secrets Officer*
  (`b86a8fe4-44ce-4948-aee5-eccb2c155cd7`). Contributor can still flip the
  permission model (a `vaults/write`): keep it in the template.
- **Names are global and outlive the vault.** Soft delete is always on
  (retention 7 to 90 days, default 90, set at creation only); a deleted
  vault's name stays reserved until purged or expired. Purging needs Owner or
  *Key Vault Purge Operator*. Purge protection is off by default and
  **irreversible** once on: no early purge, even by Microsoft
  ([soft delete](https://learn.microsoft.com/azure/key-vault/general/soft-delete-overview)).
  AVM `avm/res/key-vault/vault` (0.15.0) defaults purge protection to on and
  retention to 90: decide it explicitly; a solo project that may recreate the
  vault sets `enablePurgeProtection: false` and `softDeleteRetentionInDays: 7`.
- Stacks cannot delete Key Vault secrets: detach them.
- Secret values never go through Bicep parameters or outputs; set them with
  `az keyvault secret set` by a person, or create them once with
  `@onlyIfNotExists()`.
- Container Apps: a secret with `keyVaultUrl` (versionless, to follow
  rotation) and `identity` set to the user-assigned identity's resource ID
  ([secrets](https://learn.microsoft.com/azure/container-apps/manage-secrets)).
- Cost: Standard, about 0.03 EUR per 10,000 operations.
