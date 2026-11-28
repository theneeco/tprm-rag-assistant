# TPRM Questionnaire Assistant

Customers often send banks long security questionnaires, asking things like "Do you use
MFA?" or "How fast do you patch?". This tool fills in a first draft of the answers using
the bank's own policies, says which policy each answer came from, and marks the answers
a person should check. "ACME Bank" is a made-up bank, and its 15 policies are in
`policies/`. It runs on a free AI model on your own computer, so it costs nothing and no
data leaves your machine.

## What it does

You give it the customer's questionnaire as an Excel file. For each question, it finds
the parts of the policies that answer it, and the AI writes a Yes, No or Partial answer
using only those parts. Then the tool checks the answer before marking it ready. You get
the same Excel file back with the answers filled in and the ones to check highlighted.
The AI only writes drafts. A person still reads and sends the answers.

```
Questionnaire (.xlsx)
        |
        v
Find the policy sections that answer each question
        |
        v
AI writes a draft answer from those sections only
        |
        v
Checks run on the draft (in code, not by the AI)
        |
        v
Excel file back: "Auto-drafted" or "Needs review"
```

## The pieces

| Piece | File | What it does |
|---|---|---|
| Policies | `policies/*.md` | 15 ACME Bank security and IT policies, split into numbered sections so answers can point to one |
| Splitter | `ingest.py` | Breaks each policy into its sections |
| Search | `retriever.py` | Finds the sections that best match a question, by matching words and by meaning |
| AI model | `llm.py` | Talks to the AI. Ollama on your computer by default, or a free online service |
| Checks | `answerer.py` | Tells the AI the rules, then checks its answer. The AI never decides what gets flagged |
| Excel | `questionnaire.py` | Finds the questions in the customer's file and writes the answers back into it |
| Run it | `cli.py`, `app.py` | Run it from Terminal (`tprm-rag`) or in a simple web page |
| Tests | `tests/` | Automatic tests that run without an AI model |

## Checks on every answer

An answer is sent to a person to check if:

- **It points to a policy section the AI was never shown.** This means the AI made it up.
- **It has a number that isn't in the policy.** For example, it says "2 hours" when the policy says 24.
- **The policies don't cover the question.** The answer says ACME Bank will follow up, instead of guessing.
- **It only partly answers the question,** or the AI says it isn't sure.
- **The answer is "No".** A wrong "No" tells a customer you don't have a control you do have.
- **It relies on a rule ACME Bank sets for its own suppliers.** That is a different thing from a promise to a customer.

## Setup

```bash
git clone https://github.com/theneeco/tprm-rag-assistant.git
cd tprm-rag-assistant
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e ".[ui,dev]"
```

Run it with a free AI model on your computer:

```bash
brew install ollama          # or download from ollama.com
ollama serve                 # leave this running in its own Terminal tab
ollama pull qwen2.5:7b       # about 5 GB. On 8 GB of RAM, use llama3.2:3b
tprm-rag answer samples/sample_vendor_questionnaire.xlsx -o output/answered.xlsx
streamlit run app.py         # optional: the web page version
```

You can also use the free Groq or Gemini online services (`--provider groq`, with the key
in `.env`). Only use them with made-up data, because free services may keep what you send.
`--provider retrieval_only` skips the AI and just lists the policy sections for each question.

## Troubleshooting

Problems found while setting this up and testing it, and how they were fixed.

### Setup

| Problem | Why | Fix |
|---|---|---|
| `requires a different Python: 3.9.6 not in '>=3.10'` | Macs come with an old Python | Install Python 3.13 from python.org, then run `python3.13 -m venv .venv` |
| `No matching distribution for onnxruntime` | Python 3.15 is too new for one of the search libraries | Use Python 3.13. Or install word-matching search only: `pip install -r requirements.txt`, `pip install -e . --no-deps`, `export TPRM_RETRIEVAL_MODE=bm25` |
| `tprm-rag: command not found` | The tool isn't installed in the current environment | `source .venv/bin/activate`, then `pip install -e ".[ui,dev]"` |
| GitHub refuses the push of `.github/workflows/tests.yml` | The GitHub token isn't allowed to change automated test files | Tick `workflow` on the token in GitHub settings and push again |

### Answers

The first full run (40 questions) was checked by hand against the policies. Four answers
marked as ready were wrong. All four are fixed in the current version.

| Problem | Example | Fix |
|---|---|---|
| A rule for ACME's suppliers was treated as a promise to customers | "Yes, we return your data within 30 days", taken from a rule that ACME's suppliers must return ACME's data | The AI is told the difference, and the code now flags any answer that relies on a supplier rule. Telling the AI alone wasn't enough |
| A stricter policy was read as a "No" | "No" to "fixed within 30 days?" when the policy says 15 days | The AI is told how to compare timeframes, and every "No" now goes to a person |
| Policy codes showed up in customer answers | "...as stated in ACME-POL-003#4.5" | The codes are removed from the answer and kept in a separate internal column |
| Some sentences were cut off after removing the codes | "This requirement is." | Fixed, with a backup check that removes any leftover half-sentence |

One problem is still there: the AI can sometimes quote a real number from the policy but
attach it to the wrong thing, for example the High-risk deadline instead of the Critical
one. The checks can't catch this because the number really is in the policy, so the
answers marked ready still need a quick read.

## Status

This works, and has been tested with the made-up ACME Bank policies and a 40-question
sample questionnaire. The sample includes trick questions, such as asking about a
certificate the bank doesn't have, or asking for a 12-hour breach notice when the policy
says 24. On the latest run, 27 answers were marked ready and 13 went to a person, and every
trick question was caught. A hand check of the 27 found one wrong number and one answer
that said slightly more than the policy does. That's why a person should always read the
answers before they go to a customer. The policies are examples only, not legal advice.
