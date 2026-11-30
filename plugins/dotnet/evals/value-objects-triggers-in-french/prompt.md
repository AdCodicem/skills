---
description: value-objects fires on a French primitive obsession request.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Dans notre API .NET 10, les identifiants de commande et de client sont des `Guid` partout et
on les a déjà inversés dans un appel. Évite la primitive obsession sur ces deux identifiants,
sans écrire de fichier :

```csharp
public Task<Order> AttachAsync(Guid orderId, Guid customerId, CancellationToken ct);
```
