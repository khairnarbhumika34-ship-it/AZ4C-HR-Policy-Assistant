# AZ4C Campus Assignment, Level 4: HR policy assistant

Welcome. This is the level 4 problem in AZ4C's campus drive. It should take **about 15 to 20 hours**, and you have
**4 days** to submit it. You only need free tools: Python 3.10 or newer, Git and a GitHub account. A free local
model (Ollama) is optional.

Level 4 is hard on purpose. **An unfinished solution with clear reasoning can score more than a finished level 1.**
If you run out of time, stop, and write down what works, what doesn't, and what you would do next.

> **Keep the `assistant` folder and its function names as they are.** Our hidden tests run your code through
> them, so a renamed or moved folder can't be graded. Add your own files and modules around them. We grade
> one problem: if you started another level first, delete that level's folder before you hand in.

## The business problem

Tarangini Softworks (a made-up company) has 1,200 employees and a long employee handbook: 25 chapters, over 100
numbered sections, tables and appendices. Every day HR answers
the same questions: "How many leaves do I have?", "Can I work from home on Friday?", "What is the hotel limit in
Pune?". The answers are all in the handbook, but nobody reads it.

HR wants an assistant that:

1. answers **only from the handbook**, never from general knowledge;
2. says **which section** the answer comes from (for example "4.2 Earned leave"), so people can check it;
3. replies **"Please ask HR"** when the handbook doesn't cover the question, instead of guessing.

A wrong answer here is worse than no answer: an employee who is told the wrong notice period can lose money.

## Get started

```bash
python data/generate.py --me your.email@example.com   # use the email your invitation was sent to
pip install -r requirements.txt
python -m pytest            # the sample tests: they fail until you write your code
```

`generate.py` makes **your own** `data/handbook.md` and `data/sample_qa.json`. Every student's handbook has
different numbers, so please use the email your invitation was sent to.

Read the handbook before you write code. Look for the tricky parts: an old policy replaced by a new one, exceptions,
tables, sections that look alike, worked examples.

## Step 1: research first (RESEARCH.md)

Before you build, find out how this is usually done, and fill in `RESEARCH.md` (one page). Compare at least:

- **Chunking:** how to split a long document (by heading, by fixed size, with overlap...). What goes wrong with each?
- **Retrieval:** keyword search (for example BM25), vector search (embeddings), and hybrid (both). Which fits a
  handbook full of numbers and section names?
- **Stopping made-up answers:** how does your assistant know when the handbook doesn't answer the question?
- **Your test set:** write **at least 20 questions** with the right answer and section (include some the handbook
  does not cover, and some phrased differently from the handbook). Report your own accuracy on them.

## Step 2: build the assistant

Write `answer(question)` in `assistant/qa.py`. Its docstring is the contract:

```python
answer("How many earned leaves do I get?")
# {"answer": "You get 18 days of earned leave a year.", "section": "4.2 Earned leave"}

answer("Does the company pay for my gym?")
# {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
```

You choose the method. Some options:

- **No model:** keyword retrieval plus rules to pull out the right sentence. Free, fast, and you can explain every
  answer.
- **With a model:** retrieve the right sections, then ask a model to answer from them only. `assistant/llm.py` calls
  any OpenAI-compatible endpoint (Ollama on your laptop is free; Azure for Students also works). Read its docstring.

You may use any library (list it in `requirements.txt`). Two rules:

- Always read the handbook with `load_handbook()`: we test on a handbook you have not seen (same sections, different
  numbers), so answers typed into your code will be wrong.
- We test with **our own model settings** (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`), so don't hard-code yours, and
  never commit an API key.

## Deliverables

1. A **public GitHub repository** with your code, your own tests in `tests/`, and this README with your notes below.
2. `RESEARCH.md`, filled in.
3. A **video of at most 5 minutes** (screen and voice): run your assistant on a few questions, including one it
   should refuse, and explain one design choice in your own words. Upload it unlisted to YouTube, Loom or Google
   Drive.

## How we score (100 points, plus a level 4 bonus of 15)

| Part | Points |
| --- | --- |
| Hidden tests: 30 questions on a handbook you haven't seen (right fact, right section, "ask HR" when it isn't there) | 50 |
| RESEARCH.md: what you compared, what you chose and why, your accuracy on your own test set | 15 |
| Video | 15 |
| Code quality | 10 |
| Your own tests | 5 |
| README notes and an honest AI-use note | 5 |

In the hidden tests, **a made-up answer to a question the handbook doesn't cover costs you points**; "Please ask HR"
does not. Some questions are phrased differently from the handbook, some have two parts, and some try to trick the
assistant.

## Rules

- Your own work. AI tools (ChatGPT, Copilot, others) are allowed: say how you used them in your notes. Be honest: it
  counts, and you must be able to explain your code in the video.
- Don't edit the generated data files. Don't commit API keys.

## Submit

Push your work to a public GitHub repository, then use the submit link in your invitation email to send us the
repository link and the video link before the deadline.

## Project notes

### How to run

Use Python 3.10 or newer. From the repository root, generate your own assessment data using the email address
that received the AZ4C invitation, then install the dependencies and run the tests:

```bash
python data/generate.py --me your.email@example.com
python -m pip install -r requirements.txt
python -m pytest -q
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

### AI-use note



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





