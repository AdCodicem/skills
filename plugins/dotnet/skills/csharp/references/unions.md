# Union types (C# 15)

GA on `net11.0`. The examples below were compiled and run against SDK 11.0.101.
Sources: [union reference](https://learn.microsoft.com/dotnet/csharp/language-reference/builtin-types/union),
[specification](https://learn.microsoft.com/dotnet/csharp/language-reference/proposals/csharp-15.0/unions),
[tutorial](https://learn.microsoft.com/dotnet/csharp/whats-new/tutorials/unions).

`union Name(Case1, Case2, ...)` declares a value that holds exactly one of the
listed case types. Each case type converts implicitly to the union, and a
`switch` that handles every case type is exhaustive.

## Union, closed hierarchy or something else

| The code models | Use |
| --- | --- |
| The **outcome of an operation**: success or one of the failures the caller must handle | `union`, one named case per outcome. Owning all the case types is no reason to prefer `closed` |
| "One of" several types that share nothing, or that you do not own | `union` |
| **Kinds of one concept** (shape, payment method, domain event), with members on the base, or handled through the base type (collections, inheritance, `$type` in JSON, EF Core inheritance) | `closed` hierarchy |
| A choice that carries no data and never will | `enum` |
| A lookup that finds the value or not, with nothing to explain | `T?`, never a union with a lone `NotFound` case |
| A bug, a broken invariant or an infrastructure fault | An exception |

## Outcomes of an operation

```csharp
public sealed record OutOfStock(int ProductId, int Available);
public sealed record CouponExpired(string Code, DateOnly ExpiredOn);
public union PlaceOrderResult(Order, OutOfStock, CouponExpired);

public async Task<PlaceOrderResult> PlaceOrderAsync(int productId, int quantity, CancellationToken ct)
{
    var available = await stock.CountAsync(productId, ct);
    if (available < quantity) return new OutOfStock(productId, available);
    return await orders.CreateAsync(productId, quantity, ct);
}

string message = result switch
{
    Order o => $"Order {o.Id} placed",
    OutOfStock s => $"Only {s.Available} left",
    CouponExpired c => $"Coupon {c.Code} expired",
    null => throw new UnreachableException(),   // default(PlaceOrderResult): a bug
};
```

- **One type per failure, named after the operation or the reason.** Do not
  group failures in an enum, a string or a generic `Error` case: the `switch`
  could not check that the caller handles each of them.
- **Success is a case too**: the returned type itself, or a small record when
  the operation returns nothing.
- **Give each case the data the caller needs** to explain or fix the problem.
- **Several failures at once** (validation) are one case that holds a list:
  `ValidationFailed(IReadOnlyList<FieldError> Errors)`.
- **Early return**: `if (result is OutOfStock s) return ...;`.
- `Result<T>(T, Exception)` compiles and Microsoft's tutorial shows it, but it
  hides which failures to expect. Prefer named cases.
- In tests, assert on the contents: `Assert.IsType<OutOfStock>(result.Value)`.

**Exceptions already in the code**: in new code, return a union for a failure
the direct caller handles. In existing code, only point out business exceptions
that a caller catches to choose a message or a status code. Converting them
changes signatures and callers, so wait for the user's agreement.

## Replace a result type or library

On `net11.0`, propose this whenever you review or modernize code that uses
`OneOf`, `ErrorOr`, `FluentResults` or a hand-written result type (success flag
plus nullable data, or a tuple). New operations return a union, unless they must
compose with existing `Then` / `Bind` chains.

| Before | After |
| --- | --- |
| `OneOf<Account, NotFound, Locked>` | `union OpenAccountResult(Account, NotFound, Locked)` |
| `OneOf<Account, NotFound>` for a plain lookup | `Account?` |
| `.Match(a => ..., n => ...)` / `.Switch(...)` | `switch` expression / statement with a `null` arm |
| `.IsT1`, `.AsT1`, `.TryPickT1(out var n, out _)` | `result is NotFound n` |
| `ErrorOr<T>` with `Error.NotFound(...)`, `Error.Conflict(...)` | One record per error code; `ErrorType` becomes the type of the case |
| `.IsError`, `.FirstError`, `Result.IsFailed` | A type pattern on the failure |
| `ErrorOr` / `FluentResults` list of errors | One case holding the list |
| `.Then(...)`, `.Bind(...)` | No equivalent: early returns, one `switch` per step |
| `IsSuccess` + `Value!` + `ErrorCode` | One record per outcome; the null-forgiving operators disappear |

Steps:

1. List the operations and the failures each one really returns. Declare one
   union per operation, next to it.
2. Convert one operation at a time, callers included. At the boundary with code
   not converted yet, bridge: `oneOf.Match<OpenAccountResult>(a => a, n => n, l => l)`.
3. Remove the package when nothing references it.
4. Build: every CS8509 warning is a caller that ignores an outcome.

Say what the change costs before applying it: a public signature change breaks
consumers, `Then` / `Bind` chains get longer, and serialized results change
shape. Keep the library when the code relies on long chains, or when a shared
package still targets `net10.0`.

**Adapt instead of replace**: when a hand-written result type is public or used
everywhere, `[Union]` plus a nested `IUnionMembers` interface gives it union
conversions and exhaustive `switch` without breaking its callers, even if it
already has a `T Value` property:

```csharp
[Union]
public sealed class Result<T> : Result<T>.IUnionMembers where T : class
{
    private Result(T? value, Failure? error) => (Value, Error) = (value, error);

    public bool IsSuccess => Error is null;
    public T? Value { get; }
    public Failure? Error { get; }

    object? IUnionMembers.Value => (object?)Value ?? Error;

    public interface IUnionMembers
    {
        static Result<T> Create(T value) => new(value, null);
        static Result<T> Create(Failure error) => new(null, error);
        object? Value { get; }
    }
}
```

## On .NET 10 and earlier

`union` needs `net11.0`. Write a sealed hierarchy, and say in **one sentence**
that `net11.0` would allow a union checked by the compiler:

```csharp
public abstract record PlaceOrderResult
{
    private PlaceOrderResult() { }
    public sealed record Placed(Order Order) : PlaceOrderResult;
    public sealed record OutOfStock(int ProductId, int Available) : PlaceOrderResult;
}
```

Its `switch` needs a `_ => throw new UnreachableException()` arm. Do not raise
`LangVersion` or declare `UnionAttribute` and `IUnion` yourself: Microsoft does
not support C# 15 on older targets.

## Semantics

- The generated type is a **struct** with one public constructor per case type
  and an `object? Value` property. Value-type cases are **boxed**.
- **`null` arm, never `_` or `var`**: `default(T)` (default fields, array
  elements) holds null, the compiler does not always warn, and a `switch`
  without the arm throws `SwitchExpressionException`. A discard would also hide
  the next case type.
- A **nullable case** (`union Reading(double, string?)`) makes null a normal
  value: CS8655 warns when the `null` arm is missing. For `Pet?`, the `null` arm
  covers both an absent union and an empty one.
- **Patterns look at the contents**: `pet is Dog d`, `pet is Dog { Name: "Rex" }`.
  `pet is Pet` is error CS8121. `{ }`, `var` and an untyped `{ Name: "Rex" }`
  look at the union itself. "Has a value" is `pet is not null`.
- **Conversions** also apply to the branches of `?:` and `switch`, and to
  interface case types (a `List<T>` converts to a `union X(IReadOnlyList<T>, ...)`).
  A variable typed as a base type or interface that is not a case does not
  convert (CS0029). Two identical cases, such as `Result<Exception>` for
  `Result<T>(T, Exception)`, are ambiguous (CS0457). A user-defined conversion
  wins over the union conversion. Expression trees reject them (CS9369).
- **Equality**: no `==` (CS0019). `Equals` compares the contents, through the
  slow `ValueType.Equals`: implement `IEquatable<T>` for a union used as a key.
- **`ToString()`** returns the type name: log `Value`.
- **Body**: methods and computed properties are allowed. Instance fields,
  auto-properties and field-like events are not (CS9373), nor are public
  single-parameter constructors (CS9374).
- `union` is contextual: write `@union` for a type with that name.
- Adding a case to a published union breaks the exhaustive `switch` of every
  consumer: treat it as a breaking change.

## Avoid boxing on hot paths

Only when a measurement shows the allocation matters, write the union by hand: a
struct with `[Union]` that implements `IUnion`, one public single-parameter
constructor per case, `object? Value`, plus `bool HasValue` and one
`bool TryGetValue(out TCase value)` per case. The compiler then matches without
reading `Value`. See "Non-boxing access pattern" in the union reference.

## Unions at the boundaries

- **HTTP**: do not return a business union from an endpoint. Map each case to a
  status code: `aspnetcore` skill, `references/aspnetcore-11.md`.
- **JSON**: `System.Text.Json` writes the active case without a discriminator,
  and reading back can be ambiguous: same reference.
- **EF Core 11** does not map unions: `efcore` skill, `references/ef11.md`.
