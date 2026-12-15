# Free hosting check

Read from the official pages on **15/12/2026**. Only the Gemini models below were tried with a real key; no limit was tested. Check again on the day of deployment, because providers change these values.

## Findings

| Service | Free limits stated by the provider | Effect on StudyFlow |
|---|---|---|
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | 100 GB transfer a month, 100 deployments a day. A team over its limits can be paused and does not resume by itself | Enough for a static export and 20 learners. The pages read do not repeat the non-commercial rule named in the PRD; the owner confirms the terms when creating the account |
| [Render Free](https://render.com/docs/free) | 0.1 CPU, 512 MB RAM, 750 hours a month. Sleeps after 15 minutes without traffic and takes about one minute to wake. Files are lost on restart. "Do not use them for production applications." | The API uses about 120 MB when idle. Files live in Supabase, never on this disk. Processing pauses while the service sleeps and resumes later. Suitable for a pilot only |
| [Supabase Free](https://supabase.com/pricing) | 500 MB database, 1 GB files, 5 GB egress, 50 MB per file, 50,000 users, 2 active projects. Paused after 1 week without activity. No automatic backups | 20 learners × 5 files × 5 MB is at most 500 MB. Backups must be made by the owner every week |
| [Gemini API](https://ai.google.dev/gemini-api/docs/pricing) | Free models exist, but the free request limits are shown only in AI Studio. Vietnam is an [available region](https://ai.google.dev/gemini-api/docs/available-regions) | The owner reads the limits in AI Studio before setting ours |
| [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Standard runners are free for public repositories. 500 MB of artifacts | The repository is public. Reports are kept for 14 days |

## Rules that follow

1. **Embedding model:** use `gemini-embedding-001`. The adapter sends a task type and normalizes shortened vectors, as that model requires. `gemini-embedding-2` [does not accept a task type](https://ai.google.dev/gemini-api/docs/embeddings) and needs an adapter change first. Both offer 768 dimensions.
2. **Daily limits:** Gemini resets at midnight Pacific time, StudyFlow at 00:00 UTC. One Gemini day therefore overlaps two of ours. Set `GLOBAL_DAILY_GENERATION_LIMIT` and `GLOBAL_DAILY_EMBEDDING_LIMIT` to **less than half** of the provider's daily limit.
3. **Data use:** on the free tier, Google may use submitted content to improve products, and human reviewers may read it. The data notice in the app says so. Only public, non-sensitive documents are allowed.
4. **Learners:** the [terms](https://ai.google.dev/gemini-api/terms) require users to be 18 or older, describe the API as intended for professional or business use, and do not allow the free tier for users in the EEA, Switzerland or the United Kingdom. On 15/12/2026 the owner accepted these terms for an academic trial. Every learner must still meet the age and region rules.
5. **Cost:** add no payment method. Without one, the services stop instead of charging.

## Owner decisions

| Decision of 15/12/2026 | Consequence |
|---|---|
| Accept the project locally with Docker Compose; on 16/12/2026 the owner also deployed it to the free tiers | Evidence and open problems are in [`deployment.md`](evidence/deployment.md). The limits above were not checked again |
| The repository uses the [MIT licence](../LICENSE) | It covers our own code only. PyMuPDF stays under AGPL-3.0 or a commercial licence, so its terms must be met before images are shared or the application is hosted for others |

## Verified configuration

| Item | Value |
|---|---|
| Gemini generation model | `gemini-3.5-flash-lite` works with the adapter (15/12/2026). `gemini-3.8-flash` and `gemini-3.6-flash` were overloaded. `gemini-2.5-flash` answers 404: closed to new users |
| Gemini embedding model and dimension | `gemini-embedding-001`, 768: works (15/12/2026). `text-embedding-004` answers 404 |
| Daily limits and billing tier of the project | NOT VERIFIED. Visible only in AI Studio |
| Regions of Supabase and Render | Supabase `eu-west-1`, seen from its address. Render: NOT VERIFIED |
