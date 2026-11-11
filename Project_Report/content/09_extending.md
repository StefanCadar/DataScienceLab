# Extending this report

This PDF is generated from the Markdown files in `Project_Report/content/`, so new material goes there rather than into the PDF. Chapter and section numbers, the contents page and PDF bookmarks all update automatically.

## Add a chapter

1. Copy `content/_template.md` to a new numbered file, such as `content/10_first_model_results.md`. Chapters are ordered by filename.
2. Put the commit your chapter describes in its `pin` line. Existing chapters keep their own commit, so their links stay correct.
3. Push that commit, so the links work for readers.
4. Run the build from the repository root. It needs `reportlab` and `pyyaml`.

```
python Project_Report/build.py
```

The build overwrites `Project_Report.pdf`. If any code reference points to a missing file or to lines that do not exist, it lists the problem and does not write the PDF.

## Markup

@widths 42 58
| Write this | To get |
|---|---|
| `# Title`, `## Title`, `### Title` | A chapter, a numbered section or an unnumbered subsection. |
| `**bold**`, `*italic*`, `[text](https://...)` | Inline formatting and a web link. Inline code uses backticks. |
| `- item` or `1. item` | A list. Indent continuation lines by two spaces. |
| Pipe table, `\|a\|b\|` | A table. A `@widths 30 70` line before it sets relative column widths. |
| Three backticks, before and after | A plain code or command block. |
| `[[bench/schema.py:22-35]]` | A checked link to those lines on GitHub. Line numbers are optional, and folders also work. |
| `@code bench/schema.py:22-35` | Those lines of code printed in the PDF, with a link. |
| `@flow A \| B \| C` | A row of boxes joined by arrows. |
| `@note text`, `@warn text` | A highlighted one-line callout. |
| `@ctf-table family cohort` | Count tables from the CTF metadata, side by side. Other fields work too, such as `year`, `difficulty` and `language`. |
| `@pagebreak` | A new page. |

Shorthands such as `bench/` are defined in `content/00_meta.yml`, which also holds the title, authors and default commit. To add a new kind of block, add a branch for its directive in `Builder.chapter_story` in `Project_Report/build.py`.
