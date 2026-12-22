# The four types

Rules for writing each type, from the [Diátaxis](https://diataxis.fr/) site.
Read the section of the type you are writing, and
[Telling neighbors apart](#telling-neighbors-apart) when you hesitate.

## Contents

- [Tutorial](#tutorial)
- [How-to guide](#how-to-guide)
- [Reference](#reference)
- [Explanation](#explanation)
- [Telling neighbors apart](#telling-neighbors-apart)

## Tutorial

A lesson: the reader does something meaningful under your guidance and gains
confidence. You are responsible for their success.

### Do

- Open with what they will build or see: "In this tutorial we will create and
  sign a token."
- Give one path, made of small concrete steps, each with a visible result.
- Say what to expect ("The output should look like this") and what to notice.
- Make it reliable: pin versions, start from nothing, test it from the first
  line. When the repository builds samples in CI, the tutorial's code is one of
  them.
- Explain in one sentence at most, then link to the concept page.

### Leave out

- "You will learn ...": you cannot promise it; say what we will do.
- Options, alternatives, edge cases, "you can also".
- Reasons and theory, tables of parameters.

**Title**: the thing achieved ("Sign your first token").

## How-to guide

Directions for someone who knows what they want and is at work.

### Do

- Take one real goal, seen from the user's side, not from the tool's menus.
- Assume competence: start at the first useful action, stop at the goal.
- Order the steps the way people work; fork where reality does ("If the key is
  shared, first ...").
- Prepare for what goes wrong, and say how to check the result.
- Link to the reference for the full list of options.

### Leave out

- Teaching, background, history.
- Completeness for its own sake: every flag belongs in the reference.

**Title**: "How to rotate a signing key", saying exactly what the page does.
"Rotating keys" is ambiguous, "Key rotation" is a concept. Where the
documentation already uses the imperative ("Rotate a signing key"), follow it.

## Reference

A neutral description of the machinery, consulted, not read.

### Do

- Describe, and only describe: facts, types, defaults, limits, errors.
- Mirror the structure of the product: one page per command, module or file.
- Use the same pattern on every page, so readers find the same thing at the
  same place.
- Give short examples that illustrate the syntax.
- Generate it from the code when a generator exists. Generated reference is not
  documentation enough: it answers none of the other three needs.

### Leave out

- Steps, advice, opinions, reasons, marketing: link to the guide or concept.

**Title**: the name of the thing ("`widget sign`", "Configuration file").

## Explanation

A discussion that makes the subject clear, read away from the keyboard. It
lives in `concepts/`.

### Do

- Answer "Can you tell me more about ...?" or "Why ...?".
- Give context: design decisions, history, constraints, consequences.
- Weigh alternatives and admit opinions.
- Connect to neighboring subjects, and keep the page bounded by one question.

### Leave out

- Steps and commands to run: link to the guide.
- Exhaustive facts: link to the reference.

**Title**: a subject that "About" could precede ("(About) key rotation").

## Telling neighbors apart

**Tutorial or guide?** Not beginner or advanced: a guide may cover something
basic. Ask whether the reader is at study or at work.

| | Tutorial | Guide |
| --- | --- | --- |
| Path | One line, chosen by you | Forks with the reader's situation |
| The unexpected | Removed | Prepared for |
| Responsible for success | You | The reader |

"Getting started" is usually a tutorial. When it is only an installation
procedure, it is a guide.

**Reference or explanation?** Ask whether someone would open it while working
(reference) or once they have stepped away from the work (explanation).
Boring lists are reference; what you could read for pleasure is explanation.

**Neighbors attract each other.** The usual blends, and the way out:

| Blend | Sign | Fix |
| --- | --- | --- |
| Tutorial with explanation | Paragraphs of "why" between two steps | Move to `concepts/`, keep one sentence and a link |
| Tutorial with guide | "If you use X, instead ..." | Keep one path; the variants become a guide |
| Guide with reference | A table of every option in the middle | Move the table, keep the options this goal needs |
| Guide with explanation | A background section before the first step | Move it, start at the first action |
| Reference with guide | Numbered steps under an option | Move to a guide, link to it |
| Explanation with reference | Lists of values in the discussion | Move, keep the ones the argument needs |

Sources: [compass](https://diataxis.fr/compass/),
[tutorials](https://diataxis.fr/tutorials/),
[how-to guides](https://diataxis.fr/how-to-guides/),
[reference](https://diataxis.fr/reference/),
[explanation](https://diataxis.fr/explanation/),
[tutorials and how-to guides](https://diataxis.fr/tutorials-how-to/),
[reference and explanation](https://diataxis.fr/reference-explanation/),
[the map](https://diataxis.fr/map/).
