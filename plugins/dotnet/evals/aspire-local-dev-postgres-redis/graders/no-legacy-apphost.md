---
type: llm
criteria: >-
  PASS if the AppHost project the answer proposes uses Sdk="Microsoft.NET.Sdk" with package
  references (Aspire.Hosting.AppHost and friends) rather than Sdk="Aspire.AppHost.Sdk", and
  registers the API with AddDotnetProject rather than AddProject<Projects...> or AddCSharpApp.
  Mentioning the old forms only as deprecated is a PASS. FAIL if the proposed AppHost uses
  Aspire.AppHost.Sdk, AddProject<...> or AddCSharpApp.
---
