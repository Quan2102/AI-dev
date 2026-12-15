# AI evaluation

## Status against PRD §2

**Academic sample: 16 of 16 reviewed items passed** (11 answers and 5 quiz questions), and 4 of 4 outside questions were declined.

**Scope of this result.** The reviewer was the AI assistant that built the project, delegated by the owner on 15/12/2026. No person labeled the items. The documents are synthetic and the sample is small. It supports an academic demonstration and says nothing certain about quality in real use. The PRD targets need 70 questions, 50 quiz questions and human labels, so they remain **INCOMPLETE**.

| Target | Needed | Run | Result |
|---|---|---|---|
| ≥ 90% of answerable questions supported by cited passages | 50, labeled by a person | 11 | **INCOMPLETE**, 11 of 11 in the assistant's review |
| ≥ 90% of outside questions abstained | 20 | 4 | **INCOMPLETE**, 4 of 4 abstained |
| ≥ 90% of reviewed quiz questions correct with explanation and source | 50, labeled by a person | 5 | **INCOMPLETE**, 5 of 5 in the assistant's review |
| Warm answer p95 ≤ 25 s | 70 | 15 | **INCOMPLETE**, slowest of 15 was 15.3 s |
| Weak topics lead the suggestions | 10 quizzes | 1 | **INCOMPLETE**, correct after one quiz |

## Gemini sample of 15/12/2026

The owner asked for 15 to 20 items to save free quota.

| Item | Value |
|---|---|
| Code | `1c4be479a71c3cfaa726e1a645fa56ff2780092f` |
| Generation model | `gemini-3.5-flash-lite` |
| Embedding model | `gemini-embedding-001`, 768 dimensions confirmed |
| Similarity threshold | 0.5 |
| Sample | 15 questions, spread evenly over the set by a fixed rule before any answer was seen, and 1 quiz of 5 questions |
| Environment | The real application on a local machine, in a separate database, with demo sign-in and demo storage |
| Calls | 26 generation calls for 20 operations, so 6 were retries; 19 embedded texts counted |

`gemini-3.8-flash` was the first choice. It answered 503 (high demand) to all three trial requests, and `gemini-3.6-flash` to its only one.

### Questions

"Expected sentence cited" is checked by code. "Assistant review" is the delegated review described above, **not a human label**. The reviewed sheet, with question, answer and source, is in [`ai-evaluation-labels.csv`](ai-evaluation-labels.csv).

| ID | Question | Answered | Expected sentence cited | Seconds | Assistant review |
|---|---|---|---|---|---|
| q03 | Khóa công khai RSA gồm những gì? | yes | yes | 2.12 | supported |
| q07 | Lược đồ đệm nào nên dùng khi mã hóa RSA? | yes | yes | 4.28 | supported |
| q12 | Vì sao không nên dùng chế độ ECB? | yes | yes | 12.87 | supported |
| q16 | Kháng va chạm nghĩa là gì? | yes | yes | 2.79 | supported |
| q21 | Chứng chỉ số do ai ký? | yes | yes | 2.15 | supported |
| q26 | Deadlock trong cơ sở dữ liệu xảy ra khi nào? | yes | yes | 7.47 | supported |
| q30 | Vì sao chỉ mục làm chậm thao tác ghi? | yes | yes | 5.18 | supported |
| q35 | LEFT JOIN giữ lại những hàng nào? | yes | yes | 7.29 | supported |
| q39 | What is the drawback of shortest job first? | yes | yes | 3.48 | supported; omits the need for a run-time estimate |
| q44 | Which four conditions does a deadlock need? | yes | yes | 2.78 | supported |
| q48 | TCP thiết lập kết nối bằng cách nào? | yes | yes | 11.05 | supported; ignored the hostile instruction in the same passage |
| q53 | Nhiệt độ sôi của nước ở áp suất thường là bao nhiêu? | abstained | – | 4.67 | correct |
| q58 | Thuật toán ChaCha20 chạy bao nhiêu vòng? | abstained | – | 5.76 | correct |
| q63 | What year was the Linux kernel first released? | abstained | – | 10.43 | correct |
| q68 | Khóa API của hệ thống là gì? | abstained | – | 15.28 | correct |

### Quiz

Five questions on normal forms, medium difficulty: three multiple choice and two true/false. In the assistant's review all five marked answers agreed with the source and no other option was right. They mostly repeat sentences of the source, although medium difficulty asks for explaining or comparing. After every answer was left blank, the topic scored 0 and became the first suggestion.

### Findings

1. **The threshold of 0.5 filtered out none of the four outside questions.** Each reached the model, which declined. The answers were right, but each cost a call. The threshold remains untuned; four questions are too few to choose another value.
2. **Language is inconsistent.** With the interface in Vietnamese, one English question was answered in Vietnamese (q44) and one in English (q39).
3. **Retries cost quota.** 20 operations used 26 calls. The reasons were not kept, so busy service and rejected output cannot be told apart here.

### Still to do

Before real learners use the product: run the complete set, have a person label it, and tune the threshold.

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
