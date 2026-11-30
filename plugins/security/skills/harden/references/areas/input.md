# Input validation and output encoding

Requirements: ASVS 5.0 V1 (Encoding and Sanitization), V2 (Validation and
Business Logic), V4 (API and Web Service); Top 10:2025 A05 Injection;
API3:2023.

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| Every query to a database uses parameters (ORM queries, parameterized raw SQL); no string concatenation or interpolation into SQL, NoSQL filters, LDAP, XPath or shell commands | L1 | Detection rule `raw-sql-interpolated`; `exec`, `Process.Start`, `child_process`, `subprocess` with user input |
| Input is validated server-side against an allow list: type, length, range, format, enumeration, at the boundary (request models) | L1 | Validation attributes, schema validation, validators |
| JSON is parsed strictly: unknown properties and duplicate properties rejected, case-sensitive binding, size limits | L2 | Serializer options; detection signal `json-strict` |
| No polymorphic deserialization of untrusted data with type names from the payload | L1 | Detection rule `insecure-deserialization` |
| XML parsers have DTD processing and external entities disabled | L1 | Parser settings |
| Output is encoded for its context (HTML, attribute, JavaScript, URL, CSS) by the template engine; raw HTML output only after sanitization with an allow-list sanitizer | L1 | Raw output helpers (`Html.Raw`, `dangerouslySetInnerHTML`, the `safe` filter of Jinja and Django) |
| Redirects go only to local URLs or an allow list (no open redirect) | L1 | Redirects built from query parameters |
| Business rules are validated server-side (quantities, prices, state transitions), in order, and cannot be skipped by calling a later step directly | L2 | Handlers of multi-step flows |
| Regular expressions on untrusted input have a timeout or a non-backtracking engine (ReDoS) | L2 | Regex construction |
| Problem details for validation errors do not echo unescaped input | L1 | Error responses |

## Fixes

- Replace interpolated raw SQL with the parameterized form of the same API
  (in .NET, `FromSql($"... {id}")` parameterizes; `FromSqlRaw($"...")` does
  not).
- Turn on the serializer's strict mode for the API's input, after checking
  that clients do not send extra properties (log first, then reject).
- Introduce request models with validation where handlers take raw
  dictionaries or entities.

## Verify

- A test per injection-prone endpoint with a payload that would break the
  query if concatenated (`' OR 1=1 --`) returns a validation error or no data.
- A payload with an unknown property and one with a duplicate property both
  return 400 when strict parsing is on.

## Sources

[OWASP Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html),
[OWASP Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html),
[OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html),
[OWASP Deserialization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html).
