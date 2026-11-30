---
description: fastendpoints validates with a FluentValidation validator and answers RFC 9457 problem details.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

In my FastEndpoints 9 API (net10.0), this endpoint accepts any payload. Reject a request with an
empty name or a quantity outside 1 to 1000 with a 400 whose body is a standard problem details
response. Show the code only, don't write files.

```csharp
public sealed class CreateProductEndpoint : Endpoint<CreateProductRequest, CreateProductResponse>
{
    public override void Configure() => Post("/products");

    public override async Task HandleAsync(CreateProductRequest req, CancellationToken ct)
        => await Send.OkAsync(new CreateProductResponse(Guid.CreateVersion7()));
}

public sealed record CreateProductRequest(string Name, int Quantity);
```
