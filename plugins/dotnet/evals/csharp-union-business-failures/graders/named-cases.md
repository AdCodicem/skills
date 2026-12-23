---
type: llm
criteria: >-
  PASS if the answer declares a C# `union` whose cases are the created order (or a success type)
  plus one separate type for the out-of-stock failure and one for the expired-coupon failure, and
  PlaceOrderAsync returns that union. FAIL if these two failures are thrown as exceptions, or if
  they share one generic error type, an enum or a string.
---
