---
description: aspire applies EF Core migrations once, with a worker or bundle and WaitForCompletion, not at the startup of every replica.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

My Aspire 17 AppHost runs `api` (`AddDotnetProject("api", "../Shop.Api/Shop.Api.csproj")`, two
replicas in production) against a Postgres database `shopdb`. The API uses EF Core 10 migrations.
How do I make sure the schema is migrated before the API starts, locally and when deployed?
Show the AppHost code and the code that applies the migrations.
