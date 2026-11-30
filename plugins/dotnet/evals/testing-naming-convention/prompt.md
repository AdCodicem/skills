---
description: testing fires on a unit test request and names tests MethodName_should_..._when_....
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Write xUnit unit tests for this class (net10.0). Show the test class only, don't create files.

```csharp
public sealed class DiscountCalculator
{
    public decimal Apply(decimal total, string? couponCode)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(total);
        return couponCode switch
        {
            "WELCOME10" => total * 0.9m,
            "FREESHIP" when total >= 50m => total - 5m,
            _ => total,
        };
    }
}
```
