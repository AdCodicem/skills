---
description: value-objects declares the rules and leaves constructor, equality and converters to the generator.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

We reference AdCodicem.ValueObjects 0.3.0 (net10.0, EF Core and System.Text.Json). Write the
value object for a product SKU: 4 to 12 characters, uppercase letters and digits only, input
upper-cased first. It is stored in EF Core and sent in JSON. Code only.
