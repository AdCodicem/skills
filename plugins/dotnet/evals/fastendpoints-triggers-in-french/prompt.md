---
description: fastendpoints fires on a French request to migrate an API to FastEndpoints 9.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Migre cette API vers FastEndpoints 9 (projet en net10.0), sans écrire de fichier :

```csharp
var app = builder.Build();
app.MapGet("/products/{id:int}", async (int id, ShopDb db) =>
    await db.Products.FindAsync(id) is { } p ? Results.Ok(p) : Results.NotFound());
app.Run();
```
