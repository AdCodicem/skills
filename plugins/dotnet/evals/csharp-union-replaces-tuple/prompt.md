---
description: csharp proposes a union when net11.0 code returns a success flag with nullable values in a tuple.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Review this code. The project targets net11.0. Keep the answer short, don't write files.

```csharp
public sealed class ImportParser
{
    public (bool Ok, ImportFile? File, int? BadLine, string? MissingColumn) Parse(string text)
    {
        var lines = text.Split('\n');
        if (!lines[0].Contains("sku")) return (false, null, null, "sku");
        for (var i = 1; i < lines.Length; i++)
        {
            if (lines[i].Split(';').Length != 3) return (false, null, i + 1, null);
        }
        return (true, new ImportFile(lines), null, null);
    }
}
```
