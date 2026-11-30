# Observability

Three signals, one pipeline: logs, traces and metrics leave the process over
OTLP, correlated by trace id. Locally they reach the Aspire dashboard; in
production, an OpenTelemetry collector or a vendor endpoint chosen by
configuration (`OTEL_EXPORTER_OTLP_ENDPOINT`), never by code.

## Logging in code: `ILogger` with `[LoggerMessage]`

Code depends on `Microsoft.Extensions.Logging` only, never on Serilog types.
Declare log messages with the source generator, in a `static partial class`
next to the feature or as partial methods on the class that logs:

```csharp
internal static partial class OrderLog
{
    [LoggerMessage(Level = LogLevel.Information, Message = "Order {OrderId} created for {CustomerId}")]
    public static partial void OrderCreated(this ILogger logger, OrderId orderId, CustomerId customerId);
}
```

- Message templates with named placeholders, never string interpolation.
- One event per meaningful business step or failure; no "entering method" noise.
- Never log secrets, tokens, connection strings or personal data in clear
  (`Microsoft.Extensions.Compliance.Redaction` for classified data; see
  `/security:harden`).
- Libraries log through an optional `ILogger<T>` and never configure providers.

## Serilog as the host provider

The host (API, worker) uses Serilog as the logging provider: enrichment,
console formatting, configuration from `appsettings`, and export over OTLP with
`Serilog.Sinks.OpenTelemetry`. The wiring, and the rule of exactly one OTLP log
path, are in `/dotnet:aspire` (`references/service-defaults.md`): reuse it even
without an AppHost, in a `ServiceDefaults`-style shared project. CLI tools log
to the console only.

## Traces and metrics: OpenTelemetry

- `OpenTelemetry.Extensions.Hosting` with ASP.NET Core, `HttpClient`, runtime
  and database instrumentation; ASP.NET Core 11 emits semantic-convention
  traces natively (`AddSource("Microsoft.AspNetCore")`).
- Custom spans with an `ActivitySource` per module and custom metrics with a
  `Meter` per module (`Shop.Orders`), created once and registered with
  `AddSource` and `AddMeter`. Business metrics (orders created, payment
  failures) at the standard tier and up.
- Resource attributes from `OTEL_SERVICE_NAME` and `OTEL_RESOURCE_ATTRIBUTES`.
- Health checks: `/health` (readiness, with dependencies) and `/alive`
  (liveness, no dependencies), as ServiceDefaults maps them; expose them
  outside development only behind the platform's probes.

## Workers

Each message or job runs in its own `Activity` with the trace context taken
from the message headers, logs the message id, and records duration and
outcome metrics. A worker reports unhealthy when its loop stops.
