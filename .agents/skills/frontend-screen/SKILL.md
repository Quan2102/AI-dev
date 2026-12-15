---
name: frontend-screen
description: Use when building or changing any StudyFlow screen or component.
---
# Frontend screen

- Read `docs/DESIGN_SYSTEM.md`. Use semantic tokens (`bg-surface`, `text-muted`), never raw hex values in components.
- Static export: no server actions, no dynamic segments. Read IDs from the query string inside a `Suspense` boundary.
- Every string lives in both `lib/i18n/vi.ts` and `lib/i18n/en.ts`. Vietnamese is the default.
- Implement loading, empty, error, success and disabled states before polishing the success state.
- Render AI and document text as React text nodes. Never use `dangerouslySetInnerHTML` for it.
- Unknown mastery is shown as unknown, never as zero. Never invent a metric.
- Check 360, 768 and 1440 px, keyboard order, visible focus, both themes and reduced motion with real screenshots.
