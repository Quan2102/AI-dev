# Design system

StudyFlow is a dark study workspace. The learner's documents, the conversation and its evidence stay side by side, and one violet-blue gradient marks what the AI produced and what to do next.

The design follows a reference image the owner supplied on 16/12/2026. It replaces the light look of 15/12/2026 and the earlier prototype in [`design/`](design/), which are kept as history. At the owner's request it departs from the token values in PRD section 6.

## Two ideas that identify the product

1. **Margin notes.** A bracketed numeral in an answer, such as `[1]`, matches a numbered card under "Nguồn trích dẫn" with the actual passage and its location. From 1024 px the cards form a right column; below that they open as a bottom sheet. Selecting a numeral highlights its card. The page drawing on a card is decorative; the page number beside the title is real.
2. **Evidence scale.** Mastery is a position on a ruled 0–100 scale with marks at 50 and 80, next to the number of questions behind it. An unassessed topic has a dashed scale with no position, so it can never be read as zero.

Use neither as decoration where there is no source or no assessment.

## Colour tokens

Components use token names only. Ratios were computed with the WCAG 2 formula against the listed background.

| Token | Dark (default) | Light | Use | Lowest ratio, light / dark |
|---|---|---|---|---|
| `canvas` | `#0B0E17` | `#F5F6FD` | Page | – |
| `surface` | `#111625` | `#FFFFFF` | Panels | – |
| `raised` | `#171D30` | `#F8F9FE` | Inputs and cards inside a panel | – |
| `ink` | `#F1F4FB` | `#0F172A` | Text | 15.97 / 12.82 |
| `muted` | `#A7B0C5` | `#475569` | Secondary text | 6.78 / 6.49 |
| `primary` | `#A5B4FC` | `#4F46E5` | Links, current item, icons | 5.62 / 7.08 |
| `cite` | `#7DD3FC` | `#0369A1` | Citation numbers | 5.31 / 8.47 |
| `soft` | `#222850` | `#EEF2FF` | Selected row, question bubble, source number | – |
| `answer` | `#1A2247` | `#F3F1FF` | Start of the answer bubble | – |
| `answer-end` | `#2A1D4D` | `#FAF5FF` | End of the answer bubble | – |
| `line` | `#232A40` | `#E2E6F3` | Dividers; never the only cue | 1.25 / 1.27 |
| `control` | `#66738F` | `#7C8AA0` | Input and checkbox outlines | 3.25 / 3.52 |
| `ok` | `#34D399` | `#047857` | Ready, correct, strong | 5.09 / 8.71 |
| `warn` | `#FBBF24` | `#B45309` | Developing, limits | 4.50 / 9.11 |
| `bad` | `#FCA5A5` | `#B91C1C` | Errors, needs review | 6.00 / 8.82 |
| `marker` | `#2E3270` | `#FEF08A` | Cited passage in the document reader. Nothing else | – |

Workspace and step icons also use the `sky`, `teal` and `plum` tiles from `globals.css`. They carry no meaning.

**Gradient.** `#6366F1` → `#8B5CF6` is used for the logo, avatars, progress bars and the edge of AI answers. Under white text it reaches only 4.47 and 4.23, so buttons use the darker pair `#5B5FEF` → `#8250F2` (4.85 and 4.80).

**Theme.** The page is dark until the learner chooses another theme in Settings. Light and "follow the device" stay available.

`line` fails 3:1 on purpose. A boundary that identifies a control uses `control`. Status always has an icon or a word as well as a colour.

## Type

Inter Variable, self-hosted with its Vietnamese subset. Fallback: `"Segoe UI", system-ui, sans-serif`. No second family: weight and size carry the hierarchy.

| Role | Size / line | Weight |
|---|---|---|
| Home headline | 44 / 56 (32 / 42 below 768 px) | 700 |
| Page title | 30 / 40 (24 / 32 below 768 px) | 650 |
| Section title | 18 / 28 | 600 |
| Body and answers | 16 / 28 reading, 15 / 24 interface | 400 |
| Support | 13 / 20 | 400 or 500 |

Vietnamese stacks diacritics above and below the letters: never set line height under 1.3 or tighten tracking on body text. Use sentence case. Numbers in scales and tables use tabular figures.

## Space, shape and motion

- 4/8 px grid. Page gutter is 16 px on phones, 24 px on tablets and 32 px on desktop.
- Radius: 10 px for controls, 14 px for panels and dialogs. Table rows and list items have none.
- Panels have a thin violet edge instead of a shadow. The glow belongs to the home page example, the sign-in card, the logo, the selected source and buttons under the pointer.
- Content is at most 1344 px wide; single-column pages 760 px; documents panel 264 px; source column 304 px.
- Motion only answers an action (opening a sheet, revealing an explanation), takes at most 180 ms and stops under `prefers-reduced-motion`.

## Layout

```
≥1280   top nav | documents and topics 264 | conversation | sources and quick quiz 304
1024    top nav | conversation | sources and quick quiz 304
768     top bar, drawer | one column | sources in a sheet
360     top bar, drawer | one column, composer at the bottom edge | sources in a bottom sheet
```

## Honest numbers

Every number in the workspace comes from the API. A closed ring means "ready"; a document in progress has a moving ring because no percentage is known. "Độ hiểu bài" is the mean of the tested topics and says how many topics that is. The AI banner names the simulated AI in the demo. "Đã kết nối" means that the API answered, calls are left today and the last question did not fail; it does not send a test request to the provider.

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
