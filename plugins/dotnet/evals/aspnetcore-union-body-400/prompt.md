---
description: aspnetcore explains why a union body is rejected under the web JSON defaults and gives a fix that works.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---


My net11.0 Minimal API answers 400 when I post `"ABC-42"` as JSON to this endpoint, but `42` works.
Why, and how do I fix it? Don't write files.

```csharp
public union ProductKey(int, string);

app.MapPost("/lookup", (ProductKey key, Catalog catalog) => catalog.Find(key));
```
