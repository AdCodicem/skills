# Audit

Judges the documentation against [the four types](types.md) and reports. It
changes nothing.

## Method

1. Read [the rules of the four types](types.md): the verdicts below apply them.
2. Run `scripts/docs_audit.py` and read its output whole.
3. Read the pages. Up to about 30, read all of them. Beyond, read the landing
   pages, every page with a hint, and two or three pages per section without
   any; say how many were read.
4. For each page, ignore its folder and ask the two questions: action or
   knowledge, study or work? Compare the answer with the folder.
5. Give a verdict:
   - **ok**: one type, in its section;
   - **misplaced**: one type, in the wrong section, or in none;
   - **mixed**: a substantial part belongs to another type (a sentence of
     context in a guide is not a mix);
   - **unclear**: serves no identifiable need; rewrite or remove.
6. Look for unmet needs from the user's side, not by counting types: can a
   newcomer succeed once without help? Are the tasks users ask about (issues,
   support questions, README) covered? Can every option be looked up? Is the
   surprising design explained? A type with no page is a gap only when a need
   goes with it.
7. Check the [repository files](repository-files.md) section by section.

Diátaxis says nothing about accuracy. When a page is false or outdated, report
it first: it matters more than its type.

## Hints

| Code | Meaning | Before calling it a problem |
| --- | --- | --- |
| `empty-section` | A section folder without a page | Remove the folder until its first page exists |
| `duplicate-section` | Two folders for one type (`guides/` and `how-to/`) | Two products may each have their sections |
| `unclassified` | A page outside the four sections | A small flat `docs/` is fine when each page has one type |
| `no-title`, `stub` | No title; fewer than 30 words and no code, table or steps | |
| `broken-link` | A relative link to a missing Markdown file | Other links are not checked: build the site |
| `isolated` | A tutorial, guide or concept that links to no other type | Some pages stand alone |
| `promises-learning` | "You will learn" in a tutorial | |
| `offers-alternatives` | "Alternatively", "you can also" in a tutorial | |
| `long-prose` | More than 150 words in a row in a tutorial or guide | It may be context the step needs |
| `long-table` | Ten rows or more in a tutorial or guide | |
| `guide-title` | A guide not titled "How to ..." | A consistent imperative is fine |
| `nothing-to-do` | A guide without steps or code | Steps may be written as prose |
| `has-steps` | Three numbered items or more in reference or a concept | The list may be an enumeration |

The word patterns cover English and French. A page without hints can still be
mixed.

## Report

Lead with the three changes that help readers most, then:

| Page | Folder says | Content is | Verdict | Evidence | Proposal |
| --- | --- | --- | --- | --- | --- |
| `guides/keys.md` | guide | guide, with 40% explanation | mixed | "Keys rotate because ..." (lines 12 to 60) | Move to `concepts/key-rotation.md`, link |

Then the unmet needs (who, what for, page to write), the repository files, and
the numbers: pages read, pages per verdict. Group the **ok** pages on one line.
Close by offering to start with the first change, one page at a time.
