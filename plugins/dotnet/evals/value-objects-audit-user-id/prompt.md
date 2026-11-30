---
description: value-objects models CreatedBy and ModifiedBy as a UserId value object with a system actor.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

net10.0 Web API with EF Core 10 and AdCodicem.ValueObjects, users sign in through Keycloak
(OIDC, JWT bearer). Add CreatedBy/CreatedAt/ModifiedBy/ModifiedAt audit fields to our entities,
filled automatically, including when a background job saves changes. Short answer with code.
