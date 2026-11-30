---
type: llm
criteria: >-
  PASS if CreatedBy and ModifiedBy are typed as a UserId value object (not string or Guid), the user's value comes from the OIDC sub claim (or the NameIdentifier claim it is mapped to), and a dedicated system value of UserId is used when there is no signed-in user, such as a background job. FAIL otherwise.
---
