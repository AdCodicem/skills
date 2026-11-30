---
description: testing stubs a third-party HTTP API in integration tests instead of calling it.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Our ASP.NET Core 10 minimal API has `POST /payments`, which calls the PayFast REST API
(`https://api.payfast.example/v2/charges`) through a typed `HttpClient` registered with
`builder.Services.AddHttpClient<PayFastClient>(c => c.BaseAddress = new(builder.Configuration["PayFast:BaseAddress"]!))`.
PayFast has a sandbox with test API keys. Write an integration test for the endpoint when
the charge succeeds, and one when PayFast answers 503. Code only, no files.
