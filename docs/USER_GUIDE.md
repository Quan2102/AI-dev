# User guide

The app opens in Vietnamese. Select **English** at the bottom of the menu to see the names used here.

## Start

1. **Create an account** with an email address and a password of at least 8 characters. In the demo you can also sign in as `an@example.com` with `studyflow-demo`.
2. Open **Workspaces** and create one for each subject.
3. Read the data notice and accept it. It says where your documents go.
4. Upload a PDF, DOCX, PPTX or TXT file, or use the sample. Limits: 5 MB and 50 pages or slides per file, 5 documents, 3 workspaces.

The document changes from *Queued* to *Ready*. You can leave the page meanwhile. If it fails, the reason is shown. A scanned PDF cannot be read, because it contains pictures of text.

## Ask

Open the **Ask** tab of the workspace. Each answer has numbers such as `[1]`. Select a number to see the passage, and from there open the place in the document. **Check important statements against the source: AI can be wrong.**

If your documents do not contain the answer, the app says so. Try the words that the document uses.

## Summarize

Open a document, or the **Study** tab, and choose *Quick*, *Detailed*, *Key concepts* or *Exam review*. A new summary replaces the earlier one of the same kind.

## Take a quiz

In the **Quizzes** tab, choose a topic, a difficulty and 5 to 10 questions. Answers are saved while you work, so you can stop and continue later. After you submit, you see your score, the right answers, explanations and sources. A blank answer counts as wrong, and a submitted quiz cannot be changed.

## Follow your progress

**Today** shows the most useful next activity and your scores. **Progress** shows every topic over time, also as a table.

| Score | Meaning | Suggestion |
|---|---|---|
| Below 50 | Needs review | Read the source, then take an easy quiz |
| 50 to 79 | Developing | Practice more |
| 80 and above | Strong | Refresh after some time |
| Dashed line | Not tested yet | Take a first quiz |

The first quiz sets the score. Each later quiz counts 30% and the earlier score 70%. With few questions the score is marked as uncertain. It guides your study; it does not measure ability.

## Daily AI limit

You have 20 AI calls a day. **Settings** shows how many are left and when they reset. A question, a quiz or a new document usually uses one. A document uploaded without calls left waits until the next day.

## Your data

In **Settings** you can:

- change the language and theme. New answers and quizzes use the chosen language;
- withdraw consent. You can still read everything, but AI features stop;
- download your data as a JSON file. Download original files from each document's page;
- delete the account with all files, conversations and scores. This cannot be undone.

Deleting a document also removes the quizzes made from it and clears answers that cited it.

## Problems

| Message | What to do |
|---|---|
| Cannot reach the server | Check your connection. On free hosting the first request can take about a minute |
| Session has expired | Sign in again. Submitted work and saved answers are kept |
| AI service is unavailable | Send the same request again. An answer that was already made is not charged twice |
| File cannot be read | Remove the password, or export the document again as PDF or DOCX |
