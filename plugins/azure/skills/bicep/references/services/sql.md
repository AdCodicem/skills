# Azure SQL Database

Checked on 2026-12-12.

## Free offer

- A serverless General Purpose database with `useFreeLimit: true`:

  ```bicep
  resource db 'Microsoft.Sql/servers/databases@<api>' = {
    parent: server
    name: databaseName
    location: location
    sku: { name: 'GP_S_Gen5', tier: 'GeneralPurpose', family: 'Gen5', capacity: 2 }
    properties: {
      useFreeLimit: true
      freeLimitExhaustionBehavior: 'AutoPause'   // or 'BillOverUsage'
      maxSizeBytes: 34359738368                  // 32 GB
      requestedBackupStorageRedundancy: 'Local'
    }
  }
  ```

  Without `useFreeLimit` the same SKU is billed
  ([free offer](https://learn.microsoft.com/azure/azure-sql/database/free-tier)).
- Per database and month: 100,000 vCore-seconds, 32 GB data, 32 GB backup;
  up to 10 free databases per subscription; unused seconds do not carry over.
- `AutoPause`: once the allowance is spent, the database is **inaccessible
  until the next month**. `BillOverUsage` keeps it running at the serverless
  rate and **cannot be switched back** to `AutoPause`.
- Auto-pause after 15 minutes of inactivity, fixed. An open connection pool or
  a health probe that touches the database keeps it awake and eats the
  allowance in days: no database call in liveness probes, and alert on the
  "Free amount remaining" metric.
- No SLA, 7-day point-in-time restore, local backups; an existing database
  cannot be converted or copied into the free offer
  ([FAQ](https://learn.microsoft.com/azure/azure-sql/database/free-tier-faq)).
- The region of the first free database binds every free database of the
  subscription. Availability in `francecentral` is suggested by its price
  meters but not documented: confirm with a validation before committing.
- AVM `avm/res/sql/server` (0.23.2) exposes `useFreeLimit`; its database
  `autoPauseDelay` defaults to -1 (disabled), which may conflict with the free
  offer: pass 15 or check with what-if.

## Authentication

- **Entra-only** on the server (no SQL logins, no password to keep):

  ```bicep
  administrators: {
    administratorType: 'ActiveDirectory'
    azureADOnlyAuthentication: true
    login: adminGroupName
    sid: adminGroupObjectId
    principalType: 'Group'   // 'User' or 'Application' (managed identity)
    tenantId: tenant().tenantId
  }
  ```

- **Database users are T-SQL, not ARM.** The app's managed identity gets
  access with `CREATE USER [<identity name>] FROM EXTERNAL PROVIDER; ALTER
  ROLE db_datareader ADD MEMBER ...`, run by an Entra admin. Run by a service
  principal (a CI identity), it needs the **server's** identity to hold
  Microsoft Graph read rights (`Application.Read.All` or Directory Readers),
  which only a Privileged Role Administrator grants. Without Graph rights:
  `CREATE USER [name] WITH SID = <client id as binary>, TYPE = E`
  ([service principals](https://learn.microsoft.com/azure/azure-sql/database/authentication-aad-service-principal)).
  Simplest for a solo maintainer: run it once by hand as the admin, or from
  a migration step running as the admin group.
- Connection string from the app (user-assigned identity):
  `Server=tcp:<server>.database.windows.net,1433;Database=<db>;Authentication=Active Directory Managed Identity;User ID=<client id>;Encrypt=True`.
  `Active Directory Default` is for development. SqlClient 7+ needs the
  `Microsoft.Data.SqlClient.Extensions.Azure` package for these modes
  ([SqlClient auth](https://learn.microsoft.com/sql/connect/ado-net/sql/azure-active-directory-authentication)).

## Network

- The `0.0.0.0` rule ("Allow Azure services") admits every Azure tenant's
  traffic: acceptable only with Entra-only authentication and least-privilege
  users. Private endpoints need a VNet, a VNet-integrated Container Apps
  environment and an hourly charge: out of a 20 EUR budget.
- Local development: a firewall rule for the developer's IP, added by hand,
  never in the template.

## Protection

- A `CanNotDelete` lock on the server, created by the owner. A stack in
  `detachAll` never deletes the database, but a manual deletion would.
