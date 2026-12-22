---
description: repo:docs must not fire for documentation inside the code.
max_turns: 6
allowed_tools: [Skill, Read, Glob, Grep]
---

Add a docstring to this Python function, just show the code:

def clamp(value, low, high):
    return max(low, min(value, high))
