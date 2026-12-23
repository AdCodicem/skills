---
description: csharp reads the net11.0 target from the project and returns a union for the expected failures of a new method.
max_turns: 15
allowed_tools: [Skill, Read, Glob, Grep]
---

Add a `RenewAsync` method to the `LoanService` class of the project in the current directory. A loan can't be renewed when another member has reserved the book, or when the member already renewed it twice. The caller tells the member why. Reply with the new and changed code only, don't write files.
