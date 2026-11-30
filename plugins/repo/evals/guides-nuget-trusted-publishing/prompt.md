---
description: repo:init fires on a request to replace a NuGet API key with trusted publishing, and guides the nuget.org policy step by step instead of dumping every step at once.
max_turns: 15
allowed_tools: [Skill, Read, Glob, Grep]
---

Our C# library on GitHub still publishes to nuget.org with a NUGET_API_KEY
secret in the release workflow. Je veux passer au trusted publishing :
accompagne-moi pas à pas dans la configuration sur nuget.org. Don't change any
file yet.
