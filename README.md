# TPRM Questionnaire Assistant

**A retrieval-augmented generation (RAG) tool that drafts answers to third-party risk management (TPRM) security questionnaires from an organisation's own policy suite, with a policy citation on every answer and review flags wherever a human needs to check it.**

Built as a GRC automation portfolio project for **ACME Bank**, a fictional US bank. The repo includes a 15-policy information security and IT policy suite written for this project.

**Zero cost to run.** The default setup uses a free local model through [Ollama](https://ollama.com), so no API key, no paid service and no data leaves your machine. Free hosted tiers (Groq, Google Gemini) are optional extras.

---

## The problem

In-house GRC teams receive a steady flow of vendor security questionnaires from customers and partners: SIG-style spreadsheets, bespoke Excel files, and dozens of near-identical "Do you enforce MFA?" questions worded slightly differently each time. Answering them means searching the policy library, copying the right wording, and making sure the answer doesn't promise more than the policy actually says.

This tool does the first draft:

1. You upload the customer's Excel questionnaire.
2. For each question it retrieves the most relevant **policy sections**.
3. An LLM drafts a **Yes / No / Partial** answer and a customer-ready explanation, **grounded only in those sections**.
4. Guardrails check the draft and flag anything that needs a human. It's flagged if the citations aren't real, if it uses figures that aren't in the policy, if confidence is low, if the answer is only partial, or if the topic isn't covered.
5. You get the same questionnaire back with the answers filled in, plus internal columns for policy references, confidence and review status.

> The goal is not to remove the reviewer. It's to turn a 4-hour questionnaire into a 30-minute review of the flagged rows.

## Architecture

```mermaid
flowchart LR
    subgraph Local["Runs locally"]
        P[15 Markdown policies] --> C[Section-level chunker]
        C --> E[Local embeddings<br/>bge-small via sentence-transformers]
        C --> B[BM25 keyword index]
        E --> V[(Chroma vector store)]
        Q[Questionnaire .xlsx] --> X[Header and column detection]
        X --> R{Hybrid retrieval<br/>dense + BM25, RRF fusion}
        V --> R
        B --> R
        G[Guardrails<br/>citation check · figure check<br/>confidence · coverage] --> W[Answered .xlsx<br/>+ Run Summary sheet]
    end
    R -->|question + top-k policy excerpts| L[LLM<br/>Ollama local model by default<br/>or a free hosted tier]
    L -->|structured JSON: answer, explanation,<br/>citations, confidence| G
```

| Component | Choice | Why |
|---|---|---|
| Chunking | One chunk per policy section (e.g. `ACME-POL-003 §4.5 Multi-Factor Authentication`) | Every answer can cite an exact section, which is what a reviewer or auditor wants to see |
| Retrieval | Hybrid: dense embeddings plus BM25, merged with reciprocal rank fusion | Questionnaires mix exact terms ("TLS 1.2", "SOC 2", "RTO") with paraphrases ("how fast do you cut off leavers?"). BM25 catches the first, embeddings the second |
| Embeddings | `BAAI/bge-small-en-v1.5`, run locally | Policy text is never sent to an embedding API |
| Generation | Any Ollama model (default `qwen2.5:7b`), or Groq / Gemini free tiers, or LM Studio / any OpenAI-compatible endpoint | Free. Local by default, so the whole pipeline can run air-gapped, which suits high-sensitivity GRC data |
| Output | JSON-schema constrained output (Ollama) or JSON mode (OpenAI-compatible APIs) | Structured answers, validated and normalised before the guardrails run |

## Guardrails

LLMs are confident by default. In GRC, a confidently wrong "Yes" on a customer questionnaire becomes a contractual misrepresentation. So every draft goes through checks before it is marked **Auto-drafted**:

| Check | What it catches |
|---|---|
| **Citation validation** | The model cites a policy section that wasn't retrieved (a hallucinated reference). The citation is dropped and the answer is flagged |
| **Figure verification** | Any number in the explanation (days, hours, key lengths, TLS versions) that doesn't appear in the cited policy text. This catches invented SLAs such as "access revoked within 2 hours" when the policy says 24 |
| **Coverage** | "Insufficient information" answers (the policy doesn't address the question) are always flagged, and the explanation is a holding response rather than a guess |
| **Stricter-than-policy requests** | The prompt tells the model to answer **No** when a customer asks for more than the policy commits to (e.g. "notify within 12 hours" when the policy says 24) |
| **Partial answers** | Multi-part questions only partly covered by policy are flagged |
| **Confidence threshold** | Anything below the configurable threshold (default 0.70) is flagged |

Flagged rows are highlighted amber in the output workbook, with the reasons in the *Reviewer Notes* column.

## Quickstart

Everything below is free.

```bash
git clone https://github.com/<you>/tprm-rag-assistant.git
cd tprm-rag-assistant
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[ui,dev]"
```

The first run downloads the local embedding model (~130 MB) and builds the index in `.index/`.

### Option A (default): fully local with Ollama, no key needed

1. Install Ollama from [ollama.com](https://ollama.com) (free, available for macOS, Windows and Linux).
2. Pull a model. `qwen2.5:7b` (~5 GB) is good at structured output and runs on a laptop with 16 GB RAM. On 8 GB RAM, use `llama3.2:3b` instead (faster, a little less accurate).

```bash
ollama pull qwen2.5:7b
tprm-rag answer samples/sample_vendor_questionnaire.xlsx -o output/answered.xlsx
```

A 40-question questionnaire takes roughly 5–20 minutes on a laptop CPU, faster with a GPU or Apple Silicon.

### Option B: free hosted tier (faster, for non-sensitive data)

Groq and Google Gemini both offer free API tiers with no credit card. When you hit the free limit, the request is rate-limited rather than charged, and the tool waits and retries automatically.

```bash
cp .env.example .env     # add GROQ_API_KEY (console.groq.com/keys) or GEMINI_API_KEY (aistudio.google.com/apikey)
tprm-rag answer samples/sample_vendor_questionnaire.xlsx --provider groq
```

Free tiers may use your inputs to improve their models, so use them only with non-sensitive data like the fictional ACME Bank policies, never with a real organisation's policies or customer questionnaires.

### Option C: no LLM

```bash
tprm-rag answer samples/sample_vendor_questionnaire.xlsx --provider retrieval_only
```

This fills in the policy references for each question so a human can answer from them. It's useful as a policy-lookup tool, or where no LLM use is approved.

### Web UI

```bash
streamlit run app.py
```

The web UI lets you upload a questionnaire, watch progress, filter to the rows that need review, download the answered workbook, ask one-off questions with the retrieved sections shown, and browse the policy library.

### Free hosted demo for a portfolio site

[Streamlit Community Cloud](https://streamlit.io/cloud) hosts public Streamlit apps from GitHub for free:

1. Push this repo to GitHub.
2. On share.streamlit.io, create an app pointing to `app.py`. It installs the lightweight `requirements.txt` (BM25 retrieval, no PyTorch).
3. In the app's **Secrets**, paste the contents of `.streamlit/secrets.toml.example` with your free Groq key.
4. Link the app URL from your website.

## CLI reference

```bash
tprm-rag index                                   # rebuild the index (runs automatically when policies change)
tprm-rag ask "Do you encrypt data at rest?" --show-context
tprm-rag answer in.xlsx -o out.xlsx [--sheet "Security"] [--question-column "Control Question"]
tprm-rag answer in.xlsx --provider groq --model <model-name>   # providers: ollama | groq | gemini | lmstudio | retrieval_only
tprm-rag eval                                    # retrieval accuracy on samples/retrieval_eval.yaml
```

## Questionnaire format

The tool works with ordinary customer spreadsheets and doesn't need a template:

- The **header row** is found automatically, even below a title block.
- The **question column** is matched by name (`Question`, `Control Question`, `Requirement`, ...). If it isn't found, pass `--question-column`.
- If the questionnaire already has **Response** and **Comments** columns, answers go there, so the file can be returned in the customer's own format.
- Reviewer-only columns are added to the right and marked **(internal)**: *Policy Reference*, *Confidence*, *Review Status*, *Reviewer Notes*. Delete them before sending the file back.
- A **Run Summary** sheet records the model, retrieval mode, counts and the review disclaimer.

## Evaluation

`samples/retrieval_eval.yaml` holds 35 questionnaire-style questions, each mapped to the policy section(s) that should be retrieved for it. Results:

| Retrieval mode | Hit@1 | Hit@6 | MRR |
|---|---|---|---|
| BM25 only | 66% | 100% | 0.79 |
| Hybrid (BM25 + bge-small) | run `tprm-rag eval` | | |

Hit@6 is the number that matters most, because the LLM sees the top 6 sections. Run `tprm-rag eval` after editing policies to check you haven't broken retrieval.

The test suite (`pytest`, 60 tests) runs offline using a fake LLM. It covers chunking, retrieval for every eval question, each guardrail, Excel layout detection and writing, provider request shapes, and free-tier rate-limit retries.

## Using your own policies

1. Replace the files in `policies/` with your own Markdown policies.
2. Keep the YAML front matter (`policy_id`, `title`, `version`).
3. Use numbered `##` and `###` headings (e.g. `### 4.5 Multi-Factor Authentication`). The section number becomes the citation.
4. Run `tprm-rag index`, then `tprm-rag eval` with your own eval questions.

Policies in Word or PDF can be converted with `pandoc policy.docx -t gfm -o policy.md`, then lightly cleaned up.

## Security and privacy considerations

This tool processes your organisation's internal policies, and possibly customer questionnaires that carry the customer's name and requirements. Points I designed for, and points to check before using it on real data:

- **Local by default:** with the default Ollama provider, nothing leaves the machine: policies, embeddings, the index, the questionnaire and the model all stay local. That makes the tool usable with real internal policies.
- **Hosted free tiers:** with Groq or Gemini, only the question text and the top-k retrieved policy excerpts are sent. Free tiers may retain or train on inputs, so they are for demo data only. ACME Bank's own AUP (§4.10) would forbid sending Confidential data to unapproved AI tools, and the same applies to a real deployment.
- **Secrets:** free API keys are read from `.env` or Streamlit secrets, and both are git-ignored.
- **Human in the loop:** every output is a draft. The Run Summary sheet and the README say so, and the workflow is built around reviewing flagged rows.
- **Policy ≠ evidence:** a policy statement describes intended control design, not operating effectiveness. Where customers ask for evidence (SOC 2 reports, pen test letters), the reviewer note prompts you to attach it.

## Limitations and roadmap

- Answers are only as good as the policies. Gaps in the policy suite show up as "Insufficient information" by design.
- Excel only for now. Planned: Word and PDF questionnaire parsing, and SIG Lite and CAIQ templates.
- **Answer library:** store reviewer-approved answers and reuse them for near-duplicate questions before calling the LLM.
- **Evidence mapping:** link each policy section to its evidence artefacts (SOC 2 report, pen test summary) and attach them automatically.
- Reviewer workflow in the UI (approve or edit a row, then export the clean customer version).

## Project structure

```
├── policies/                 15 ACME Bank policies (Markdown, front matter + numbered sections)
├── src/tprm_rag/
│   ├── ingest.py             policy parsing and section-level chunking
│   ├── retriever.py          hybrid BM25 + Chroma retrieval with RRF
│   ├── llm.py                Ollama and OpenAI-compatible (Groq, Gemini, LM Studio) providers
│   ├── answerer.py           prompt, guardrails, review flags
│   ├── questionnaire.py      Excel layout detection, read and write
│   ├── pipeline.py           high-level API
│   └── cli.py                tprm-rag command
├── app.py                    Streamlit UI
├── samples/                  sample questionnaire (40 Qs) and retrieval eval set
├── scripts/                  sample questionnaire generator
├── tests/                    pytest suite (offline)
├── config.yaml               provider, model, retrieval and review settings
└── requirements.txt          lightweight deps for the free Streamlit Cloud demo
```

## Policy suite

| ID | Policy |
|---|---|
| ACME-POL-001 | Information Security Policy |
| ACME-POL-002 | Acceptable Use Policy |
| ACME-POL-003 | Identity and Access Management Policy |
| ACME-POL-004 | Cryptography and Encryption Policy |
| ACME-POL-005 | Security Incident Response Policy |
| ACME-POL-006 | Business Continuity and Disaster Recovery Policy |
| ACME-POL-007 | Third-Party Risk Management Policy |
| ACME-POL-008 | Data Classification and Handling Policy |
| ACME-POL-009 | Records Retention and Secure Disposal Policy |
| ACME-POL-010 | Privacy and Data Protection Policy |
| ACME-POL-011 | Change and Configuration Management Policy |
| ACME-POL-012 | Vulnerability and Patch Management Policy |
| ACME-POL-013 | Security Logging and Monitoring Policy |
| ACME-POL-014 | Physical and Environmental Security Policy |
| ACME-POL-015 | Personnel Security and Security Awareness Policy |

The policies reference NIST CSF 2.0, ISO/IEC 27001:2022, the GLBA Safeguards Rule, FFIEC guidance, NYDFS 23 NYCRR 500, PCI DSS v4.0, CCPA/CPRA and GDPR.

## Disclaimer

ACME Bank is fictional. The policies were written for demonstration, are not legal or regulatory advice, and should not be adopted without review by qualified professionals. AI-drafted questionnaire answers must be reviewed by an accountable person before they are sent to a third party.

## License

MIT
