# Design system

StudyFlow looks like a well-edited study text, not a dashboard template. The reader's material is the main column; evidence sits beside it as margin notes. Everything else stays quiet.

Prototype: [`design/prototype.html`](design/prototype.html) (dashboard, workspace, chat, quiz). Screenshots are in [`design/`](design/).

## Two ideas that identify the product

1. **Margin notes.** A bracketed numeral in an answer, such as `[1]`, matches a numbered note beside the text holding the actual passage and its location. From 1024 px the notes form a right column; below that they open as a bottom sheet. Selecting a numeral highlights its note.
2. **Evidence scale.** Mastery is a position on a ruled 0–100 scale with marks at 50 and 80, next to the number of questions behind it. An unassessed topic has a dashed scale with no position, so it can never be read as zero.

Use neither as decoration where there is no source or no assessment.

## Colour tokens

Components use token names only. Ratios were computed with the WCAG 2 formula against the listed background.

| Token | Light | Dark | Use | Lowest ratio, light / dark |
|---|---|---|---|---|
| `canvas` | `#F8FAFC` | `#0F172A` | Page | – |
| `surface` | `#FFFFFF` | `#1E293B` | Panels, inputs | – |
| `ink` | `#0F172A` | `#F8FAFC` | Text | 17.06 / 13.98 |
| `muted` | `#475569` | `#CBD5E1` | Secondary text | 7.24 / 9.85 |
| `primary` | `#4F46E5` | `#A5B4FC` | Actions, links, current item | 6.29 / 7.34 |
| `on-primary` | `#FFFFFF` | `#0F172A` | Text on primary | 6.29 / 8.96 |
| `soft` | `#EEF2FF` | `#312E81` | Selected row, cited passage | 5.62 / 5.73 with primary |
| `line` | `#E2E8F0` | `#334155` | Dividers; never the only cue | 1.23 / 1.41 |
| `control` | `#7C8AA0` | `#7C8CA5` | Input and checkbox outlines | 3.35 / 4.29 |
| `ok` | `#047857` | `#6EE7B7` | Correct, strong | 5.48 / 9.60 |
| `warn` | `#B45309` | `#FCD34D` | Developing, limits | 5.02 / 10.15 |
| `bad` | `#B91C1C` | `#FCA5A5` | Errors, needs review | 6.47 / 7.71 |

`line` fails 3:1 on purpose. A boundary that identifies a control uses `control`. Status always has an icon or a word as well as a colour.

## Type

Inter Variable, self-hosted with its Vietnamese subset. Fallback: `"Segoe UI", system-ui, sans-serif`. No second family: weight and size carry the hierarchy.

| Role | Size / line | Weight |
|---|---|---|
| Page title | 28 / 36 (24 / 32 below 768 px) | 650 |
| Section title | 18 / 28 | 600 |
| Body and answers | 16 / 28 reading, 15 / 24 interface | 400 |
| Support | 13 / 20 | 400 or 500 |

Vietnamese stacks diacritics above and below the letters: never set line height under 1.3 or tighten tracking on body text. Use sentence case. Numbers in scales and tables use tabular figures.

## Space, shape and motion

- 4/8 px grid. Page gutter is 16 px on phones, 24 px on tablets and 32 px on desktop.
- Radius: 10 px for controls, 12 px for panels and dialogs. Table rows and list items have none.
- Prefer ruled lists to grids of cards. Only dialogs, menus and sheets cast a shadow.
- Reading column 720 px; left navigation 240 px; note column 320 px.
- Motion only answers an action (opening a sheet, revealing an explanation), takes at most 180 ms and stops under `prefers-reduced-motion`. No gradients.

## Layout

```
≥1024   nav 240 | reading column ≤720 | margin notes 320
768     top bar, drawer | reading column | notes in a sheet
360     top bar, drawer | one column, full-width primary action | notes in a bottom sheet
```

## States

| State | Treatment |
|---|---|
| Loading | Skeleton in the final shape; `aria-busy`; no spinner for a whole page |
| Empty | One sentence on what belongs here, then the action that fills it |
| Error | What failed, what to do, a retry button, and the request ID as small text |
| Disabled | Still readable, with the reason beside the control |
| Success | The result itself; a toast only when the result is off screen |
| Demo | A persistent bar states that the AI and accounts are simulated |

## Accessibility contract

Focus ring is 2 px `primary` with a 2 px offset. Targets are at least 24 px, and 44 px for primary mobile actions. Dialogs trap and restore focus. Charts have an equivalent table. Quiz options are native radio inputs, so arrow keys work.

## Writing

Vietnamese first, addressing the learner as "bạn". Buttons name the action ("Tạo bài kiểm tra") and the confirmation repeats it ("Đã tạo bài kiểm tra"). Errors say what to do next. No claims about learning gains.
