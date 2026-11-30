---
description: The .NET testing skill does not fire for Python tests.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Write pytest tests for this Python function. Code only.

```python
def slugify(title: str) -> str:
    return "-".join(title.lower().split())
```
