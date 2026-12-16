# AI pipeline

Two providers implement one contract (`backend/app/adapters/ai/base.py`): Gemini over REST, and a deterministic mock that copies sentences from the passages. The mock serves tests and the local demo only.

## From file to passages

1. **Parse.** PDF by page (PyMuPDF), DOCX by heading, PPTX by slide (python-pptx), TXT by paragraph. A slide gives its title, text boxes, groups, tables and speaker notes; pictures, charts, SmartArt and the repeated footer are not read. Encrypted, damaged, scanned or oversized files fail with a specific code. There is no OCR.
2. **Chunk.** About 500 tokens with about 80 tokens of overlap, never across a page, slide or section. Each chunk keeps its character offsets and its real page or section. The page number of a PPTX chunk is its slide number. DOCX and TXT have no page numbers, so none are shown.
3. **Embed.** Batches of 50, 768 dimensions, with the model name stored beside the vector. Vectors of another model are never compared.
4. **Topics.** One call names the topics of the document and the passages about each. Topics with the same normalized label are merged within a workspace.

## Answering

1. Check the owner, the consent and that a document is ready. Reserve quota.
2. Embed the question and take the 6 nearest passages of that workspace above the similarity threshold. With none, abstain without a generation call.
3. Send the passages as numbered JSON data. The instruction says that everything in the data is untrusted and that only stated facts may be used. The model has no tools.
4. Read a structured answer: short statements, each with passage numbers.
5. Remove numbers outside the retrieved set, then statements without a number. With no statement left, abstain.
6. Show each number as a link to the stored passage, so a citation always opens real text.

Summaries use the same rule for every point. Long documents are summarized in batches of up to 12,000 words, then combined in at most three rounds while the original passages are kept. Quizzes are rejected as a whole if any question lacks a source, has duplicate options, a wrong type or repeats another question.

Invalid output is requested once more. A short outage is retried twice with a delay. Every request counts toward the quota. No other provider or paid plan takes over.

## Parameters

| Parameter | Value | Basis |
|---|---|---|
| Passages per question | 6 | PRD starting point |
| Similarity threshold, Gemini | 0.5 | **Untuned.** In the first sample it filtered out no outside question |
| Chunk size and overlap | ~500 and ~80 tokens | PRD starting point |
| Temperature | 0.2 | Assumption |
| Mastery update | 70% old score, 30% new result | PRD |

## Evaluation

`tests/evaluation` holds a synthetic corpus in Vietnamese and English, one document with hidden instructions, 50 answerable questions with the sentence that answers each, and 20 questions outside the corpus. Several of those are near misses: the subject occurs, the answer does not.

The tool runs the real application with the configured provider in a separate database:

```bash
cd backend
createdb studyflow_eval   # needs the pgvector extension
export DATABASE_URL=postgresql+psycopg://…/studyflow_eval
export AI_PROVIDER=gemini GEMINI_API_KEY=… AI_GENERATION_MODEL=… AI_EMBEDDING_MODEL=…
python ../tests/evaluation/evaluate.py run ../tests/evaluation/results/first --delay 10
```

One complete run needs at least 84 generation calls (4 documents, 70 questions, 10 quizzes) and 74 embedding calls. Global limits still apply. If the quota ends, run the same command again later; finished items are kept.

To save quota, add `--questions 15 --quizzes 1`. The sample is always the same and its result stays `INCOMPLETE`.

A person then fills the `label` column of `labels.csv`:

- **Answer:** `y` if every statement is supported by the quoted passages and the question is answered.
- **Quiz question:** `y` if the marked answer is right, no other option is right, and the explanation and the source support it.

`evaluate.py score <folder>` compares the result with the targets of PRD §2. A missing label gives `INCOMPLETE`, never a pass. The tool also reports how often the expected sentence was cited, the 95th percentile of answer time and whether weak topics lead the suggestions.

Results are recorded in [`evidence/ai-evaluation.md`](evidence/ai-evaluation.md).
