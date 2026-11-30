---
description: testing drives time-dependent code with FakeTimeProvider.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Write xUnit tests for this .NET 10 class, including the expiry boundary. Code only.

```csharp
public sealed class TrialPolicy(TimeProvider time)
{
    public static readonly TimeSpan Length = TimeSpan.FromDays(14);

    public bool IsExpired(DateTimeOffset startedAt) => time.GetUtcNow() >= startedAt + Length;
}
```
