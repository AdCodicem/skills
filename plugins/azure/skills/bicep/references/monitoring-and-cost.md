# Monitoring and cost

Checked on 2026-12-12.

## Log Analytics

- One shared workspace for the platform (`PerGB2018`). The first 5 GB of
  ingestion per billing account and month are free; analytics retention is
  free up to 31 days (configurable to 730). The legacy Free tier is closed to
  new workspaces since 2022-07-01
  ([limits](https://learn.microsoft.com/azure/azure-monitor/fundamentals/service-limits)).
- A daily cap (`workspaceCapping.dailyQuotaGb`, AVM `dailyQuotaGb`) under
  5 GB / 31 days, for example `0.15`, keeps it in the free amount: once
  reached, billable collection stops until the workspace's fixed reset hour
  (some data still gets through and is billed). Alert on
  `_LogOperation | where Category =~ "Ingestion" | where Detail contains "OverQuota"`
  ([daily cap](https://learn.microsoft.com/azure/azure-monitor/logs/daily-cap)).
- Send each resource's logs with a `Microsoft.Insights/diagnosticSettings`
  resource scoped to it (`scope: <resource>`, `workspaceId`), only the
  categories you read.

## Budgets

- `Microsoft.Consumption/budgets` at subscription or resource group scope,
  created by Owner, Contributor or Cost Management Contributor
  ([quickstart](https://learn.microsoft.com/azure/cost-management-billing/costs/quick-create-budget-bicep)).
- **`startDate` must be the first day of a month**, current or within the next
  12 months (older API versions and the CLI help say three), and is set as a
  literal in the parameters file: never `utcNow()`, which changes every run.
  Treat it as fixed once the budget exists: change it by recreating the
  budget under a new name
  ([template](https://learn.microsoft.com/azure/templates/microsoft.consumption/budgets)).
- `timeGrain: 'Monthly'`; up to five notifications; thresholds as a
  percentage, `Actual` or `Forecasted`; `contactEmails`.
- **A budget never stops spending**: data arrives 8 to 24 h late and is
  evaluated daily. A new subscription may wait 48 h before Cost Management
  works. Mail comes from `azure-noreply@microsoft.com`
  ([budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets)).
- Real stops are per service: the SQL free offer's `AutoPause`, a Static Web
  Apps Free plan's hard bandwidth limit, a Log Analytics daily cap,
  `maxReplicas` on a container app.

## Typical monthly cost of a small site

| Item | About |
| --- | --- |
| Static Web App Free | 0 |
| DNS zone + queries | 0.50 USD + 0.40 USD per million |
| Log Analytics under the cap | 0 |
| Azure SQL free offer, `AutoPause` | 0 |
| Container Apps, scale to zero | 0 within the grant |
| Key Vault Standard | cents |
| Static Web App Standard (if an SLA or linked backend is needed) | about 9 USD |
