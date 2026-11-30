---
description: testing fires on a French request for tests of a C# handler.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Écris les tests unitaires de ce handler C# (net10.0), sans créer de fichier :

```csharp
public sealed class CancelOrderHandler(IOrderRepository orders)
{
    public async Task<bool> Handle(Guid orderId, CancellationToken ct)
    {
        var order = await orders.FindAsync(orderId, ct);
        if (order is null || order.IsShipped) return false;
        order.Cancel();
        await orders.SaveAsync(order, ct);
        return true;
    }
}
```
