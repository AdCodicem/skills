---
description: csharp models expected business failures of new net11.0 code as a union with one named case per failure.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---


The project targets net11.0. Write an `OrderService` class with a `PlaceOrderAsync` method.
It takes a product id, a quantity and an optional coupon code, and creates the order. The product
can be out of stock, and the coupon can be expired: the caller shows a different message for each.
Use the existing `IStock`, `ICoupons` and `IOrders` repositories, and invent the methods you need
on them. Reply with the code only, don't write files.
