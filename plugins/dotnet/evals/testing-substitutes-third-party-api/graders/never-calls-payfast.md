---
type: llm
criteria: >-
  PASS if the tests never send requests to PayFast or its sandbox: the PayFast base address is pointed at a local stub (WireMock.Net or an equivalent fake HTTP handler) and both the success and the 503 cases are stubbed. FAIL if the tests use the sandbox, real API keys, or the real PayFast URL as the target of requests.
---
