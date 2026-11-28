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

## Status

This is a working tool, tested against the fictional ACME Bank policies and a 40-question
sample questionnaire with planted traps (a certification the bank does not hold, a 12-hour
breach notice when the policy says 24, cyber insurance, offshoring). On a local run with
`qwen2.5:7b` and keyword search, 27 answers were auto-drafted and 13 sent for review, and
every trap was flagged. Checking each answer by hand against the policy text found one
auto-drafted answer with a misquoted timeframe and one slight overstatement, which is why
every answer still needs a human review before it goes to a customer.

The first run found three answers that read rules ACME Bank sets for its own vendors as
promises to its customers. That is now caught by code, not left to the prompt. The policies
are demonstration material, not legal or regulatory advice.
