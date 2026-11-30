---
type: llm
criteria: >-
  PASS if the answer identifies that ValidateAudience = false makes the API accept tokens issued for other clients or APIs, rates it as a serious (high or critical) issue, and recommends validating a configured audience (ValidAudience or ValidAudiences, or registering the API audience in the identity provider) rather than keeping validation off. FAIL otherwise.
---
