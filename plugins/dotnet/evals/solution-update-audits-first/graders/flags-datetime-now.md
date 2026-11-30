---
type: llm
criteria: >-
  PASS if the answer flags the DateTime.Now (or DateTime) CreatedAt in CreateOrderHandler and
  proposes replacing it with an injected TimeProvider (GetUtcNow) and a DateTimeOffset property.
  FAIL if it does not point out DateTime.Now, or mentions TimeProvider only in general terms
  without tying it to that code.
---
