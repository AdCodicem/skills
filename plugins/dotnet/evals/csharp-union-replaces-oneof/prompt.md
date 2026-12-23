---
description: csharp proposes a union when it reviews net11.0 code that uses the OneOf package.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---


Review this code. The project targets net11.0 and references the OneOf package.
Keep the answer short, don't write files.

```csharp
public sealed record NotFound(int Id);
public sealed record Locked(DateTimeOffset Until);

public sealed class AccountReader(IAccountStore store)
{
    public async Task<OneOf<Account, NotFound, Locked>> GetAsync(int id, CancellationToken ct)
    {
        var account = await store.FindAsync(id, ct);
        if (account is null) return new NotFound(id);
        if (account.LockedUntil is { } until) return new Locked(until);
        return account;
    }
}

public static class AccountPage
{
    public static string Render(OneOf<Account, NotFound, Locked> result) => result.Match(
        account => account.Name,
        notFound => $"No account {notFound.Id}",
        locked => $"Locked until {locked.Until}");
}
```
