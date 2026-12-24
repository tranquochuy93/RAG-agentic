# RAG-agentic

A shared service where each organization's users ask questions about that organization's own documents and get answers with citations. `CONTEXT.md` is the glossary; use its terms. `README.md` still describes the first scaffold.

## Status (2026-12-24)

- The code is the first scaffold only: Elasticsearch container files, `api/app/store.py` on Haystack's Elasticsearch store, and `/health`. All of it predates the decisions below and is replaced in milestone 0.
- Nothing has been started in Docker. There are no commits. Every file is untracked.
- A grilling session on the build plan finished on 2026-12-24. Its answers are under "Decisions".
- The build plan below waits for Huy's approval. Nothing in it has been started.

## Decisions

Where Huy chose something other than the recommended option, the line says so.

### Product and access

- RAG-agentic is a client product: one shared installation that serves many organizations.
- Each user belongs to exactly one organization and is an admin or a member. Admins manage datasets, documents, users and access grants. Members only ask questions on the datasets granted to them.
- Access grants are per member, plus an "all members" switch on a dataset. No groups in the first version. Search filters by dataset IDs, so groups can be added later without touching the index.
- Login is email and password, built in FastAPI: invite link, hashed password, JWT with a refresh token.
- Invite and reset links are shown to the admin (or to the operator for a first admin) to copy. If SMTP settings are present in the environment, the service also sends the email. RAGFlow treats SMTP the same way.
- Limits are set by the operator and are the same for every organization at the start: number of documents, file size, ingestion jobs at a time, questions per minute per user or per service key. The operator can raise them for one organization. Usage is counted per organization from day one. No plans or tiers.
- Offboarding: the operator disables an organization, its users cannot log in, and after 30 days everything is deleted (chunks, files, records, conversations, provider key, service keys, traces). Backups expire on their own schedule.

### Models and keys

- No RAG framework: no Haystack, LangChain, LangGraph or LlamaIndex. We write the flow ourselves, with the same stages as RAGFlow, because Huy wants to own and understand each step.
- The OpenAI API runs both models, through our own `Embedder` and `ChatModel` interfaces over the `openai` SDK.
- The operator fixes one embedding model for the whole service: `text-embedding-3-large` shortened to 1,024 dimensions. Changing it means a new collection and embedding every chunk again. Huy picked it over `text-embedding-3-small` at 1,536 dimensions because it scores higher on multi-language search (MIRACL average 54.9 against 44.0 at full size, OpenAI's own figures) and needs less memory. It costs an organization about $33 to embed 10,000 documents, against about $5.
- Each organization's admin picks the answer model from a list the operator has tested. The list is filled from OpenAI's current model list at build time, not from memory.
- Each organization saves its own OpenAI key (the provider key) and pays OpenAI directly, for embedding, answers and vision OCR. There is no operator key to fall back on. Huy picked this over the recommended single operator key.

### Documents and ingestion

- Documents are uploaded files only. Adding a web page by URL comes later.
- Source types in the first version: TXT, Markdown, HTML, PDF with text, Word, Excel, PowerPoint, scanned PDFs and images. Huy chose all of them.
- Uploading a new version replaces the document: index the new chunks first, then remove the old ones. No version history. An identical file in the same dataset is refused.
- Chunking is automatic by file type: headings for Word and Markdown, rows with headers for Excel, one chunk per slide for PowerPoint, layout blocks for PDF. Admins choose nothing. RAGFlow lets a person pick a method per dataset; neither RAGFlow nor Haystack picks by file type.
- No model-written enrichment (keywords, questions, summaries, knowledge graph). Each chunk carries its document title and section heading. Decide by numbers once test questions exist.
- OCR: local OCR (RapidOCR inside Docling) reads every scanned page. Pages it is unsure about go to an OpenAI vision model on the organization's provider key. Huy picked this over "local OCR only". Measure local OCR on real Vietnamese scans first to set the "unsure" threshold.
- Ingestion runs as background jobs on RabbitMQ. Huy picked a message broker over the recommended PostgreSQL job table, then RabbitMQ over Kafka and NATS. One message per job, confirm on finish, retries, a dead-letter queue, and an outbox table in PostgreSQL so a document record and its message stay in step. RabbitMQ priorities do not give fairness between organizations, so that needs its own design (for example a queue or a concurrency cap per organization). Workers back off per organization when that organization's OpenAI rate limit is hit. The worker library is not chosen.
- Original files are kept, behind our own `FileStore` interface. An environment variable picks the adapter: MinIO, AWS S3 or Google Cloud Storage. One S3 adapter with a configurable endpoint covers MinIO and S3, and GCS has its own adapter. Huy asked for this adapter design and for MinIO first. Caveat: MinIO's free edition was archived in 2026, has had no official Docker images since October 2025 and has open CVEs, so think twice before using it for client documents in production.

### Search and answers

- Qdrant 1.20 or newer holds the dense vectors and the full-text indexes with BM25 scoring, and merges searches with RRF. It replaced Elasticsearch because it is lighter to run, Apache-2.0, and has built-in BM25. That BM25 is new (October 2026).
- All organizations share one Qdrant collection. Every search carries an organization ID and dataset ID filter, inside each prefetch, built in one place from the caller (a user or a service key). Isolation needs its own tests.
- The first version is tested and tuned on English and Vietnamese.
- Text index settings: `multilingual` tokenizer, lowercase, no stemming. Each chunk has two keyword indexes, one that keeps accents and one with accents removed. A question typed with accents searches the first, a question without accents searches the second. Reason: Vietnamese users often type without accents, and removing accents everywhere would make different words such as "ma", "má" and "mã" match each other.
- Agent pattern: tool-using RAG only, with no fixed-pipeline mode. One agent, one search tool, the first step must be a search, at most 5 steps. RAGFlow's agentic mode is the same pattern with many tools and a 120-step cap.
- "Not found" rule: RRF scores come from rank only, so the cutoff sits on the vector search alone (a low `score_threshold` on that prefetch, set from the test questions) and keyword matches are kept. If search returns nothing, the fixed "not found" reply is sent without calling the answer model. Code checks that every citation points to a returned chunk, and an answer without a valid citation is replaced by the fixed reply.
- No reranker. Once test questions exist, measure how often the right chunk is found but ranked too low. Reranking with the answer model (Haystack's `LLMRanker` idea) is the first candidate, since it needs no second provider.
- A question searches every dataset the caller may use, and a user can narrow a conversation to chosen datasets. No admin-defined assistants.
- A citation shows the document name, the page or section and the chunk text, with a link that opens the original file. Access is checked again at click time.
- The cited chunk text is saved with the answer. After a Replace it still shows, with a note that the document has changed. After the document is deleted, or the reader loses access to its dataset, the citation shows only "source no longer available". The answer text itself stays.
- A user's conversation is saved in PostgreSQL and is private to that user. Admins see counts only.

### Client systems

- Client systems can call the service in the first version: service keys created by admins, an OpenAI-compatible chat endpoint and an MCP server. Huy picked this over the recommended "web interface only". RAGFlow has the same three (`api_token.go`, `openai_chat.go`, `mcp_server.go`).
- A service key reaches only the datasets the admin picked for it, and can only ask and search. Admins can revoke a key. RAGFlow's token carries the whole tenant's reach; ours is narrower on purpose.
- Questions asked with a service key are saved as conversations under that key. The key can list, continue and delete them through the API, and the organization's admins can read them in the web interface. Huy picked both over the recommended options ("not saved" and "only the key reads").

### Operations

- Size target for the first year: about 50 organizations with up to 10,000 documents each, roughly 25 million chunks. Huy picked this over the recommended smaller target.
- Hosting: one rented dedicated server runs everything in Docker Compose. Nightly backups go to separate storage. Qdrant can move to its own server later. The server and provider are not chosen.
- Observability: Langfuse, self-hosted with its official Docker Compose setup (7 containers), through the official `langfuse` SDK behind our own `Tracer` interface. The default tracer does nothing, so the app and tests run without Langfuse.
- Traces keep the full question, returned chunks and answer, tagged with the organization. Only the operator can log in. Traces older than 30 days are deleted. Client contracts should say that the operator can read questions and answers when debugging, and that text goes to OpenAI.
- Evaluation: the operator keeps one test organization with public sample documents in English and Vietnamese and 30 to 50 written questions per language. One command runs them before each release and reports recall, MRR, faithfulness and citation checks. It uses the operator's own OpenAI key, saved as that organization's provider key.
- Web interface: React with Next.js, built after the API is stable.
- On Huy's Mac the API uses port 8001, and host ports 5432, 6379 and 9000 are taken by other projects, so the development Compose file must map PostgreSQL, Redis and MinIO to other ports.

## Assumptions Huy has not confirmed

- The operator creates organizations and invites the first admin with a command-line tool. There is no public sign-up. Huy skipped this question.
- Admins can use every dataset in their own organization.
- The provider key is stored encrypted in PostgreSQL with a master key from the environment, tested when saved, shown only by its last 4 characters, and kept out of logs and traces. A failing key stops that organization only.
- Conversations under a service key stay readable by admins after the key is revoked, until an admin deletes them or the organization is offboarded.
- Default chunk size is 512 tokens, as in RAGFlow's General method.

## Open questions

- Milestone 4: how do "the first step must be a search" and "no valid citation means the fixed reply" treat follow-up turns such as "shorter" or "translate that", which need no new search and no new citation?
- Milestone 8: "saved under the key" does not fit the two protocols as they stand. An OpenAI-compatible request is stateless and carries no conversation ID, and an MCP search call returns chunks without an answer to save. In RAGFlow the handlers for both (`internal/handler/openai_chat.go`, `mcp_retrieval.go`) show no saving of sessions; only its separate session API stores them. The service layer was not read. Ask Huy with that comparison before building milestone 8.
- Milestone 1: the RRF constant `k`. An earlier note from Qdrant's docs said the default is 2, and a later search showed 60 in the examples.

## Untested, to prove in milestone 1

Each item has a fallback if the test fails.

| What must be true | Fallback |
|---|---|
| BM25 on the `multilingual` tokenizer ranks Vietnamese text well | Build sparse vectors with our own tokenizer, or revisit Elasticsearch for keyword search |
| One collection can hold two BM25 text indexes (probably two payload fields, which stores the text twice) | Remove accents in our own code and keep the folded text in a second field, or in a second collection |
| ASCII folding maps Vietnamese letters, including "đ" to "d" | Fold in our own code before indexing and before searching |
| The organization and dataset filter works inside each prefetch and stays fast with a per-organization index | Shard by organization |
| A `score_threshold` on the vector prefetch combines with RRF as expected | Run the vector search as its own request and merge in our code |
| `text-embedding-3-large` at 1,024 dimensions finds the right chunk in English and Vietnamese | Try more dimensions with compression, before any client data is loaded |

## Memory and disk estimate at full size (not measured)

| Item | Memory |
|---|---|
| Compressed vectors (25 million x 1,024 x 1 byte) | 26 GB |
| Vector index links | about 4 GB |
| Two keyword indexes | unknown, guess 10 to 30 GB unless kept on disk |
| ID indexes for organization, dataset and document | about 2 GB |
| PostgreSQL | about 3 GB |
| Langfuse with ClickHouse | about 8 GB |
| RabbitMQ and the API | about 2 GB |
| 4 ingestion workers with parser and OCR models | about 12 GB |
| Total | about 67 to 87 GB |

A 64 GB server is enough to start and probably too small at the full 25 million chunks. The load test in milestone 1 decides between a 128 GB server and moving Qdrant to its own machine. Disk at full size: about 102 GB of full vectors, about 100 GB of chunk text if it is stored twice, and about 500 GB of original files if the file store is on the same server.

## Tech stack

| Part | Technology |
|---|---|
| Language and packages | Python 3.12 or newer, uv |
| API | FastAPI, Uvicorn, Pydantic, server-sent events |
| Search database | Qdrant 1.21 (`qdrant-client`) |
| App database | PostgreSQL |
| Job queue | RabbitMQ, worker library not chosen |
| File storage | `FileStore` adapter: MinIO, S3 or GCS, picked by environment |
| Embeddings and answers | `openai` SDK, `text-embedding-3-large` at 1,024 dimensions |
| Token counting | `tiktoken` |
| Parsing | Python standard library for TXT and Markdown, Trafilatura for HTML, Docling for PDF and Word, pandas with openpyxl for Excel, `python-pptx` for PowerPoint |
| OCR | RapidOCR inside Docling, OpenAI vision model for unsure pages |
| Login | Email and password, JWT with refresh token, optional SMTP |
| Observability | Langfuse, self-hosted (`langfuse` SDK) |
| Web interface | React with Next.js |
| Client access | Service keys, OpenAI-compatible endpoint, MCP server |
| Containers | Docker Compose |
| Quality checks | pytest, mypy, Ruff |
| Later | Web pages by URL, reranker, enrichment, groups, admin-chosen chunk methods, retrieval test screen, test sets per organization |

## Build plan (waits for approval)

0. Reset the scaffold. Remove the Haystack packages and the Elasticsearch Docker files. Add Qdrant, PostgreSQL, RabbitMQ and MinIO to the development Compose file on free ports, after checking which MinIO image can still be pulled. Define the data types with organization ID and dataset ID from the start, and the `Parser`, `Chunker`, `Embedder`, `ChatModel`, `Tracer` and `FileStore` interfaces. Rewrite `/health`, its tests and the README.
1. Qdrant spike and sizing. Run the tests in "Untested", the English and Vietnamese recall test for the embedding model, and a load test with made-up data. Fix the collection settings (compression, on-disk storage, per-organization index, RRF `k`) and the server size. The recall test calls OpenAI, so it needs an OpenAI key from Huy.
2. Accounts and access. PostgreSQL schema and migrations. Operator command-line tool (create, disable and delete an organization, invite a first admin). Invite, login, refresh, password reset, optional SMTP. Roles, datasets, access grants. Provider key save and test. Answer model setting. Limits and usage counts.
3. Ingestion backbone. Upload to the `FileStore` (S3 adapter for MinIO and S3, then the GCS adapter), outbox, RabbitMQ, workers with retries and a dead-letter queue, fairness between organizations, back-off on OpenAI rate limits, document status. TXT, Markdown and HTML: parse, chunk, embed, index. Replace, delete, duplicate refusal.
4. Search and the agent. Hybrid search with the accent routing, the vector cutoff, RRF and the caller filter in every prefetch, plus isolation tests. Agent loop with one search tool, the "not found" rule and the citation check. Streaming. Saved conversations, dataset narrowing, saved citation text, opening the original file with the access check. Langfuse tracing behind `Tracer`.
5. Evaluation. Test organization, written questions in English and Vietnamese, the one command with recall, MRR, faithfulness and citation checks. Set the vector cutoff from the results. Decide on a reranker and on enrichment from the numbers.
6. Remaining source types, each with golden tests for its parser and chunker: PDF with text and Word, then Excel and PowerPoint, then scanned PDFs and images with local OCR and the vision fallback, measured on Vietnamese scans.
7. Web interface in Next.js. Login and invite screens. Question screen with streaming, citations and dataset narrowing. Admin screens for datasets, documents with status, users, access grants, provider key, answer model and usage.
8. Client systems. Service keys scoped to chosen datasets, limits per key, conversations under a key and the admin screen to read them, public API documentation, the OpenAI-compatible chat endpoint, the MCP server.
9. Production. Rented server, Docker Compose, HTTPS, self-hosted Langfuse with 30-day trace deletion, backups of PostgreSQL, Qdrant and files to separate storage with a restore test, the offboarding job, monitoring, and the production file store choice.

## Decision records offered, not written

Huy has not said yes to any of these. If approved they go in `docs/adr/`.

- One shared Qdrant collection for all organizations, with one fixed embedding model.
- Each organization pays OpenAI with its own provider key, with no operator key to fall back on.
- RabbitMQ for ingestion jobs instead of a job table in PostgreSQL.

## Session log

### 2026-12-24

- Completed: created the project folder and ran `git init`; wrote the first scaffold (now out of date); chose the tech stack; ran a grilling session that settled the decisions above; wrote `CONTEXT.md`.
- Checked on the scaffold only: `uv run pytest` passed 2 tests, mypy, Ruff and `docker compose config -q` passed. No container was ever started, and nothing in "Untested" has been run.
- Next: Huy approves or changes the build plan, then milestone 0.
- Reasons are next to a decision where Huy or the comparison gave one. Many answers were a pick from options without a stated reason.
