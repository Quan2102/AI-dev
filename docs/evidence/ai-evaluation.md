# AI evaluation

## Real provider

| Target (PRD §2) | Sample | Result |
|---|---|---|
| ≥ 90% of answerable questions supported by cited passages | 50 | **NOT RUN** |
| ≥ 90% of outside questions abstained | 20 | **NOT RUN** |
| ≥ 90% of reviewed quiz questions correct with explanation and source | 50 | **NOT RUN** |
| Warm answer p95 ≤ 25 s | 70 | **NOT RUN** |
| Weak topics lead the suggestions | 10 quizzes | **NOT RUN** |

**Blocked by:** no Gemini API key and no human reviewer were available on 15/12/2026. The Gemini adapter has been tested only with a fake transport. The model names, the 768-dimension output and the similarity threshold are unverified. Release gate: closed.

## Trial of the tool with the mock provider, 15/12/2026

The mock copies sentences that share words with the question. These numbers show that the tool completes and can detect failures. They say **nothing** about the quality of real answers.

| Measure | Result |
|---|---|
| Items finished | 70 questions and 50 quiz questions, resumed once after an interruption |
| Answerable questions answered | 43 of 50 |
| Expected sentence cited | 43 of 50 |
| Outside questions abstained | 17 of 20: below the target, and reported as `FAIL` |
| Human labels | none, so grounded answers and quiz quality are `INCOMPLETE` |
| Suggestions | topics answered wrong came first, then untested, then strong ones |
