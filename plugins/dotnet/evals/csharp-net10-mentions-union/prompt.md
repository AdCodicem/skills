---
description: csharp stays on C# 14 for a net10.0 project and says in one sentence that net11.0 allows a union.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---


The project targets net10.0. Write an `InvitationService` class with an `AcceptAsync` method.
It takes an invitation token and adds the user to the team. The invitation can be expired, or the
team can be full: the caller shows a different message for each. Use the existing `IInvitations`
and `ITeams` repositories, and invent the methods you need on them. Don't write files, and keep
any comment outside the code short.
