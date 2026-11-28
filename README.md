# TPRM Questionnaire Assistant

A retrieval tool that drafts answers to third-party risk (TPRM) security questionnaires
from an organisation's own policies. Every answer cites the policy section it came from,
and anything a human should check is flagged. "ACME Bank" is a fictional US bank, and its
15 policies are in `policies/`. The default setup uses a free local model through Ollama,
so there is no API key, no cost, and nothing leaves your machine.

## What it does

A customer sends a security questionnaire in Excel. For each question the tool finds the
relevant policy sections, asks a model to draft a Yes / No / Partial answer from those
sections only, and checks the draft before it is marked as ready. The reviewer gets the
same workbook back with the answers filled in and the doubtful rows highlighted. The model
only drafts. A named person still reviews and sends the answers.

```
Questionnaire (.xlsx)
        |
        v
Find the top policy sections (keyword + meaning search)
        |
        v
Model drafts answer from those sections only
        |
        v
Guardrails check the draft (code, not the model)
        |
        v
Answered workbook: Auto-drafted / Needs review
```

## The pieces

| Piece | File | What it is |
|---|---|---|
| Policy suite | `policies/*.md` | 15 ACME Bank infosec and IT policies with numbered sections, so every answer can cite one |
| Chunking | `ingest.py` | Splits each policy into one chunk per section |
| Retrieval | `retriever.py` | BM25 keyword search plus local embeddings, merged. Falls back to keywords only if embeddings are unavailable |
| Model | `llm.py` | Ollama by default. Free Groq and Gemini tiers, LM Studio, or no model at all (`retrieval_only`) |
| Guardrails | `answerer.py` | Prompt and the checks below. The model never decides what is flagged |
| Excel | `questionnaire.py` | Finds the question column, writes answers into the customer's own file, adds a Run Summary sheet |
| Runner | `cli.py`, `app.py` | `tprm-rag` command line and a Streamlit web UI |
| Tests | `tests/` | Offline suite using a stand-in model, so no model is needed to run it |

## Guardrails

- **Citations must be real.** A section the model cites but was never shown is dropped and the row is flagged.
- **Numbers must come from the policy.** Any figure in the answer (hours, days, TLS version) that is not in the cited text is flagged, which catches an invented "2 hour" SLA when the policy says 24.
- **No guessing.** If the policies do not cover a question, the answer is "Insufficient information" with a holding response.
- **Partial and low confidence.** Multi-part questions only partly covered, or confidence under 0.70, go to a reviewer.

## Setup

```bash
git clone https://github.com/theneeco/tprm-rag-assistant.git
cd tprm-rag-assistant
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[ui,dev]"
```

Run it with a free local model:

```bash
brew install ollama          # or download from ollama.com
ollama serve                 # leave running in its own Terminal tab
ollama pull qwen2.5:7b       # ~5 GB. Use llama3.2:3b on 8 GB RAM
tprm-rag answer samples/sample_vendor_questionnaire.xlsx -o output/answered.xlsx
streamlit run app.py         # optional web UI
```

`--provider groq` or `--provider gemini` use free hosted tiers (add the key to `.env`).
Use them with fictional data only, since free tiers may keep inputs.
`--provider retrieval_only` skips the model and just fills in the policy references.

## Troubleshooting

Issues found while setting this up and testing it, and how the current version handles them.

### Setup

| Issue | Cause | Fix |
|---|---|---|
| `requires a different Python: 3.9.6 not in '>=3.10'` | macOS ships Python 3.9 | Install Python 3.13 from python.org and create the `.venv` with `python3.13 -m venv .venv` |
| `No matching distribution for onnxruntime` | Python 3.15 is too new for the embedding libraries | Use Python 3.13, or install keyword search only: `pip install -r requirements.txt`, `pip install -e . --no-deps`, `export TPRM_RETRIEVAL_MODE=bm25` |
| `tprm-rag: command not found` | Package not installed in the active environment | `source .venv/bin/activate` then `pip install -e ".[ui,dev]"` |
| Push rejected for `.github/workflows/tests.yml` | GitHub token lacks the `workflow` scope | Tick `workflow` on the token in GitHub settings and push again |

### Answer quality

The first full run (`qwen2.5:7b`, 40 questions) was checked by hand against the policy text.
Four auto-drafted answers were wrong, and the fixes are in the current version.

| Issue | Example | Fix |
|---|---|---|
| Rules ACME Bank sets for its own vendors read as promises to customers | "Yes, we return your data within 30 days", taken from the clause requiring ACME's vendors to return ACME's data | Prompt rule, plus a code check that flags any answer citing a vendor-obligation clause. The prompt alone did not stop the 7B model |
| A stricter policy read as a failure | "No" to "critical vulnerabilities within 30 days" when policy says 15 | Prompt rule on comparing timeframes, plus every "No" now goes to a reviewer |
| Internal ids in customer-facing comments | "...as stated in ACME-POL-003#4.5" | Ids are stripped from the Comments column and kept in the internal Policy Reference column |
| Sentences cut short after id removal | "This requirement is." | Wider patterns, plus a safety net that drops any fragment left behind |

Known limit: the model can still attach a correct figure to the wrong condition (for example,
quoting the High timeframe for Critical). The figure check cannot catch this because both
numbers are in the policy, so auto-drafted answers still need a skim.

## Status

This is a working tool, tested against the fictional ACME Bank policies and a 40-question
sample questionnaire with planted traps (a certification the bank does not hold, a 12-hour
breach notice when the policy says 24, cyber insurance, offshoring). On a local run with
`qwen2.5:7b` and keyword search, 27 answers were auto-drafted and 13 sent for review, and
every trap was flagged. A hand check found one auto-drafted answer with a misquoted
timeframe and one slight overstatement, which is why every answer still needs a human
review before it goes to a customer. The policies are demonstration material, not legal
or regulatory advice.
