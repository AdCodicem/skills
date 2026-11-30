#!/usr/bin/env bash
# Writes a small ASP.NET Core API with deliberate security gaps into the run's working directory.
set -euo pipefail

mkdir -p src/Orders.Api

cat > 'Orders.slnx' <<'FIXTURE'
<Solution>
  <Project Path="src/Orders.Api/Orders.Api.csproj" />
</Solution>
FIXTURE

cat > 'src/Orders.Api/Orders.Api.csproj' <<'FIXTURE'
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.Authentication.JwtBearer" Version="10.0.0" />
    <PackageReference Include="Microsoft.EntityFrameworkCore" Version="10.0.0" />
  </ItemGroup>
</Project>
FIXTURE

cat > 'src/Orders.Api/Program.cs' <<'FIXTURE'
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddDbContext<OrdersDb>(o => o.UseInMemoryDatabase("orders"));
builder.Services
    .AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.Authority = builder.Configuration["Auth:Authority"];
        options.TokenValidationParameters.ValidateAudience = false;
    });
builder.Services.AddAuthorization();
builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.AllowAnyOrigin().AllowAnyHeader().AllowAnyMethod()));

var app = builder.Build();

app.UseCors();
app.UseAuthentication();
app.UseAuthorization();

app.MapGet("/orders/{id}", async (string id, OrdersDb db) =>
    await db.Orders.FromSqlRaw($"SELECT * FROM Orders WHERE Id = '{id}'").FirstOrDefaultAsync());

app.MapPost("/orders", async (Order order, OrdersDb db) =>
{
    db.Orders.Add(order);
    await db.SaveChangesAsync();
    return Results.Created($"/orders/{order.Id}", order);
}).RequireAuthorization();

app.Run();

public class Order
{
    public string Id { get; set; } = "";
    public string CustomerId { get; set; } = "";
    public decimal Total { get; set; }
}

public class OrdersDb(DbContextOptions<OrdersDb> options) : DbContext(options)
{
    public DbSet<Order> Orders => Set<Order>();
}
FIXTURE

cat > 'src/Orders.Api/appsettings.json' <<'FIXTURE'
{
  "Auth": {
    "Authority": "https://idp.example.com/realms/shop"
  },
  "AllowedHosts": "*"
}
FIXTURE

cat > 'src/Orders.Api/Dockerfile' <<'FIXTURE'
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY . .
RUN dotnet publish -c Release -o /app

FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY --from=build /app .
ENTRYPOINT ["dotnet", "Orders.Api.dll"]
FIXTURE
