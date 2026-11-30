# Events, commands, job queues, idempotency

All of this ships with the `FastEndpoints` package (`FastEndpoints.Messaging`
and `FastEndpoints.JobQueues` are standalone packages for projects without
endpoints). Use them when the project has adopted FastEndpoints; in a Minimal
API project, prefer plain handlers or the solution's existing mediator.

## Contents

- [Event bus](#event-bus)
- [Command bus](#command-bus)
- [Job queues](#job-queues)
- [EF Core storage provider](#ef-core-storage-provider)
- [Distributed processing](#distributed-processing)
- [HTTP idempotency](#http-idempotency)
- [Financial idempotency](#financial-idempotency)

## Event bus

In-process publish/subscribe: one event, any number of handlers, no result.

```csharp
public sealed record OrderPlaced(OrderId OrderId, DateTimeOffset PlacedAt) : IEvent;

public sealed class SendOrderConfirmation(IServiceScopeFactory scopes) : IEventHandler<OrderPlaced>
{
    public async Task HandleAsync(OrderPlaced e, CancellationToken ct)
    {
        await using var scope = scopes.CreateAsyncScope();     // handlers are singletons
        var mailer = scope.ServiceProvider.GetRequiredService<IOrderMailer>();
        await mailer.SendConfirmationAsync(e.OrderId, ct);
    }
}

// in an endpoint, or anywhere for an IEvent
await PublishAsync(new OrderPlaced(order.Id, time.GetUtcNow()), Mode.WaitForAll, ct);
await new OrderPlaced(order.Id, time.GetUtcNow()).PublishAsync(Mode.WaitForNone, ct);
```

- Handlers are discovered automatically and are **singletons** built from the
  root provider: never inject a scoped service in their constructor (v9 throws
  when scope validation is on).
- `Mode.WaitForAll` (default) awaits every handler; `WaitForAny`; `WaitForNone`
  is fire-and-forget: exceptions are not observed by the caller and nothing is
  persisted. For work that must survive a crash, queue a job instead, or use the
  solution's outbox.
- In-process only: publishing does not cross service boundaries (the remote
  event hub of `FastEndpoints.Messaging.Remote` uses gRPC; prefer the
  solution's broker for integration events).

## Command bus

One command, exactly one handler, optional result.

```csharp
public sealed record ReserveStock(OrderId OrderId, IReadOnlyList<OrderLine> Lines) : ICommand<Reservation>;

public sealed class ReserveStockHandler(InventoryDbContext db) : ICommandHandler<ReserveStock, Reservation>
{
    public async Task<Reservation> ExecuteAsync(ReserveStock command, CancellationToken ct) { /* ... */ }
}

var reservation = await new ReserveStock(order.Id, req.Lines).ExecuteAsync(ct);
```

- `ICommand` (no result, the handler returns `Task`) or `ICommand<TResult>`.
  `Void` is a `readonly struct` since 9.0: a `where TResult : class` constraint
  over `ICommand<TResult>` no longer accepts it.
- Handlers are created per execution: constructor injection of scoped
  services works inside an HTTP request. Executed outside a request (a job, a
  hosted service), a scoped dependency throws: inject `IServiceScopeFactory`
  and create a scope. Do not register handlers in DI yourself.
- Middleware (`ICommandMiddleware<TCommand, TResult>`) for cross-cutting
  behavior: `AddCommandMiddleware(c => c.Register(typeof(LoggingMiddleware<,>)))`.
- Streaming commands (8.2): `IStreamCommand<T>` with an
  `IStreamCommandHandler<TCommand, T>` returning `IAsyncEnumerable<T>`.
  `FastEndpoints.CommandRules` (8.3) dispatches by rule.
- Inside a FastEndpoints app it covers what MediatR (now commercial) was used
  for. Do not add FastEndpoints to a Minimal API project only for this.

## Job queues

A queued command runs in the background, persisted by a storage provider you
write, with per-command concurrency, time limits, retries, cancellation,
results and progress.

```csharp
builder.Services.AddFastEndpoints()
    .AddJobQueues<JobRecord, JobStorageProvider>();

app.UseFastEndpoints();
app.UseJobQueues(o =>
{
    o.MaxConcurrency = 4;                                   // per command type
    o.ExecutionTimeLimit = TimeSpan.FromMinutes(5);         // cancelled and retried after that
    o.LimitsFor<GenerateInvoicePdf>(maxConcurrency: 1, timeLimit: TimeSpan.FromMinutes(2));
    o.IdempotencyKeyFor<GenerateInvoicePdf>(c => c.InvoiceId.ToString());  // 8.3
});

// queue from an endpoint or a handler; the job record uses DateTime (UTC)
var now = time.GetUtcNow();
var trackingId = await new GenerateInvoicePdf(invoice.Id)
    .QueueJobAsync(executeAfter: now.AddMinutes(1).UtcDateTime, expireOn: now.AddDays(1).UtcDateTime, ct: ct);

await JobTracker<GenerateInvoicePdf>.CancelJobAsync(trackingId, ct);     // or inject IJobTracker<T>
```

- One queue per command type. Default concurrency is the processor count,
  default expiry 4 hours, no default time limit.
- Handlers must honor the cancellation token: cancellation and time limits go
  through it.
- Job handlers run outside any HTTP request: inject `IServiceScopeFactory` and
  create a scope per execution for a `DbContext` or other scoped services.
- `OnHandlerExecutionFailureAsync` decides retries: leave the record for an
  immediate retry, push `ExecuteAfter` for a backoff, or complete it to give up.
  Log the exception there.
- Results: implement `IJobResultStorage` on the record and `IJobResultProvider`
  on the provider, then `JobTracker<T>.GetJobResultAsync<TResult>(trackingId)`.
  Progress: `ITrackableJob<JobResult<T>>` and `tracker.StoreJobResultAsync(...)`.
- Idempotent queueing (8.3): the record implements `IHasIdempotencyKey`, the
  provider enforces a unique index on `(QueueID, IdempotencyKey)` and throws
  `DuplicateJobException(existingTrackingId, key, queueId)` on violation;
  `QueueJobAsync` then returns the existing tracking id.
- The library reads the clock with `DateTime.UtcNow` (no `TimeProvider`):
  tests that depend on scheduling wait on the tracker, not on a fake clock.

## EF Core storage provider

The provider is a singleton called concurrently: create a short-lived context
per call from a pooled factory, never inject a `DbContext`. Serialize the
command yourself (EF Core cannot map `object`).

```csharp
public sealed class JobRecord : IJobStorageRecord, IJobResultStorage, IHasIdempotencyKey
{
    public Guid Id { get; set; }
    public string QueueID { get; set; } = null!;
    public Guid TrackingID { get; set; }
    public DateTime ExecuteAfter { get; set; }             // UTC, library contract
    public DateTime ExpireOn { get; set; }
    public DateTime DequeueAfter { get; set; }             // distributed processing lease
    public bool IsComplete { get; set; }
    public string? IdempotencyKey { get; set; }
    public string CommandJson { get; set; } = null!;
    public string? ResultJson { get; set; }

    [NotMapped] public object Command { get; set; } = null!;
    [NotMapped] public object? Result { get; set; }

    TCommand IJobStorageRecord.GetCommand<TCommand>() => JsonSerializer.Deserialize<TCommand>(CommandJson)!;
    void IJobStorageRecord.SetCommand<TCommand>(TCommand command) => CommandJson = JsonSerializer.Serialize(command);
    TResult? IJobResultStorage.GetResult<TResult>() where TResult : default
        => ResultJson is null ? default : JsonSerializer.Deserialize<TResult>(ResultJson);
    void IJobResultStorage.SetResult<TResult>(TResult result) => ResultJson = JsonSerializer.Serialize(result);
}

public sealed class JobStorageProvider(IDbContextFactory<JobsDbContext> factory, TimeProvider time)
    : IJobStorageProvider<JobRecord>, IJobResultProvider
{
    public bool DistributedJobProcessingEnabled => false;  // true with several instances (see below)

    public async Task StoreJobAsync(JobRecord job, CancellationToken ct)
    {
        await using var db = await factory.CreateDbContextAsync(ct);
        db.Jobs.Add(job);
        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateException ex) when (job.IdempotencyKey is not null
                                            && ex.InnerException is PostgresException { SqlState: PostgresErrorCodes.UniqueViolation })
        {
            var existing = await db.Jobs.AsNoTracking()
                .SingleAsync(j => j.QueueID == job.QueueID && j.IdempotencyKey == job.IdempotencyKey, ct);
            throw new DuplicateJobException(existing.TrackingID, job.IdempotencyKey, job.QueueID);
        }
    }

    public async Task<ICollection<JobRecord>> GetNextBatchAsync(PendingJobSearchParams<JobRecord> p)
    {
        await using var db = await factory.CreateDbContextAsync(p.CancellationToken);
        return await db.Jobs.AsNoTracking().Where(p.Match).OrderBy(j => j.ExecuteAfter)
            .Take(p.Limit).ToListAsync(p.CancellationToken);       // a materialized collection (8.0)
    }

    public async Task MarkJobAsCompleteAsync(JobRecord job, CancellationToken ct)
    {
        await using var db = await factory.CreateDbContextAsync(ct);
        await db.Jobs.Where(j => j.Id == job.Id).ExecuteUpdateAsync(s => s.SetProperty(j => j.IsComplete, true), ct);
    }

    public async Task CancelJobAsync(Guid trackingId, CancellationToken ct)
    {
        await using var db = await factory.CreateDbContextAsync(ct);
        await db.Jobs.Where(j => j.TrackingID == trackingId).ExecuteUpdateAsync(s => s.SetProperty(j => j.IsComplete, true), ct);
    }

    public async Task OnHandlerExecutionFailureAsync(JobRecord job, Exception exception, CancellationToken ct)
    {
        var retryAt = time.GetUtcNow().AddMinutes(1).UtcDateTime;
        await using var db = await factory.CreateDbContextAsync(ct);
        await db.Jobs.Where(j => j.Id == job.Id).ExecuteUpdateAsync(s => s
            .SetProperty(j => j.ExecuteAfter, retryAt)
            .SetProperty(j => j.DequeueAfter, retryAt), ct);
    }

    public async Task PurgeStaleJobsAsync(StaleJobSearchParams<JobRecord> p)   // called hourly
    {
        await using var db = await factory.CreateDbContextAsync(p.CancellationToken);
        await db.Jobs.Where(p.Match).ExecuteDeleteAsync(p.CancellationToken);
    }

    public async Task StoreJobResultAsync<TResult>(Guid trackingId, TResult result, CancellationToken ct)
    {
        await using var db = await factory.CreateDbContextAsync(ct);
        var job = await db.Jobs.SingleAsync(j => j.TrackingID == trackingId, ct);
        ((IJobResultStorage)job).SetResult(result);
        await db.SaveChangesAsync(ct);
    }

    public async Task<TResult?> GetJobResultAsync<TResult>(Guid trackingId, CancellationToken ct)
    {
        await using var db = await factory.CreateDbContextAsync(ct);
        var job = await db.Jobs.AsNoTracking().SingleOrDefaultAsync(j => j.TrackingID == trackingId, ct);
        return job is null ? default : ((IJobResultStorage)job).GetResult<TResult>();
    }
}
```

- Catch only the unique violation (Npgsql `23505` above; SQL Server
  `SqlException` numbers 2601 and 2627): any other `DbUpdateException` must
  surface.
- Register the factory: `builder.Services.AddPooledDbContextFactory<JobsDbContext>(o => o.UseNpgsql(...))`
  (or the Aspire client integration), and keep jobs in their own context or
  schema, with migrations.
- Indexes: `(QueueID, IsComplete, ExecuteAfter)`, plus `DequeueAfter` when
  distributed, plus a unique filtered index on `(QueueID, IdempotencyKey)`
  where the key is not null.
- Commands are serialized as JSON: keep them small (ids, not aggregates), and
  version their shape like any persisted contract. Value objects serialize as
  their underlying value.
- `DequeueAfter` is optional on the interface: map it only when distributed.

## Distributed processing

With several instances sharing the store (8.0):

1. `DistributedJobProcessingEnabled => true`.
2. Map `DequeueAfter` (a lease timestamp).
3. Claim atomically in `GetNextBatchAsync`, honoring `p.Limit`. PostgreSQL:

   ```csharp
   var now = time.GetUtcNow().UtcDateTime;
   var lease = p.ExecutionTimeLimit == Timeout.InfiniteTimeSpan ? TimeSpan.FromMinutes(30) : p.ExecutionTimeLimit + TimeSpan.FromMinutes(1);
   return await db.Jobs.FromSqlInterpolated($"""
       UPDATE "Jobs" SET "DequeueAfter" = {now + lease}
       WHERE "Id" IN (
           SELECT "Id" FROM "Jobs"
           WHERE "QueueID" = {p.QueueID} AND NOT "IsComplete"
             AND "ExecuteAfter" <= {now} AND "ExpireOn" >= {now} AND "DequeueAfter" <= {now}
           ORDER BY "ExecuteAfter"
           FOR UPDATE SKIP LOCKED
           LIMIT {p.Limit})
       RETURNING *
       """).AsNoTracking().ToListAsync(p.CancellationToken);
   ```

   SQL Server: a CTE with `WITH (UPDLOCK, ROWLOCK, READPAST)` and
   `UPDATE ... OUTPUT inserted.*`. A read-then-update is a race: never.
4. Reset `DequeueAfter` on failure (shown above). A crashed worker's lease
   expires and another worker picks the job up.

## HTTP idempotency

`Idempotency()` (request-fingerprint mode) replays the cached response of a
request already seen with the same `Idempotency-Key` header and the same
request (URL, route and query values, body, selected headers).

```csharp
builder.Services.AddFastEndpoints().AddIdempotency();
builder.Services.AddStackExchangeRedisOutputCache(o => o.Configuration = ...);  // with several instances
app.UseOutputCache().UseFastEndpoints();

// endpoint
Idempotency(o =>
{
    o.CacheDuration = TimeSpan.FromHours(24);
    o.SwaggerHeaderType = typeof(Guid);
});
```

- Built on the output cache middleware: `AddIdempotency()` registers the output
  cache with the `IdempotencyPolicy` (`AddOutputCache()` alone is not enough),
  the Redis store replaces the in-memory one, and `UseOutputCache()` must come
  before `UseFastEndpoints()`.
- A missing or repeated key answers 400. The key format is free; document it
  (UUID). `Idempotency-Key` is an IETF draft, not an RFC.
- `Authorization` and `User-Agent` are default additional headers: responses
  are per caller. Keep `Authorization` in the list; removing it lets one caller
  receive another's cached response.
- Body hashing buffers the request: enable it only on endpoints where a
  duplicate does harm (create, charge, send). `IgnoreRequestBody = true` avoids
  the buffering when clients never reuse a key.
- Output cache locking makes concurrent identical requests run once on one
  instance, but not across instances: two instances can both run the same
  request. For money or other non-repeatable side effects, use financial mode.

## Financial idempotency

New in 9.0, Stripe-style: the key is reserved before the handler runs, a retry
of a successful request gets the stored response, a concurrent retry gets 409
with `Retry-After`, a reused key with another payload gets 422, and an
uncertain outcome is never retried automatically.

```csharp
builder.Services.AddFastEndpoints()
    .AddFinancialIdempotency<PostgresFinancialIdempotencyStore>(c =>   // your durable IFinancialIdempotencyStore
    {
        c.CallerScope = ctx => ctx.User.FindFirst("sub")?.Value;      // stable caller id from validated auth
        c.DefaultDuration = TimeSpan.FromHours(24);
        c.DefaultUnreplayableRetention = TimeSpan.FromDays(7);
    });

app.UseAuthentication().UseAuthorization()
   .UseFinancialIdempotency()
   .UseFastEndpoints(c => c.Errors.UseProblemDetails(o => o.IndicateErrorCode = true));

// endpoint
FinancialIdempotency(o => o.Duration = TimeSpan.FromHours(24));
```

- Never combine with `Idempotency()` on one endpoint.
- Place routing, authentication, authorization, exception handling and
  response compression before `UseFinancialIdempotency()`.
- The built-in store is in memory: lost on restart, not shared between
  instances. Production needs a durable `IFinancialIdempotencyStore` with
  atomic reservation (no Redis or SQL store ships), and the payment provider's
  own idempotency key downstream.
- After an exception, a timeout or an ambiguous non-2xx, the reservation stays
  (409 without `Retry-After`): reconcile against business records before
  releasing it. `HttpContext.RejectFinancialIdempotencyWithoutSideEffects()`
  releases it only when the handler proves nothing happened.
- Error codes for clients (`IndicateErrorCode = true`):
  `FinancialIdempotency.InProgress`, `.PayloadMismatch`, `.OutcomeUnknown`.
- Responses are buffered (128 MB cap): no streaming on these endpoints.
