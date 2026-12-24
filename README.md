# S.A.L. — Sit and Learn

S.A.L. (Sit and Learn) is a document-grounded learning avatar prototype for exploring **learning technologies, fullstack development, UI/UX, and LLM-backed knowledge retrieval**. The project is designed to be understandable, testable, and extensible rather than a black-box chatbot.

## What you can demo

- Ask a question about the bundled machine-learning notes or your own documents.
- Inspect the numbered source passages behind an answer.
- Upload TXT/Markdown or paste notes; the Python backend additionally extracts text from PDFs.
- Interact with an animated CSS avatar, optionally using browser text-to-speech or microphone transcription.
- Take curated sample quizzes or automatically constructed fill-in-the-blank quizzes from your own notes.
- Track real activity, accuracy and completed quizzes, and export xAPI-style learning records.
- Run an optional real LLM using a **server-side** OpenAI-compatible endpoint.

**Two modes:** the static browser demo uses extractive retrieval and quotes the relevant text. It makes no language-model call. A locally running backend without a model is also extractive. With a configured LLM, S.A.L. retrieves ranked sources and sends those passages to the model for response generation. The hosted demo does not include credentials or a deployed Python server.

## Quick start (no model or keys needed)

Requirements: Python 3.10+ and optionally Node.js 20+ for JavaScript tests.

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Open **http://127.0.0.1:8000** in your browser. The single process serves the UI and API on the same origin. API documentation: **http://127.0.0.1:8000/docs**.

Alternatively, run a standalone front-end using `python -m http.server 8080 --directory dist`. This does not support PDF extraction or LLM generation.

### Connect a real local LLM (Ollama)

Install Ollama separately and download a model suited to your hardware:

```bash
ollama pull llama3.2
ollama serve
```

If Ollama is already running, skip `ollama serve`. In another terminal, with the Python virtual environment active, set the server-side model configuration:

```bash
export LLM_BASE_URL=http://127.0.0.1:11434/v1
export LLM_MODEL=llama3.2
uvicorn backend.main:app --reload
```

For Windows PowerShell, use `$env:LLM_BASE_URL="http://127.0.0.1:11434/v1"` and `$env:LLM_MODEL="llama3.2"` before running Uvicorn.

For a compatible hosted inference API, use its base URL (usually ending in /v1), configured model name, and a server-side `LLM_API_KEY` environment variable. Never commit your credentials. `.env.example` documents the variables; they must be exported or loaded explicitly (for example via shell/IDE configuration).

The health endpoint indicates that model variables are configured, not that the provider has successfully answered. Confirm a real response by asking about supervised learning. The backend deliberately reports a model error rather than silently presenting an extractive answer as AI-generated. Without any matching sources, it abstains without sending the question to the model.

## Architecture

```mermaid
flowchart LR
    A["Learning materials (TXT / Markdown / PDF)"] --> B["Chunk text"]
    B --> C["Browser-local document store"]
    Q["Question"] --> R["Lexical retrieval / BM25"]
    C --> R
    R --> S["Ranked source passages"]
    S --> D["Extractive demo"]
    S --> L["Optional LLM API via FastAPI"]
    D --> U["Answer + inspectable sources"]
    L --> U
    U --> V["Animated avatar / browser speech"]
    U --> X["Study actions"]
    Y["Quiz actions"] --> X
    X --> Z["Progress + xAPI JSON export"]
```

| Layer | Implementation |
|---|---|
| Frontend | Standards-based HTML, CSS and JavaScript ES modules, responsive design |
| Backend | FastAPI, Pydantic validation, HTTPX |
| Document processing | Paragraph/chunk segmentation, pypdf text extraction |
| Retrieval | Browser-side TF/IDF-like lexical ranking; server-side BM25-style ranking |
| Generation | Optional OpenAI-compatible chat-completions adapter |
| Avatar | Original CSS character, animated idle, thinking and speaking states |
| Voice | Browser Speech Synthesis / Speech Recognition when supported |
| State | Browser localStorage, no accounts or shared database |
| Learning analytics | Actual local events, xAPI-compatible statement examples |

We intentionally chose a minimal dependency-free frontend for a first portfolio project. A React/TypeScript rewrite is a reasonable next step, not a feature already implemented.

## API

| Method | Route | Description |
|---|---|---|
| GET | /api/health | Server status and model configuration flag |
| POST | /api/chat | Validate documents/question, retrieve evidence, produce extractive or LLM response |
| POST | /api/extract | Read text from a base64-encoded PDF (5 MB, 100 pages) |
| GET | /docs | Interactive OpenAPI documentation |

For a separate frontend origin, set `SAL_ALLOWED_ORIGINS` to a comma-separated list of exact trusted origins and enter the backend URL in the UI settings. HTTPS browser restrictions may prevent a hosted origin from connecting to an HTTP localhost service; running the full project locally avoids that problem.

## Tests and evaluation

```bash
npm test
python -m unittest discover -s tests -v
node evaluation/evaluate.js
```

JavaScript tests cover ranking, source references, chunking, abstention and quiz generation. Python tests cover search, HTTP validation, demo mode, mocked model integration, errors and static serving. The real LLM has not been tested without a configured model provider.

The evaluation script uses 20 curated sample queries and checks top-1 retrieval and abstention. This is a small, illustrative benchmark, not a measure of answer correctness or a representative research dataset. Use the evaluation set to manually compare responses with and without RAG; review claims, citation support, latency, and unsupported answers.

## Learning standards

xAPI (Experience API) describes learning activities with statements such as actor, verb, object, timestamp and optional result. S.A.L. exports local events into example xAPI statements. The export uses standard answered/completed verb IRIs and custom demo IRIs for imported/asked. It is not a certified xAPI implementation, does not implement statement validation or the LRS REST API, and does not send records anywhere until you explicitly integrate an LRS.

Specification: https://github.com/adlnet/xAPI-Spec

## Privacy, safety and limitations

- Chat transcripts, documents, settings and activity are stored in the user's browser. Reset them under Settings.
- When a backend is connected, chat requests send the materials and recent conversation to the specified backend. If configured with a remote model provider, relevant retrieved passages and recent conversation are forwarded to that provider. Avoid confidential material.
- Browser speech recognition may send audio to the browser provider's service; it requires permission and confirmation.
- PDF import extracts text only. Scans, handwriting, images and complex structures may require OCR or better parsing.
- Lexical retrieval can miss paraphrases or retrieve a misleading passage. The sample exercise is English-focused. LLM outputs can hallucinate; valid citation numbers do not establish factual citation support.
- Uploaded-note quizzes are cloze exercises, not pedagogically validated assessment items.
- The prototype is single-user. Add authentication, authorization, a persistent database, rate limits, secure production file parsing, request size limits at the gateway, accessibility audits and a comprehensive evaluation before production use.
- The app does not train a model, provide true lip synchronization, implement an enterprise learning platform or guarantee accuracy.

