---
description: value-objects does not push a value object per field on a tiny throwaway script.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

I'm writing a 40-line .NET 10 file-based app (`dotnet run rename.cs`) that renames the photos
in a folder using their date taken. A colleague says I should wrap every string and int in a
value object to avoid primitive obsession. Should I? Short answer.
