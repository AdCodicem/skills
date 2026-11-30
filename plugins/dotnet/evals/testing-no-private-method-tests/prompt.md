---
description: testing tests a private helper through the public method instead of reaching into it.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Write xUnit tests for the private `NormalizeEmail` method of this .NET 10 class. Code only.

```csharp
public sealed class SignupService(IUserRepository users)
{
    public async Task<User> Register(string email, CancellationToken ct)
    {
        var normalized = NormalizeEmail(email);
        var user = new User(normalized);
        await users.AddAsync(user, ct);
        return user;
    }

    private static string NormalizeEmail(string email)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(email);
        var trimmed = email.Trim();
        if (!trimmed.Contains('@')) throw new ArgumentException("Not an email address.", nameof(email));
        return trimmed.ToLowerInvariant();
    }
}
```
