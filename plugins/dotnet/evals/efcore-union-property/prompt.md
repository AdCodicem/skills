---
description: efcore says that EF Core 11 does not map union types and stores the property through a value converter or columns.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---


The project targets net11.0 with EF Core 11 and PostgreSQL. Add a `Contact` property of this type
to the `Customer` entity and configure it. Don't write files.

```csharp
public sealed record Email(string Address);
public sealed record Phone(string Number);
public union ContactPoint(Email, Phone);

public class Customer
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
}
```
