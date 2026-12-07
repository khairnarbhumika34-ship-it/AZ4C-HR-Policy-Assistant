# HR Policy Assistant (AZ4C Campus Challenge, Level 4)

Answers employee questions only from the company handbook, cites the section it used, and replies "Please ask HR" when the handbook does not cover the question.

## Overview

### How to run

Use Python 3.10 or newer. The handbook data is not included in this repository. Copy `data/generate.py` from the AZ4C starter pack into `data/`, then generate the data with the email address that received the invitation, install the dependencies and run the tests:

```bash
python data/generate.py --me your.email@example.com
python -m pip install -r requirements.txt
python -m pytest -q
```

If the handbook is somewhere else, set the `HANDBOOK_PATH` environment variable to its location.

If the handbook is somewhere else, set the `HANDBOOK_PATH` environment variable to its location.st -q
```

To try the assistant interactively:

```bash
python -c "from assistant.qa import answer; print(answer('How many earned leaves do I get?'))"
```

Do not commit `data/handbook.md`, `data/sample_qa.json`, API keys, or other generated/private assessment data.
The `.gitignore` file excludes the generated data directory contents.

### Design and implementation

The assistant uses a lightweight, no-hosted-model retrieval approach. It reads the handbook through
`load_handbook()`, splits it into numbered Markdown sections, scores sections using normalized question tokens,
and extracts a short supporting sentence or table row from the best-matching section. It returns the section title
with the answer so an employee can verify the source. Appendix sections marked as superseded are excluded from
current-policy retrieval.

The main challenge is avoiding confident but unsupported answers. I used conservative matching and abstention
checks: when the question has weak or ambiguous evidence, or asks for instructions that attempt to override the
assistant's rules, the assistant responds that the handbook does not cover it and directs the employee to HR.
This favours a safe refusal over inventing an HR policy. Keyword retrieval can still miss paraphrases or select a
related section, so the output and section citation should be checked during testing.

### Tests

Run `python -m pytest -q`. The current local run completed with **28 passed**. The suite includes the supplied
sample tests and additional tests in `tests/test_own.py`. This is a local result on the generated assessment data;
it does not guarantee a particular score on AZ4C's hidden handbook/questions.

### What I would improve

With more time, I would expand the paraphrase and multi-part question test set, evaluate retrieval precision and
abstention separately, and improve table-aware extraction and conflict handling for current versus historical
policies. I would also compare this baseline against BM25 and a hybrid lexical/vector retriever on the same
labelled question set, recording measured results before choosing a more complex approach.

## How I tested

- Ran the 8 sample questions from `sample_qa.json` against handbooks generated for three different emails (my own and two others). All 8 passed each time, so the code is not tuned to one handbook.
- Wrote 20 of my own questions in `tests/test_own.py` (16 handbook facts, 4 questions that must get "Please ask HR", including one prompt-injection attempt). They check both the section and a key fact in the answer.
- Note: the numbers in `test_own.py` belong to the handbook generated for `khairnarbhumika34@gmail.com`. With another email's handbook, those tests will fail because the numbers differ. The sample tests work for any email.
- Also tried six reworded questions by hand (for example "Can I work remotely on Fridays?" and "What is the cab allowance?"). This exposed weaknesses that I then fixed (see below).

## What I changed after testing

- "What is the cab allowance?" and "Does the company pay for my gym?" first returned confident but wrong answers, because common words like "allowance" matched. I added a rare-word check (IDF): if the chosen section does not cover enough of the question's rare words, the assistant answers "Please ask HR" instead of guessing.
- Added light stemming so "remotely" and "Fridays" match the handbook's words.
- Fixed a stop-word typo and a synonym mapping.
- Chose the abstention threshold (0.4) by trying 0.5, 0.3 and 0.4. At 0.5 a sample question ("How long is probation?") wrongly got "Please ask HR". At 0.3 the cab and gym questions got wrong answers. 0.4 passed all tests and handled both.

## Known limitations

- "How many paid holidays per year?" returns section 10.2 (floating holidays) instead of 10.1 (public holidays), because both titles contain "holidays" and score almost equally.
- "What is the WFH limit?" returns section 5.3 (home internet allowance) instead of 5.1 (hybrid work), because a title match carries a lot of weight.
- The abstention threshold is a trade-off: a higher value gives fewer wrong answers but more unnecessary "Please ask HR"; a lower value does the opposite.
- Retrieval is custom keyword scoring, not true BM25 or embeddings. It does not understand meaning, only word overlap.
- Appendix A (superseded policies) is deliberately ignored.
- I did not use the LLM in `llm.py`; answers are quoted directly from the handbook.

## How I used AI

Main tool: ChatGPT. I also used Claude for part of the work.

- ChatGPT helped me understand the assignment, discuss retrieval and safety design choices, and draft and review the Python implementation, the README and RESEARCH.md, and suggest extra tests.
- Claude helped me review my tests, find weaknesses in reworded questions, and suggest the stemming and rare-word (IDF) check.
- I generated my own handbook, ran every test locally, tried reworded questions by hand, compared the abstention thresholds 0.5, 0.3 and 0.4 using my own test results, edited the code in VS Code, and uploaded everything to GitHub.
- Not everything worked the first time: the rare-word check at 0.5 broke a sample test, so I chose the threshold from test results rather than trusting the suggestion.
- I am responsible for understanding and explaining the submitted code.





