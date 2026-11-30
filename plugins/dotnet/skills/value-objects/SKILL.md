---
name: value-objects
description: 'Write, wire and fix single-value domain types with AdCodicem.ValueObjects on .NET 10 and later: readonly partial structs marked [ValueObject] over a primitive, [EntityId] public identifiers, the normalize, validate and format hooks, the EF Core, System.Text.Json, ASP.NET Core and OpenAPI integrations, contract-kit tests and Bogus test data, and the VO0001-VO0047 diagnostics. Use when a C# project references AdCodicem.ValueObjects; when a primitive (email, IBAN, amount, country code, identifier, OIDC user id) should become a domain type to fix primitive obsession; when designing strongly typed ids or the CreatedBy and ModifiedBy audit fields; or when a VO00xx diagnostic needs fixing. Example requests: "wrap this email string in a domain type", "add a strongly typed OrderId", "fix VO0010", "évite la primitive obsession", "crée un objet valeur pour l''IBAN".'
metadata:
  surfaces: claude-code
---

# Value objects with AdCodicem.ValueObjects

A `readonly partial struct` marked `[ValueObject<T>]` gets its entire implementation from a Roslyn incremental
generator and crosses every boundary as its underlying type: an IBAN is a JSON string, a `VARCHAR`, and a
query-string parameter, never an object wrapper.

**You declare the type and its rules. You never write the plumbing.** Everything in
[the generated surface](#what-is-generated-never-write-it-yourself) already exists; writing it by hand is a
compile error or dead code.

This skill covers AdCodicem.ValueObjects 0.3.0 (MIT, `net10.0`). Documentation:
<https://adcodicem.github.io/AdCodicem.ValueObjects/>. The `references/` files come from the library's own skill at
tag `v0.3.0`: when a new release ships, update them and this file against its CHANGELOG.

## Before writing code

1. **Detect the target.** Run the detection script of the `csharp` skill (use `python` if `python3` is missing):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/csharp/scripts/detect_target.py" <path>
   ```

   The packages target `net10.0` only, so they work on .NET 10 and 11. On an older target, do not add them: say
   so and offer the upgrade (the `migrate` skill of this plugin), or keep the primitives until then.
2. **Look at what the solution already uses.** If it already wraps primitives another way (Vogen,
   StronglyTypedId, hand-written `record struct` types), follow that and do not mix two approaches in one solution;
   propose a migration only when asked. Otherwise AdCodicem.ValueObjects is the default answer to primitive
   obsession. Its MIT license suits any project license.
3. **Install only what the boundaries need**: `dotnet add package AdCodicem.ValueObjects`, then one integration
   package per boundary the application has (EF Core, ASP.NET Core, OpenAPI...). The table at the top of
   [references/integrations.md](references/integrations.md) lists all 32 packages.
4. **Load the reference you need**, not all of them: see [Reference files](#reference-files).

When a whole solution is being created or updated, `solution` (`/dotnet:solution`) decides which primitives
become value objects for the project's tier and calls this skill to write them.

## When to introduce a value object, and when not

Introduce one when a primitive:

- **carries a rule**: a format (email, IBAN, SKU), a range (percentage, quantity), a normalization (trimmed,
  upper case), or a closed list (currency, country code);
- **can be confused with another of the same type**: `Guid customerId, Guid orderId` in one signature, an amount in
  cents next to one in euros. Identifiers are the first candidates: `OrderId`, `CustomerId`, `UserId`;
- **crosses a boundary** (request, column, message) where the rule must hold on both sides, or appears in many
  signatures, so that the rule would otherwise be checked in several places or nowhere.

Keep the primitive when:

- the value has no rule and no meaning beyond its type: a free-text note, a display label, a loop counter, a
  computed total that never leaves a method;
- the project is small or short-lived (a script, a prototype, a single-file app, a tool of a few hundred lines):
  one or two types for the values that really carry rules (identifiers, email) are enough, and a type per field is
  ceremony. Say so rather than wrapping everything;
- it lives inside the infrastructure only (a connection string, a cache key, a header name) or in a contract that
  another team or a generated client owns, where it must stay a primitive.

When migrating an existing codebase, start where a bug already happened or where values get swapped, one type at
a time: the wire and column formats do not change, so each type is a local change.

## The shape

```csharp
using System.Text.RegularExpressions;

[ValueObject<string>(MaxLength = 254, SchemaFormat = "email")]
public readonly partial struct EmailAddress : IValueObjectNormalizer<string>, IValueObjectPatternValidator
{
    [GeneratedRegex(@"^[^@\s]+@[^@\s]+\.[^@\s]+$", RegexOptions.CultureInvariant, matchTimeoutMilliseconds: 1000)]
    public static partial Regex Pattern { get; }

    public static string NormalizeValue(string value) => value.Trim().ToLowerInvariant();
}
```

Non-negotiable, each one a diagnostic if you get it wrong:

- `readonly partial struct`: never a `class`, never a `record struct`, never a `ref struct`, never a non-`readonly` struct (`VO0002`).
- `partial` on the type *and* on every containing type (`VO0001`, `VO0009`).
- Never `file`-local, nor in a `file` type; a name that is not a generated member's, such as `Value` or `Create`;
  never a generic `[EntityId]`, nor one in a generic type; never `private` or `protected` inside a generic type
  (`VO0019`). Generic value objects, interfaces around one, and `private` or `protected` ones are fine:
  [references/authoring.md](references/authoring.md) says what changes.
- The underlying type is one of 22: `string`, `Guid`, `bool`, `char`, every built-in integer (`Int128` and
  `UInt128` included), `decimal`, `double`, `float`, `DateOnly`, `TimeOnly`, `DateTime`, `DateTimeOffset`,
  `TimeSpan` (`VO0003`). Prefer `DateTimeOffset` to `DateTime` for an instant.
- The attribute lives in `AdCodicem.ValueObjects.Annotations`, the hook interfaces in `AdCodicem.ValueObjects`.
  `[GeneratedRegex]` and `Regex` need `using System.Text.RegularExpressions;`, which no implicit using brings in.

## Declare rules on the attribute first

A rule stated on `[ValueObject<T>]` validates the value, sizes the EF Core column and becomes the OpenAPI schema
keyword; opted in with `AddValueObjectCheckConstraints()`, `MinLength` becomes a CHECK constraint there, `MaxLength`
staying the column size. A rule buried in code does only the first. Never restate a declared rule in a hook.

A pattern, bounds, known values and the example are the exceptions: each is a value the compiler checks, so it is
declared in code rather than as text on the attribute. A pattern is declared through the
`IValueObjectPatternValidator` hook, and the text of its `[GeneratedRegex]` still becomes the OpenAPI `pattern`.
Bounds are declared through `IValueObjectMinimum<T>` and `IValueObjectMaximum<T>`, as values of the underlying type,
and still become the OpenAPI bounds. Known values are members marked `[KnownValue]`, and the example is
`IValueObjectExample<TSelf>`. Each is a declared rule all the same: written once, never restated in `ValidateValue`.
The `Pattern`, `Minimum`, `Maximum` and `Example` options, written as text, no longer compile (`VO0021`, `VO0028`,
`VO0035`).

| Option | Effect |
| --- | --- |
| `MinLength`, `MaxLength` | Validation, EF column size, OpenAPI `minLength`/`maxLength`. |
| `Unicode = false` | Non-Unicode text, `varchar` on SQL Server (EF Core, Dapper). ASCII text only: hold the pattern to ASCII (`VO0047`). |
| `Comparison` | Equality, ordering and hashing for `string` value objects. `Ordinal` by default. |
| `ValueSet = ValueSetKind.Closed` + `[KnownValue]` members | Reference-data codes: frozen membership lookup, schema `enum` whose values generated clients name after the known values. |
| `Arithmetic = true` | Operators and generic math on a numeric type. Every result is re-validated. |
| `ImplicitConversionToValue`, `ExplicitConversionFromValue` | Conversions, opt-in per type. |
| `AllowEmpty`, `AllowDefault` | Loosen the two defaults that exist to catch mistakes. |
| `SchemaFormat`, `Description` | OpenAPI documentation. |

Full table with defaults and worked examples: [references/authoring.md](references/authoring.md).

## Rules the attribute cannot express are hook interfaces

Declare the interface. A correctly written rule whose interface is missing **never runs**: the generator
does not look at member names, and `VO0011` is only a warning.

| Interface | Member to implement |
| --- | --- |
| `IValueObjectNormalizer<TValue>` | `public static TValue NormalizeValue(TValue value)` |
| `IValueObjectSpanNormalizer` | `public static string NormalizeValue(ReadOnlySpan<char> value)`, `string` only, alongside the above |
| `IValueObjectPatternValidator` | `[GeneratedRegex("…", RegexOptions.CultureInvariant, matchTimeoutMilliseconds: 1000)] public static partial Regex Pattern { get; }`, `string` only; runs after `MinLength`/`MaxLength`, rejects as `value_object.invalid_format`, and its text is the OpenAPI `pattern` |
| `IValueObjectMinimum<TValue>`, `IValueObjectMaximum<TValue>` | `public static TValue Minimum => …;`, `public static TValue Maximum => …;` for numbers, `char`, dates, times and durations; inclusive, checked before `ValidateValue`, rejected as `value_object.out_of_range`, and published as the OpenAPI bounds |
| `IValueObjectValidator<TValue>` | `public static ValidationResult ValidateValue(in TValue value)` |
| `IValueObjectFormatter<TValue>` | `public static bool TryFormatValue(in TValue value, Span<char> destination, out int charsWritten, ReadOnlySpan<char> format, IFormatProvider? provider)` |
| `IValueObjectStringFormatter<TValue>` | `public static string FormatValue(in TValue value, ReadOnlySpan<char> format, IFormatProvider? provider)` |
| `IValueObjectExample<TSelf>` | `public static TSelf Example => Create(…);`, the OpenAPI example, an instance of the type itself (`VO0038` otherwise) |

Hook members are `public static`: a static abstract interface member cannot be anything else. `Pattern` is
also `partial`: the regex source generator writes its body.

```csharp
using System.Text.RegularExpressions;

[ValueObject<string>(MinLength = 15, MaxLength = 34)]
public readonly partial struct Iban
    : IValueObjectNormalizer<string>, IValueObjectPatternValidator, IValueObjectValidator<string>
{
    [GeneratedRegex("^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$", RegexOptions.CultureInvariant, matchTimeoutMilliseconds: 1000)]
    public static partial Regex Pattern { get; }

    public static string NormalizeValue(string value)
        => value.Replace(" ", string.Empty, StringComparison.Ordinal).ToUpperInvariant();

    public static ValidationResult ValidateValue(in string value)
        => Mod97(value) == 1
            ? ValidationResult.Success
            : ValidationResult.InvalidFormat("The IBAN check digits are incorrect.");

    private static int Mod97(ReadOnlySpan<char> value)
    {
        var remainder = 0;
        for (var i = 0; i < value.Length; i++)
        {
            var character = value[(i + 4) % value.Length];
            remainder = char.IsAsciiDigit(character)
                ? ((remainder * 10) + (character - '0')) % 97
                : ((remainder * 100) + (character - 'A' + 10)) % 97;
        }

        return remainder;
    }
}
```

Contract of the hooks:

- **Normalization is idempotent and never rejects.** `NormalizeValue(NormalizeValue(x))` equals
  `NormalizeValue(x)`. A value that cannot be normalized is rejected by the validator instead.
- **It never sees `null`.** The generated `Normalize` guards first.
- **Validation returns, it does not throw.** `ValidationResult.Success`, or `Failure(code, message)` /
  `Required` / `InvalidFormat` / `OutOfRange` / `TooLong` / `TooShort`. Validation is fail-fast: the first
  violated rule wins, declared rules run before the hook.
- **The pattern runs in the declared rules' place.** After `MinLength`/`MaxLength`, before the known values and
  `ValidateValue`. Its text is the OpenAPI `pattern`, which carries no `RegexOptions`: write case insensitivity into
  the pattern itself, `[A-Za-z]` (`VO0025`). Always set `matchTimeoutMilliseconds` (`VO0026`).
- **A bound is a constant**, an expression-bodied property (`=> …`, never `{ get; } = …`). A bound relative to the
  clock ("not in the future") is a rule, written in `ValidateValue` against a `TimeProvider` a test can fix. Over a
  type that takes no bound (`string`, `Guid`, `bool`, an `[EntityId]`) or over another type than the underlying
  one, the hook is `VO0030`.
- **Formatting takes over entirely** when declared, default format included: `ToString()` goes through the hook.
  With both formatter hooks, `FormatValue` answers everywhere.

## What is generated: never write it yourself

Constructor, `Create`, `TryCreate(value, out result)` and `TryCreate(value, out result, out validation)`,
`CreateUnchecked`, `Normalize`, `Validate`, `Parse` and `TryParse` (`string` and `ReadOnlySpan<char>`, with and
without an `IFormatProvider`; a `null` one is the invariant culture, where a `decimal`, `double` or `float` refuses
a group separator, `12,5` or `1,234.5`), the 4-argument `TryParse` reporting *why* text was rejected, `Value`,
`IsDefault` (explicit: read it through `IValueObject<TSelf, TValue>`), `ToString()` /
`ToString(format, provider)` / `TryFormat`, `Equals` / `==` / `!=` / `GetHashCode`, `CompareTo` / `<` / `>` /
`<=` / `>=`, `Schema` (the static member of `IValueObject<TSelf, TValue>`), the `System.Text.Json` converter, the
`TypeConverter` (checked: never truncated), and a `[ModuleInitializer]` registration into `ValueObjectRegistry`. A
type with known values also gets `KnownValues`, and the private `Known` factory their members are initialized
through; `Arithmetic = true` adds the operators plus `Zero`, `One`, `IsZero`, `Min`, `Max`. In an assembly marked
`[assembly: ValueObjectXmlSerialization]`, every value object and identifier also gets an explicit `IXmlSerializable`.

So: **do not** hand-write a constructor, a factory, `Equals`/`GetHashCode`, a `JsonConverter`, a
`TypeConverter`, or an EF `HasConversion` per property. Add only domain members the generator knows nothing
about (`CountryCode => Value[..2]`, a `New()` factory, named format constants).

## Never do these

- `default(Iban)` or `new Iban()`, and the same on an `[EntityId]` or as a parameter's default value
  (`Iban iban = default`, a minimal API handler's included): build error `VO0010`, because those bypass
  validation. Construct through `Create`/`TryCreate`; express absence as `Iban?`, never as an empty or default
  instance. A test that needs one disables `VO0010` on that line with a comment saying why. One that slips past the
  analyzer (an entity property never set) is refused by every writer when its type rejects the default (JSON,
  Dapper, MongoDB, EF Core `SaveChanges`...); an EF Core `Iban?` column stores `NULL` instead.
- `NormalizeCore` / `ValidateCore` / `TryFormatCore`: the pre-interface names. They compile, they never run.
- `Pattern = "..."` on `[ValueObject<T>]`: a compile error (`VO0021`). Move the text to the hook, with
  `RegexOptions.CultureInvariant` and `matchTimeoutMilliseconds: 1000`; behavior is unchanged.
- A `static Regex Pattern` without `IValueObjectPatternValidator`: `VO0011`. It never runs and never reaches the
  schema.
- `Minimum = "..."` or `Maximum = "..."` on `[ValueObject<T>]`: a compile error (`VO0028`). Declare
  `public static T Minimum => …;` through `IValueObjectMinimum<T>` (and `Maximum` through `IValueObjectMaximum<T>`).
- `[KnownValue("France", "FR")]` on the type: a compile error (`VO0034`), which its code fix rewrites. Declare
  `[KnownValue] public static readonly CountryCode France = Known("FR");`, and call `Known` nowhere else (`VO0037`).
- `Example = "..."` on `[ValueObject<T>]` or `[EntityId]`: a compile error (`VO0035`). Implement
  `IValueObjectExample<TSelf>`.
- `CreateUnchecked` on input from outside the application. It validates nothing; it is for the EF read path.
- A Riok.Mapperly mapper, or an options class bound by the configuration binding generator, that holds a value
  object it has no method for: build error `VO0032`. Give Mapperly `public static Iban ToIban(string value) =>
  Iban.Create(value);` and its reverse through `[UseStaticMapper]`; keep the underlying type in an options class.
- A serializer's contract attribute on a value object (`[ProtoContract]` naming no serializer, `[DataContract]`,
  `[XmlType]`, `[MessagePackObject]`, Orleans' `[GenerateSerializer]`, `[JsonObject]`): build error `VO0043`
  (`VO0044` for `[MemoryPackable]`, and `[Serializable]` outside the XML opt-in). See
  [references/diagnostics.md](references/diagnostics.md) for the protobuf-net and Orleans fixes.
- A value object classified as personal data on its type, logged by a `[LoggerMessage]` method under
  Microsoft.Extensions.Telemetry with no classification on the parameter: warning `VO0045`. Copy the type's
  attribute there, as the code fix does, or write `[NoDataClassification]` to log it in clear on purpose.
- An AutoMapper conversion to a value object with no map: it throws `AutoMapperMappingException`. Map through the
  factory: `CreateMap<string, Iban>().ConvertUsing(s => Iban.Create(s))`.
- A separate FluentValidation rule or `[StringLength]` / `[RegularExpression]` restating length or pattern: defer
  to the value object (`MustParseAs`, `MustSatisfy`, `[ParsesAs(typeof(Iban))]`).
- `[Required]` alone on a value-object member: a struct is never `null`, so a default instance passes. Add
  `[NotDefault]`.
- A nullable underlying value (`[ValueObject<string?>]`). `null` is always rejected.

## Audit actor: `UserId`

`CreatedBy` and `ModifiedBy` are a `UserId` value object, never a bare `string` or `Guid`: the OIDC `sub` claim of
the signed-in user, plus one known value for the application itself (background jobs, seeding, migrations).
Timestamps are `DateTimeOffset`, read from an injected `TimeProvider` so that tests can fix the clock.

```csharp
using System.Text.RegularExpressions;

/// <summary>The actor behind a change: the OIDC subject of a user, or the system.</summary>
[ValueObject<string>(MaxLength = 255, Unicode = false)]
public readonly partial struct UserId : IValueObjectPatternValidator
{
    [GeneratedRegex("^[!-~]+$", RegexOptions.CultureInvariant, matchTimeoutMilliseconds: 1000)]
    public static partial Regex Pattern { get; }   // printable ASCII, no space: holds Unicode = false (VO0047)

    [KnownValue(Description = "Changes made by the application itself.")]
    public static readonly UserId System = Known("system");
}

public interface IAuditable
{
    UserId CreatedBy { get; }
    DateTimeOffset CreatedAt { get; }
    UserId ModifiedBy { get; }
    DateTimeOffset ModifiedAt { get; }
}

public interface ICurrentActor
{
    UserId Id { get; }
}

// Reads "sub" as the token carries it: register the handler with
// builder.Services.AddAuthentication().AddJwtBearer(o => o.MapInboundClaims = false);
public sealed class HttpCurrentActor(IHttpContextAccessor accessor) : ICurrentActor
{
    public UserId Id => accessor.HttpContext switch
    {
        null => UserId.System,
        { User: var user } => user.FindFirst("sub")?.Value is { } sub
            ? UserId.Create(sub)
            : throw new InvalidOperationException("An anonymous request cannot change audited data."),
    };
}
```

- `sub` is opaque, case-sensitive and at most 255 ASCII characters (OpenID Connect Core): keep the default
  `Ordinal` comparison, store it non-Unicode, and never parse it as a `Guid`, even when the provider issues GUIDs.
  It is unique per issuer only: with several issuers, store the issuer too.
- The JWT bearer and OpenID Connect handlers rename `sub` to `ClaimTypes.NameIdentifier` by default, so the sample
  above would throw on every authenticated request: set `MapInboundClaims = false` on the handler (as in the
  comment), or read `ClaimTypes.NameIdentifier` where the host keeps the mapping on.
- Pick a system value the issuer cannot issue (`system` is not a GUID, nor a 43-character pairwise subject); a job
  that acts for a user carries that user's `UserId` instead.
- Stamp the fields in one place, a `SaveChangesInterceptor` that takes `ICurrentActor` and `TimeProvider`: for each
  `ChangeTracker.Entries<IAuditable>()` entry, set `CreatedBy`/`CreatedAt` when `Added` and
  `ModifiedBy`/`ModifiedAt` when `Added` or `Modified`, through `entry.Property(nameof(IAuditable.CreatedBy))
  .CurrentValue`, so the entity keeps private setters. Register it scoped, with `TimeProvider.System` as a
  singleton, and add it in `AddDbContext((sp, options) => options.AddInterceptors(...))`.
- `ConfigureValueObjects` maps `UserId` to a `varchar(255)` / `character varying(255)` column; queries compare it
  directly: `db.Orders.Where(o => o.CreatedBy == UserId.System)`.

## EF Core conventions

```csharp
protected override void ConfigureConventions(ModelConfigurationBuilder builder)
    => builder.ConfigureValueObjects(typeof(Iban).Assembly);       // AdCodicem.ValueObjects.EntityFrameworkCore
// builder.ConfigureEntityIds(typeof(AccountId).Assembly);         // as well, for [EntityId] columns
```

- **One convention call per assembly**, in `ConfigureConventions`: it maps every value object, its column size
  from `MaxLength`, its comparer, and collections of value objects as primitive collections. Never a
  `HasConversion` per property; `HasValueObjectConversion<TSelf, TValue>()` only to depart from the convention.
- **Reads skip validation** (`CreateUnchecked`) because the application wrote the rows. When another system writes
  the table too, use `ConfigureValueObjects(strict: true, ...)` in a context type of its own.
- **Queries on `.Value`** (`o.Email.Value.EndsWith(...)`) need `UseValueObjectQueries()` after the provider in the
  context options. Hoist a value object built inside a predicate into a variable, so it goes as a parameter.
- **Keys**: a `Guid` value object key nothing generates is refused at `Add`; assign it in the domain, or call
  `HasValueObjectKeyGeneration()` (sequential GUIDs on SQL Server, version 7 elsewhere; identity for integers).
  Prefer an `[EntityId]` for an identifier that leaves the system ([references/identifiers.md](references/identifiers.md)).
- **CHECK constraints** from the declared rules are opt-in: `.AddValueObjectCheckConstraints()` after
  `ConfigureValueObjects`, and `UseValueObjectCheckErrors()` in the options to read the rule code off the error.
- Set the collation of a string key column to match the declared `Comparison`. Regenerate a compiled model after
  changing a rule that shapes a column. Details: [references/integrations.md](references/integrations.md#entity-framework-core).

## Wiring, once, at the composition root

```csharp
builder.Services.AddControllers().AddValueObjects();                                  // AspNetCore (MVC)
builder.Services.Configure<ApiBehaviorOptions>(o => o.AddValueObjectProblemDetails()); // AspNetCore, MVC only
builder.Services.AddProblemDetails();
builder.Services.AddValueObjectHttpProblemDetails();                                   // AspNetCore.Http, minimal APIs
app.UseExceptionHandler();                                                             // where ThrowOnBadRequest is on
app.MapGroup("/api").WithValueObjectProblemDetails();                                  // AspNetCore.Http, minimal APIs
builder.Services.AddOpenApi(o => o.AddValueObjects());                                 // OpenApi
builder.Services.AddSwaggerGen(o => o.AddValueObjects());                              // Swashbuckle
builder.Services.AddOpenApiDocument(s => s.SchemaSettings.AddValueObjects());          // NJsonSchema: NSwag
ValueObjectDapper.AddValueObjectHandlers(typeof(Iban).Assembly);                       // Dapper
ValueObjectBson.Register(typeof(Iban).Assembly);                                       // MongoDB
builder.Services.AddGraphQLServer().AddQueryType<Query>().AddValueObjects();           // HotChocolate
new LoggerConfiguration().Enrich.FromLogContext()                                      // Serilog
    .Destructure.ValueObjects(o => { o.CaptureAsUnderlyingValue = true; o.Assemblies.Add(typeof(Iban).Assembly); });
```

Minimal APIs need no package to bind: a generated value object implements `IParsable<T>`. They answer a rejected
value with a bare 400 unless `WithValueObjectProblemDetails()` covers the endpoints
(`AdCodicem.ValueObjects.AspNetCore.Http`, AOT-compatible): the answer is then RFC 9457 problem details carrying
the rule's code. Where the Request Delegate Generator runs (`PublishAot`, `PublishTrimmed`), a value object declared
in the project that maps the endpoints lists its contract on its declaration, `: IValueObject<Sku, string>`
(`VO0033`). Reflection-based `System.Text.Json` needs nothing; a source-generated `JsonSerializerContext` needs
`AdCodicem.ValueObjects.Json`. Every exception an integration throws for a refused value carries the rule's code:
read it with `ValueObjectErrors.TryGetCode(exception, out var code)`. MessagePack, SignalR, protobuf-net, gRPC,
Kafka, Microsoft.Extensions.AI, MCP servers, Azure Functions, Blazor and XML:
[references/integrations.md](references/integrations.md).

## Test with the contract kit

```csharp
public sealed class IbanContract : ValueObjectContract<Iban, string>   // AdCodicem.ValueObjects.Testing
{
    protected override IEnumerable<string> AcceptedValues => ["FR7630006000011234567890189"];
    protected override IEnumerable<string> RejectedValues => ["", "not-an-iban"];
}
```

That derives over a dozen checks: normalization settles after one pass, equality agrees with the hash code, ordering
agrees with equality, text and JSON round-trip, every entry point rejects a bad value the same way, the type
accepts its declared example and every known value. Add `protected override bool DerivesRejectedValues => true;`
and the kit also checks that the type refuses every value its schema rules out. Write it for every value object,
then test only the domain behavior that is actually yours. The kit is xUnit-based; with another framework, use
the sampler below.

### Test data with Bogus

Never write a Bogus rule, an AutoFixture registration or a generator that restates a value object's rules.
`AdCodicem.ValueObjects.Bogus` fills every value-object member from the type's schema, so values are always valid:

```csharp
using AdCodicem.ValueObjects.Bogus;
using Bogus;

var customers = new Faker<Customer>()
    .UseSeed(1234)                                       // deterministic, as for any Faker
    .RuleForValueObjects()                               // first: a rule written before it is replaced
    .RuleFor(c => c.Email, f => f.ValueObject<EmailAddress, string>(x => x.Internet.Email())) // readable values
    .RuleFor(c => c.Name, f => f.Name.FullName())
    .Generate(10);
```

- Call `RuleForValueObjects()` before the other rules; override only the members that need realistic values,
  through `f.ValueObject<TSelf, TValue>(...)`, which keeps a generated value only once the type's rules accept it.
- A checksum or another validator no schema carries (an IBAN's check digits) needs a generator:
  `new ValueObjectSamplerOptions().Use<Iban, string>(random => ...)`, passed to `RuleForValueObjects(options)`.
  Without one, a `ValueObjectSamplingException` names the registration to add.
- `new Faker<Iban>()` does not compile (CS0452): a value object is a struct built through its factory.
- Without Bogus, `AdCodicem.ValueObjects.Testing.Data` gives the same values (`ValueObjectSampler.Next`,
  `Boundaries`, `RejectedValues`) to any framework; AutoFixture and FsCheck have their own packages
  ([references/integrations.md](references/integrations.md#test-data)).

## Verify

1. Build with warnings visible: `VO0011`, `VO0025`, `VO0026`, `VO0033` and `VO0045` are warnings that mean a rule
   never runs or leaks; fix them rather than suppress them. `VO00xx` fixes:
   [references/diagnostics.md](references/diagnostics.md).
2. Run the contract test of each new value object, and the tests of the code that uses it.
3. When unsure what the generator emits, set `<EmitCompilerGeneratedFiles>true</EmitCompilerGeneratedFiles>` and
   read the files under `obj/.../generated/AdCodicem.ValueObjects.Generators/` instead of guessing.
4. After an EF Core change, add a migration and read it: the column types and lengths come from the declared rules.

## Reference files

| File | Read it for |
| --- | --- |
| [references/authoring.md](references/authoring.md) | Every attribute option, known values and closed value sets, the example, arithmetic, formats, span normalization, personal data, nesting and generic value objects. |
| [references/integrations.md](references/integrations.md) | The 32 packages: ASP.NET Core, EF Core, JSON and JSON Schema, Dapper, MongoDB, MessagePack and SignalR, protobuf-net and gRPC, GraphQL (HotChocolate), FluentValidation, DataAnnotations, OpenAPI (built-in, Swashbuckle, NSwag), Kafka, Newtonsoft, Serilog, Microsoft.Extensions.AI, MCP servers, XML, test data (AutoFixture, Bogus, FsCheck), Azure Functions, Blazor forms. |
| [references/identifiers.md](references/identifiers.md) | `[EntityId]` Stripe-style public identifiers, their EF Core columns and MongoDB id generation, `AnyEntityId`, deterministic tests. |
| [references/diagnostics.md](references/diagnostics.md) | `VO0001` to `VO0047`, with the fix for each, and the errors met at run time. |
