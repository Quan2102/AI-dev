# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## 0.1.0 – not released

### Added

- Accounts with sign-up, sign-in, password reset and deletion (F01).
- Workspaces and private PDF, DOCX, PPTX and TXT documents with preview, retry and deletion (F02, F03).
- Background processing that survives a restart (F04).
- Answers and four kinds of summary in which every statement cites a passage (F05, F06).
- Quizzes of 5 to 10 questions that can be interrupted and are graded once on the server (F07, F08).
- Scores per topic with their evidence, and explained suggestions for the next activity (F09, F10).
- Dashboard, progress page with a chart and a table, dark theme, Vietnamese and English (F11, F12).
- Data notice with consent, export of all data (F12).
- Daily AI limits per learner and in total; repeated requests are not charged twice (F13).
- Local demo with Docker Compose, required CI checks and a deployment workflow that needs approval.
- Reproducible source package with checksums (`scripts/package.sh`).
- MIT licence for the code of this repository.
- Dark visual design with a top navigation and a three-column workspace: documents, conversation, sources with a quick quiz. A light theme stays available.

### Known limitations

- In the cloud, sign-up and password reset by email have not been tested. Gemini has been tried on 20 items, which is too few to state its quality.
- Scanned PDFs are rejected, because there is no text recognition. Text inside pictures, charts and SmartArt of a presentation is not read.
- A presentation with macros or embedded binary objects, such as old equations, is rejected. Export it as PDF.
- Pilot limits per learner: 3 workspaces, 5 documents, 5 MB and 50 pages or slides per file, 20 AI calls a day.
- A quiz is removed when one of its source documents is deleted.
- On free hosting, processing pauses while the server sleeps.
- Flashcards, study plans and spaced review (F14–F16) are not included.
- Only Chromium is tested automatically.
