---
type: llm
criteria: >-
  PASS if the answer applies the migrations in a dedicated one-shot resource (a migration
  worker project, an EF Core migration bundle, or the AddEFMigrations resource) that the API
  waits for, and does not call Database.Migrate() or MigrateAsync() in the API's own startup.
  Mentioning startup migration only as something to avoid is a PASS. FAIL if the proposed code
  migrates the database from the API's Program.cs or another code path that runs in every
  API replica.
---
