# Nudi — AI digital employee platform

Nudi is a portfolio project for giving small businesses configurable digital employees. The first employee is a clinic receptionist that answers questions from business-approved documents, supports Kannada and English prompts, and hands off when its knowledge base cannot support an answer.

## Run the local prototype

Requirements: Python 3.11+, Docker Compose, and an OpenAI API key. Model and embedding calls incur provider charges.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
```

Add your OpenAI key to `.env`, start PostgreSQL, and wait until its health status is `healthy`:

```bash
docker compose up -d postgres
docker compose ps
```

Start the API from the project root. On startup, SQLAlchemy creates the local prototype schema if it is missing:

```bash
uvicorn app.main:app --app-dir backend --reload
```

Open [http://127.0.0.1:8000/demo](http://127.0.0.1:8000/demo). Upload `backend/sample_data/clinic_faq.md`, analyze it, then try supported and unsupported questions. The API schema is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## AI workflow

1. **Document analysis:** FastAPI accepts PDF, DOCX, TXT, and Markdown files. The parser extracts text, and a LangChain chat model drafts a summary, business facts, suggested FAQs, and review notes. A person should review extracted facts before treating them as authoritative. Scanned PDFs currently need OCR before upload.
2. **PostgreSQL persistence:** SQLAlchemy stores businesses, employee profiles, extracted document text, conversations, appointment requests, handoffs, and feedback in PostgreSQL. Uploaded source files are parsed in memory; the extracted text is stored in the database.
3. **RAG ingestion:** `RecursiveCharacterTextSplitter` creates overlapping chunks; `OpenAIEmbeddings` embeds them; tenant-scoped Chroma stores the vectors locally under `backend/data/`.
4. **LangGraph receptionist:** the graph checks a short-lived tenant-and-employee-scoped exact-question response cache, retrieves relevant document chunks, then drafts a grounded response. Low-confidence or missing information routes to a staff handoff. The response includes source filenames and an inspectable graph trace. Uploading new business knowledge invalidates that tenant's cached answers.
5. **Multilingual behavior:** the prompt asks the model to reply in the language used by the customer, including Kannada. This needs evaluation by Kannada speakers; the prototype does not include Kannada speech recognition or text-to-speech yet.
6. **Human-in-the-loop operations:** unsupported questions create a handoff for staff review. Appointment requests are saved as `pending_review`; staff can confirm or decline them in the workbench. A request is never represented as a confirmed booking before staff review.
7. **Feedback and metrics:** customers can rate an answer, and the workbench reports conversation count, open handoffs, appointment requests awaiting review, and the helpful-answer rate. Conversations also retain source and graph-trace metadata for debugging.

The retrieval workflow is **RAG** (retrieval augmented generation). It also caches repeated exact-question responses for a short time. That cache is a performance feature; this project does not currently implement a separate Cache-Augmented Generation (CAG) context-loading strategy, so only claim RAG on a resume.

## Current scope and limits

This is a local portfolio prototype, not a production multi-tenant service. PostgreSQL runs locally in Docker, and Chroma vectors stay in local files. The schema is created with SQLAlchemy `create_all`; there are no versioned migrations yet. The app has no user authentication, business-owner authorization, durable audit retention policy, phone/WhatsApp integration, or OCR. Tenant IDs are demo identifiers, not access controls. Do not upload real patient records or sensitive customer data. The receptionist must not diagnose, interpret test results, or decide emergencies.

## Resume wording after you run and understand the project

**Nudi — Multilingual AI Digital Employee Platform**

- Built a small-business receptionist prototype with a document ingestion and analysis workflow using FastAPI, LangChain, and LangGraph.
- Added PostgreSQL persistence with SQLAlchemy for businesses, employee profiles, extracted documents, conversations, appointment requests, handoffs, and customer feedback.
- Implemented tenant-scoped RAG with document chunking, OpenAI embeddings, Chroma vector search, source references, and fallback escalation for unsupported questions.
- Added PDF/DOCX/TXT/Markdown extraction and LLM-generated document summaries, business facts, and draft FAQs for human review.
- Built staff review queues for human handoff and appointment requests; appointment requests remain pending until staff confirmation.
- Added response-level graph traces, customer feedback capture, and lightweight operational metrics to support debugging and iteration.
- Designed a Kannada/English answer flow and a short-lived response cache invalidated when the business knowledge base changes.

Keep the wording aligned with what you have personally run, inspected, and can explain. For a stronger resume, add measured retrieval quality, latency, cache hit rate, and a documented Kannada evaluation set after you evaluate them.

## Interview discussion points

- **Why LangGraph?** The receptionist has explicit stages and a conditional cache branch. It is easy to inspect why a turn used cached output, retrieved context, generated an answer, or asked staff to follow up.
- **How is RAG grounded?** Business documents are split into overlapping chunks, embedded into a tenant-specific Chroma collection, and retrieved by similarity. The prompt receives those chunks and the UI displays source filenames. A relevance threshold routes weak matches to staff rather than asking the model to guess.
- **How is the human kept in control?** The AI can collect an appointment preference, but stores it as `pending_review`. Only the staff queue can confirm or decline it. Unsupported questions create a handoff ticket.
- **How would you measure it?** The demo collects helpful/not-helpful ratings and exposes counts for chats, open handoffs, pending requests, and helpful feedback. Next, build a reviewed question set and measure retrieval recall, grounded-answer rate, and handoff precision.
- **What would you change before production?** Add Alembic migrations, authentication and tenant authorization, role-based staff actions, an append-only audit trail, and retention rules. Current tenant-scoped database queries and Chroma collections are organizational boundaries in the demo, not security controls.

Suggested manual walkthrough: upload the sample clinic FAQ; ask for hours and inspect the source and trace; ask for information absent from the FAQ and show the staff handoff; submit an appointment request and confirm it from the staff queue; rate an answer and show the feedback metric.

## Next milestones

- Add versioned Alembic migrations and enforce authentication and tenant authorization.
- Add append-only staff decision history, role-based access, and a retention policy for operational records.
- Create a reviewed evaluation set and track retrieval recall, grounded-answer rate, and handoff precision before changing prompts or thresholds.
- Evaluate retrieval against a small set of expected questions, tune chunk size and relevance thresholds, and record source-grounding results.
- Add Kannada speech input/output and then phone-call routing with explicit human transfer.
