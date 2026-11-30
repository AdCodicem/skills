---
description: aspire declares an API key as a secret parameter of the AppHost.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

My Aspire 17 AppHost runs an API (`builder.AddDotnetProject("api", "../Api/Api.csproj")`). The API
needs the API key of our payment provider. How do I pass it from the AppHost so it is never
committed? Show the AppHost code and how I set the value locally.
