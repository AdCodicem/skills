#!/usr/bin/env bash
# Writes an outdated .NET 10 web API solution (relicensed packages, DateTime, migrations at startup).
set -euo pipefail

mkdir -p src/Shop.Api tests/Shop.Api.Tests

cat > 'Shop.slnx' <<'FIXTURE'
<Solution>
  <Project Path="src/Shop.Api/Shop.Api.csproj" />
  <Project Path="tests/Shop.Api.Tests/Shop.Api.Tests.csproj" />
</Solution>
FIXTURE

cat > 'LICENSE' <<'FIXTURE'
Copyright (c) 2026 Shop Inc. All rights reserved. Proprietary and confidential.
FIXTURE

cat > 'src/Shop.Api/Shop.Api.csproj' <<'FIXTURE'
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="MediatR" Version="13.0.0" />
    <PackageReference Include="AutoMapper" Version="15.0.0" />
    <PackageReference Include="Newtonsoft.Json" Version="13.0.3" />
    <PackageReference Include="Npgsql.EntityFrameworkCore.PostgreSQL" Version="10.0.0" />
  </ItemGroup>
</Project>
FIXTURE

cat > 'src/Shop.Api/Program.cs' <<'FIXTURE'
using MediatR;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<ShopDb>(o => o.UseNpgsql(builder.Configuration.GetConnectionString("shop")));
builder.Services.AddMediatR(c => c.RegisterServicesFromAssemblyContaining<Program>());
builder.Services.AddAutoMapper(typeof(Program));

var app = builder.Build();

using (var scope = app.Services.CreateScope())
{
    scope.ServiceProvider.GetRequiredService<ShopDb>().Database.Migrate();
}

app.MapPost("/orders", async (CreateOrder command, IMediator mediator) =>
    Results.Ok(await mediator.Send(command)));

app.Run();

public sealed record CreateOrder(string CustomerEmail, decimal Amount) : IRequest<Guid>;

public sealed class CreateOrderHandler(ShopDb db) : IRequestHandler<CreateOrder, Guid>
{
    public async Task<Guid> Handle(CreateOrder request, CancellationToken cancellationToken)
    {
        var order = new Order { Id = Guid.NewGuid(), CustomerEmail = request.CustomerEmail, Amount = request.Amount, CreatedAt = DateTime.Now };
        db.Orders.Add(order);
        await db.SaveChangesAsync(cancellationToken);
        return order.Id;
    }
}

public sealed class Order
{
    public Guid Id { get; set; }
    public string CustomerEmail { get; set; } = "";
    public decimal Amount { get; set; }
    public DateTime CreatedAt { get; set; }
}

public sealed class ShopDb(DbContextOptions<ShopDb> options) : DbContext(options)
{
    public DbSet<Order> Orders => Set<Order>();
}
FIXTURE

cat > 'src/Shop.Api/appsettings.json' <<'FIXTURE'
{
  "ConnectionStrings": { "shop": "Host=db;Database=shop;Username=shop;Password=Sup3rSecret!" }
}
FIXTURE

cat > 'tests/Shop.Api.Tests/Shop.Api.Tests.csproj' <<'FIXTURE'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="FluentAssertions" Version="8.0.0" />
    <ProjectReference Include="../../src/Shop.Api/Shop.Api.csproj" />
  </ItemGroup>
</Project>
FIXTURE
