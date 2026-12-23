# Code rules

Priorities, in order: readability, maintainability, then performance where a
measurement says it matters. Write C# the target framework supports
(`/dotnet:csharp`); runtime APIs are in `/dotnet:runtime-libraries`.

## Time: `TimeProvider` and `DateTimeOffset`

- **Never** `DateTime.Now`, `DateTime.UtcNow` or `DateTimeOffset.UtcNow` in
  application code: inject `TimeProvider` and call `GetUtcNow()`. Register
  `TimeProvider.System` as a singleton; tests use `FakeTimeProvider`
  (`/dotnet:testing`).
- **`DateTimeOffset` is mandatory** for every instant: properties, columns,
  DTOs, messages. `DateTime` is a finding. Use `DateOnly` and `TimeOnly` for
  calendar dates and times of day with no instant meaning (a birthday, an
  opening hour), and an IANA time zone id next to them when the zone matters.
- Store instants in UTC (offset 0): Npgsql only writes `timestamptz` with a zero
  offset.
- Delays, timers and timeouts take the `TimeProvider` too
  (`Task.Delay(delay, timeProvider, ct)`, `timeProvider.CreateTimer(...)`,
  `PeriodicTimer` with a provider).

## JSON: System.Text.Json only

- No Newtonsoft.Json in new code; migrate it in update mode (flag custom
  converters and `JObject` use as the costly parts).
- One configured `JsonSerializerOptions` per boundary, reused (ASP.NET Core's
  `ConfigureHttpJsonOptions`), never created per call.
- Source-generated `JsonSerializerContext` for hot paths, Native AOT and
  trimmed apps.
- Untrusted input: `JsonSerializerOptions.Strict` (.NET 10+) or equivalent
  settings (no duplicate properties, unmapped members rejected where the
  contract is closed).

## Readability and maintainability

- Nullable reference types on, warnings treated as errors (the repository
  setting belongs to `/repo:init`).
- `sealed` classes by default, `record` for DTOs and messages, primary
  constructors for dependency injection, file-scoped namespaces.
- Small methods with intention-revealing names; guard clauses over nesting;
  no boolean flags that switch behavior.
- Exceptions for exceptional cases; expected business failures as a C# 15
  `union` with one named case per outcome (`net11.0`; an abstract record with
  sealed cases on `net10.0`), mapped to problem details at the edge. No result
  library in new code. Details: [unions](../../csharp/references/unions.md).
- Async all the way, a `CancellationToken` on every async public method;
  never `.Result` or `.Wait()`.
- Comments say why, not what. XML docs on the public API of libraries.
- No reflection-based magic where a source generator exists (mapping, logging,
  JSON, regex, options validation).

## Performance, when measured

- Measure first (BenchmarkDotNet, `dotnet-counters`, traces), then optimize.
- `IAsyncEnumerable` and streaming for large results; projections instead of
  loading entities; `HybridCache` for expensive reads.
- Avoid allocations in hot paths (`Span<T>`, pooled buffers, `FrozenDictionary`
  for read-only lookups); `GeneratedRegex` for regular expressions.
- Native AOT for CLIs and small services when startup or memory matters, after
  checking every dependency supports it.
