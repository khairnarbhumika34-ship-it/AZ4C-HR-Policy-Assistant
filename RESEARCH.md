# Research note — Level 4 HR policy assistant

## 1. Chunking: how I split the handbook

| Option | How it works | Good for | Problem for this handbook |
| --- | --- | --- | --- |
| By section heading | Keep each numbered `###` policy section together. | Preserves section number, title and policy context for citations. | A very long section may contain several topics; tables need careful handling. |
| Fixed size (N words) with overlap | Split text into similarly sized windows and repeat some words between adjacent windows. | Useful when documents have no reliable headings or sections are too long. | A window can cut a policy or table in half, and the answer may lose its section label. |
| Whole chapter | Keep all text under a chapter heading together. | Keeps broad chapter context. | Chapters can contain several unrelated policies, making retrieval less precise. |

**Chosen:** numbered-section chunking. The parser reads numbered `###` headings and keeps the heading as the citation label. This fits a handbook whose questions often refer to a specific policy and whose answer must name its section. Appendix A headings (`A.x`) are excluded because the handbook says those policies are superseded. The current implementation keeps each section's body, including table rows, together. It does not yet split unusually long sections further.

## 2. Retrieval: how I find the right section

| Option | How it works | Good for | Limitation |
| --- | --- | --- | --- |
| Keyword / BM25 | Ranks text using query-term matches, with term frequency and document-length normalization in BM25. | Exact policy terms, section numbers, grades, amounts and dates. | Can miss paraphrases and synonyms unless they are normalized. |
| Vector search | Embeds the question and sections, then finds semantically similar vectors. | Paraphrases and related wording even when the exact words differ. | May rank a generally similar section above the exact policy; needs an embedding model and threshold tuning. |
| Hybrid | Combines keyword and vector rankings, for example with reciprocal-rank fusion. | Can combine exact matches with semantic matches. | More components and thresholds to maintain; still needs evaluation on the actual handbook. |

**Chosen:** a lightweight, section-aware keyword scorer with a small synonym map. It is BM25-inspired only in the broad sense that it scores term matches; it is **not a BM25 implementation**. It gives extra weight to title matches and exact section-number references, and checks for weak or ambiguous matches before answering. It also applies light stemming (for example Fridays → Friday). I chose it because the handbook is small, contains important exact values and section identifiers, and the starter pack can run without an external model or API key. I reviewed vector and hybrid approaches but did not implement or benchmark them in this version. A future version could compare them on the same labelled test set and use reciprocal-rank fusion to combine their rankings.

## 3. Stopping made-up answers

The assistant returns `Please ask HR` when the question is empty, contains instruction-override language, has too few matching terms, has a weak or ambiguous section match, or produces no useful excerpt. It retrieves only from `load_handbook()` at runtime; it does not put policy numbers into the code. Appendix A superseded policies are excluded from section retrieval. The returned answer is an excerpt from the selected section, and the section heading is returned separately.

After picking the best section, it also checks whether that section covers the question's rare words (IDF-weighted). If less than 40% of the rare-word weight is covered, it answers "Please ask HR" instead of guessing. I found this was needed after "What is the cab allowance?" and "Does the company pay for my gym?" returned confident but wrong answers.

This is a conservative rule-based baseline, not a guarantee against every wrong answer. A question with misleading but overlapping words may still retrieve the wrong excerpt. The current override-word check is intentionally simple and could be improved with more adversarial tests. The implementation also needs more robust handling of multi-part questions and tables with complex layouts.

## 4. My test set and my accuracy

My additional labelled test set is in `tests/test_own.py` (20 questions: 16 covered questions and 4 unsupported/untrusted questions). The covered questions include paraphrases, policy exceptions, section numbers, numeric values and table lookups. The unsupported questions check that the assistant escalates instead of inventing a policy.

I ran `python -m pytest -q` locally after implementing the assistant.

| Measure | Result |
| --- | ---: |
| Questions in my additional test set | 20 |
| Covered questions with expected section and fact | 16 / 16 |
| Unsupported/untrusted questions escalated to HR | 4 / 4 |
| Covered questions incorrectly refused | 0 / 16 |
| Overall additional test cases meeting their assertions | 20 / 20 |
| Full provided + own pytest suite | 28 / 28 passed |

These are results on my own small test set and generated handbook only. They are not a measurement of hidden-test accuracy. The tests check the expected section and a key fact, not full semantic equivalence of every answer.

I also tried 6 reworded questions by hand. 4 of 6 gave the correct result: "Can I work remotely on Fridays?" (5.1), "How long is the notice period if I resign as a manager?" (8.1), and the unsupported "What is the cab allowance?" and "Does the company pay for my gym?" questions (both Please ask HR). 2 of 6 failed: "How many paid holidays per year?" returned 10.2 instead of 10.1, and "What is the WFH limit?" returned 5.3 instead of 5.1. The cause is the heavy weight on title matches. This is my main known weakness.

**Known limitations / what I would try next:** add more paraphrases and two-part questions; test all handbook tables and superseded-policy traps; measure false answers and false refusals separately on a larger held-out set; compare the current scorer against BM25, vector search and hybrid retrieval; and improve excerpt selection so that it returns all requested facts without unrelated neighbouring sentences.

## References consulted

- Robertson, S. and Zaragoza, H. (2009), *The Probabilistic Relevance Framework: BM25 and Beyond*: https://doi.org/10.1561/1500000019
- Sentence Transformers, *Semantic Search*: https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html
- OpenSearch, *Hybrid search*: https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/
- OpenSearch, *Reciprocal rank fusion*: https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/rrf/
