#!/usr/bin/env bash
# Writes a .NET 10 web API solution without Aspire into the run's working directory.
set -euo pipefail

mkdir -p src/Shop.Api

cat > 'Shop.slnx' <<'FIXTURE'
<Solution>
  <Project Path="src/Shop.Api/Shop.Api.csproj" />
</Solution>
FIXTURE

cat > 'global.json' <<'FIXTURE'
{ "sdk": { "version": "10.0.100", "rollForward": "latestFeature" } }
FIXTURE

cat > 'src/Shop.Api/Shop.Api.csproj' <<'FIXTURE'
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
FIXTURE

cat > 'src/Shop.Api/Program.cs' <<'FIXTURE'
var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/products", () => new[] { "keyboard", "mouse" });

app.Run();
FIXTURE
