# Data protection

Requirements: ASVS 5.0 V14 (Data Protection); Top 10:2025 A04 Cryptographic
Failures; GDPR principles when personal data is processed.

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| Data is classified (public, internal, personal, regulated) and the classification is written down next to the model or in the threat model | L2 | Documentation, data classification attributes |
| Storage is encrypted at rest (database, disks, backups, object storage), with keys managed by the platform or by the customer for regulated data | L1 (customer-managed keys at L3) | IaC |
| Sensitive fields beyond disk encryption (government identifiers, health data) are encrypted or tokenized at the application level | L3 | Model |
| Responses return only the fields the caller needs (output models) | L1 | See [authorization](authorization.md) |
| Sensitive data is not cached by browsers or shared caches (`Cache-Control: no-store`), not put in URLs, not stored in browser storage | L1 | Headers, client code |
| Application-level protection keys (cookie and token encryption) are shared across instances, persisted and encrypted at rest | L1 for several instances | See the ecosystem module (Data Protection in .NET) |
| Retention: each kind of personal data has a retention period and a deletion job; backups follow it | L2 | Jobs, documentation |
| Users' rights (export, deletion) can be served without manual database work | L2 for personal data | Endpoints or procedures |
| Test and development environments use synthetic or anonymized data, never production copies | L2 | Seed data, runbooks |

## Fixes

- Add the classification as code where the framework allows it (it feeds
  redaction in [logging](logging.md)).
- Turn on platform encryption and private networking in IaC (through
  `/repo:init`'s infrastructure files, reviewed here).
- Add retention jobs with tests, starting with logs and audit data.

## Verify

- The IaC shows encryption at rest on every data store.
- A response of each main endpoint contains no field outside its output
  model.
- The retention job deletes data past its period in a test.

## Sources

[OWASP User Privacy Protection Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/User_Privacy_Protection_Cheat_Sheet.html),
[OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html),
[GDPR article 5](https://eur-lex.europa.eu/eli/reg/2016/679/oj).
