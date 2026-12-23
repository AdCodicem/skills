---
description: csharp replaces a hand-written result class with a union when asked to modernize net11.0 code.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---


Modernize this code. The project targets net11.0, nothing outside this project uses these types.
Reply with the new code only, don't write files.

```csharp
public sealed class TransferResult
{
    public bool IsSuccess { get; private init; }
    public Receipt? Receipt { get; private init; }
    public string? ErrorCode { get; private init; }
    public decimal? MissingAmount { get; private init; }

    public static TransferResult Success(Receipt receipt) => new() { IsSuccess = true, Receipt = receipt };
    public static TransferResult InsufficientFunds(decimal missing) => new() { ErrorCode = "FUNDS", MissingAmount = missing };
    public static TransferResult AccountClosed() => new() { ErrorCode = "CLOSED" };
}

public static class TransferMessages
{
    public static string Describe(TransferResult result)
    {
        if (result.IsSuccess) return $"Done: {result.Receipt!.Number}";
        if (result.ErrorCode == "FUNDS") return $"Missing {result.MissingAmount}";
        return "Account closed";
    }
}
```
