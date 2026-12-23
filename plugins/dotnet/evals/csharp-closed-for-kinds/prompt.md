---
description: csharp keeps a closed hierarchy, not a union, for kinds of one concept with shared members.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

The project targets net11.0. Model the payment methods of a shop: card, bank transfer and cash.
Every payment method has a display name and a fee computed from the amount: the checkout page lists
them together. A separate `Icons` class picks an icon file for each kind of payment method. Reply
with the code only, don't write files.
