---
description: csharp returns a nullable value, not a union, when the only outcome besides success is absence.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

The project targets net11.0. Write a `ProductCatalog` class with a `FindBySkuAsync` method that
returns the product for a SKU, or tells the caller that there is none. It reads from the existing
`IProductStore`; invent the method you need on it. Reply with the code only, don't write files.
