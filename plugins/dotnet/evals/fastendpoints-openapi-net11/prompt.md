---
description: fastendpoints documents a .NET 11 FastEndpoints API with FastEndpoints.OpenApi, not the NSwag-based Swagger package.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Add OpenAPI documentation to my FastEndpoints 9 API (net11.0). Program.cs today:

```csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddFastEndpoints();
var app = builder.Build();
app.UseFastEndpoints();
app.Run();
```

Show the updated Program.cs and the packages to add, don't write files.
