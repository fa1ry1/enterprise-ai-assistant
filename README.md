# Enterprise AI Assistant

An enterprise-grade AI assistant with Retrieval-Augmented Generation (RAG), LangGraph agent, and a production-ready SaaS UI — designed for AI engineering internship interviews.

> **Status**: Production-ready SaaS UI with dark mode, responsive design, CI/CD, and 28 unit tests.

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | FastAPI + Python 3.12 | Async API server |
| Database | SQLite + SQLAlchemy 2.0 | Relational storage + ORM |
| Migrations | Alembic | Schema versioning |
| Auth | JWT (python-jose) + bcrypt | Secure authentication |
| Documents | PyMuPDF + python-docx | PDF/DOCX text extraction |
| RAG | FAISS + NumPy | Vector indexing & similarity search |
| LLM | OpenAI-compatible API + httpx | Embedding generation & chat completion |
| Agent | LangGraph + langchain-core | Stateful agent graph with tool routing |
| Frontend | React 18 + TypeScript | UI layer |
| Styling | TailwindCSS + lucide-react | Utility-first CSS + icons |
| Markdown | react-markdown + remark-gfm | Rich text rendering |
| Code Highlight | react-syntax-highlighter | Syntax highlighting |
| Testing | pytest + httpx | Backend unit & integration tests |
| CI/CD | GitHub Actions | Automated testing & deployment |
| Deployment | Docker + Docker Compose | Container orchestration |

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (React)                   │
│              Components → Hooks → API Client          │
└────────────────────────┬────────────────────────────┘
                         │ HTTP / SSE
┌────────────────────────▼────────────────────────────┐
│                   API Layer (FastAPI)                 │
│           Routers → Pydantic Schemas → DI             │
└────────────────────────┬────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────┐
│                  Service Layer                        │
│  Auth / User / Document / RAG / Chat / Agent Services │
└───────┬────────────────────────────────┬───────────┘
        │                                 │
┌───────▼───────┐               ┌───────▼───────┐
│  Repository    │               │   RAG Engine   │
│    Layer       │               │  FAISS Index   │
└───────┬───────┘               │  Chunker       │
        │                        │  Embedder      │
┌───────▼───────┐                └───────┬───────┘
│   Database     │                        │
│   (SQLite)     │     ┌──────────────────▼────────┐
└───────────────┘      │    Agent Layer (LangGraph) │
                       │  ┌─ agent_node (LLM decide) │
                       │  ├─ tool_node (execute)     │
                       │  ├─ Weather / Time / Calc   │
                       │  └─ RAG Search (FAISS)      │
                       └─────────────────────────────┘
```

**Dependency Rule**: Arrows always point inward. The Repository layer never imports from Services; Services never import from API routers. This makes every layer independently testable.

**RAG Pipeline**:

```
User Question
    │
    ▼
Embedding Generation
    │
    ▼
FAISS Vector Search (cosine similarity)
    │
    ▼
Retrieve Top-K Chunks
    │
    ▼
LLM (streaming via SSE)
    │
    ▼
Answer + Source Citations
```

**Agent Workflow (LangGraph)**:

```
User Question
    │
    ▼
LLM Decision (agent_node)
    │
    ├── "weather" ──► get_weather(city) ──────┐
    ├── "time" ────► get_current_time(tz) ────┤
    ├── "math" ────► calculate(expression) ──┤
    ├── "rag" ─────► search_documents(query) ─┤
    └── "direct" ──► (skip tools) ───────────┤
                                               │
                                               ▼
                                    tool_node (execute)
                                               │
                                               ▼
                                    agent_node (generate answer)
                                               │
                                               ▼
                                    Answer + Reasoning Logs (SSE)
```

The agent uses a ReAct-style loop: the LLM decides which tool to call (or to answer directly), executes the tool, then generates a final answer from the tool results. Reasoning logs are streamed to the frontend at each step.

## Screenshots

### Login (Light & Dark Mode)
| Light | Dark |
|-------|------|
| ![Login Light](docs/screenshots/login-light.png) | ![Login Dark](docs/screenshots/login-dark.png) |

### Dashboard
| Light | Dark |
|-------|------|
| ![Dashboard Light](docs/screenshots/dashboard-light.png) | ![Dashboard Dark](docs/screenshots/dashboard-dark.png) |

### Key Features
| Documents | Chat |
|-----------|------|
| ![Documents](docs/screenshots/documents-dark.png) | ![Chat](docs/screenshots/chat-dark.png) |

| Agent (Idle) | Agent (Working) |
|--------------|-----------------|
| ![Agent](docs/screenshots/agent-dark.png) | ![Agent Working](docs/screenshots/agent-working.png) |

| Settings | Profile |
|----------|---------|
| ![Settings](docs/screenshots/settings-dark.png) | ![Profile](docs/screenshots/profile-dark.png) |

## UI Features

- **Dark Mode**: Full light/dark/system theme support with CSS variables and `localStorage` persistence
- **Responsive Design**: Mobile-first layout with collapsible sidebar, adapts from phone to desktop
- **Modern UI**: Gradient branding, card shadows, smooth animations, custom scrollbar
- **Conversation History**: Sidebar with past conversations, click to load message history
- **Markdown Rendering**: Full GFM markdown support in chat and agent responses
- **Code Highlighting**: Syntax-highlighted code blocks with copy-to-clipboard button
- **Typing Animation**: Animated typing indicator while AI is generating responses
- **Loading Skeletons**: Shimmer-effect skeleton loaders for documents, chat, and dashboard
- **Settings Page**: Theme selector, notification toggles, app info
- **Profile Page**: Edit name, change password with validation and show/hide toggles

## Project Structure

```
enterprise-ai-assistant/
├── backend/
│   ├── api/              # FastAPI routers & Pydantic schemas
│   │   ├── v1/           # Versioned API endpoints (auth, documents, chat, system)
│   │   ├── schemas/      # Request/response models (auth, document, chat, common)
│   │   └── dependencies.py  # DI: get_db, get_current_user
│   ├── core/             # Config, security (JWT, bcrypt), file storage, text extraction
│   ├── models/           # SQLAlchemy ORM models (User, Document, DocumentChunk, Conversation, Message)
│   ├── repositories/     # Data access (Repository Pattern)
│   ├── services/         # Business logic (Auth, User, Document, RAG, Chat, Agent)
│   ├── rag/              # RAG engine (chunker, embedder, vector_store)
│   ├── agent/            # LangGraph agent module
│   │   ├── tools/         # Tool implementations (weather, time, calculator, rag_search)
│   │   ├── llm.py        # LLM wrapper (real API + mock fallback)
│   │   └── graph.py       # LangGraph StateGraph definition
│   ├── database/         # Engine, session, init script
│   ├── alembic/          # Database migrations
│   ├── main.py           # FastAPI app entry point
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/           # Axios client & API functions (auth, documents, chat, agent)
│   │   ├── components/     # Shared UI components (Layout, MarkdownRenderer, Skeleton, TypingIndicator)
│   │   ├── contexts/      # React contexts (ThemeContext for dark mode)
│   │   ├── hooks/         # Custom React hooks (useAuth)
│   │   ├── pages/         # Login, Register, Dashboard, Documents, Chat, Agent, Settings, Profile
│   │   ├── types/         # TypeScript type definitions (user, document, chat, agent)
│   │   └── App.tsx        # Router setup
│   ├── package.json
│   └── vite.config.ts
├── docker/                # Dockerfiles, docker-compose, nginx config
├── .github/workflows/     # GitHub Actions CI/CD pipelines
├── docs/screenshots/       # Application screenshots
└── Makefile               # Common dev commands
```

## Quick Start

### Option 1: Local Development (Recommended)

**Prerequisites:**
- Python 3.12+
- Node.js 20+
- (Optional) `make` command

**1. Clone and set up the backend:**

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment config
cp .env.example .env

# Initialize database
python -m database.init_db
# Or use Alembic migrations:
# alembic upgrade head

# Start the server
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be running at http://localhost:8000
API docs available at http://localhost:8000/api/v1/docs

> **Note:** If `uvicorn` is not in your PATH, use `python -m uvicorn` instead.

**2. Set up the frontend (in a new terminal):**

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend will be running at http://localhost:3000

> The Vite dev server proxies `/api` requests to the backend at `http://localhost:8000`, so both servers must be running for the app to work.

**3. Using Make (optional):**

```bash
# Install all dependencies
make install

# Start backend
make backend

# Start frontend (separate terminal)
make frontend
```

### Option 2: Docker

```bash
# Development environment
docker compose -f docker/docker-compose.dev.yml up

# Production build
docker compose -f docker/docker-compose.yml up --build
```

## RAG Configuration

The application works in two modes:

| Mode | LLM_API_KEY | EMBEDDING_API_KEY | Behavior |
|------|-------------|-------------------|----------|
| Mock (dev) | empty | empty | Uses mock LLM responses & hash-based fallback embeddings |
| Production | set | set | Calls OpenAI-compatible API for real embeddings & chat completions |

Configure in `backend/.env`:

```bash
# LLM (OpenAI-compatible API)
LLM_API_KEY=sk-...
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini

# Embeddings (OpenAI-compatible API)
EMBEDDING_API_KEY=sk-...
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=text-embedding-3-small

# RAG tuning
CHUNK_SIZE=500
CHUNK_OVERLAP=50
RAG_TOP_K=5

# Agent tuning
AGENT_MAX_ITERATIONS=5
```

### Agent Tools

The agent has access to four tools, and the LLM automatically decides which (if any) to use:

| Tool | Function | Description |
|------|----------|-------------|
| Weather | `get_weather(city)` | Returns mock weather data (temperature, condition, humidity, wind) |
| Time | `get_current_time(timezone_offset)` | Returns current date, time, and weekday for a timezone |
| Calculator | `calculate(expression)` | Safe math evaluation (supports +, -, *, /, **, %, sqrt, sin, cos, log, etc.) |
| RAG Search | `search_documents(query)` | Searches user's FAISS index for relevant document chunks |

> **Dual-mode**: When `LLM_API_KEY` is set, the agent uses real LLM tool-calling via the OpenAI-compatible API. When unset, it falls back to keyword-based routing (weather/time/math keywords → corresponding tool, default → RAG search) for development without an API key.

Supported LLM providers (any OpenAI-compatible API):
- OpenAI: `gpt-4o-mini`, `gpt-4o`
- DeepSeek: `deepseek-chat`
- Qwen (DashScope): `qwen-plus`

## API Endpoints

All endpoints are prefixed with `/api/v1`.

### Authentication

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/auth/register` | Register a new user | Public |
| POST | `/auth/login` | Login and get tokens | Public |
| POST | `/auth/refresh` | Refresh access token | Refresh token |
| GET | `/auth/me` | Get current user profile | JWT |
| PUT | `/auth/me` | Update profile (name, password) | JWT |

### System

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/health` | Liveness probe | Public |
| GET | `/health/ready` | Readiness probe (checks DB) | Public |
| GET | `/docs` | Swagger UI | Public |

### Documents

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/documents/upload` | Upload a document (PDF, DOCX, TXT) — auto-chunks & indexes | JWT |
| GET | `/documents` | List all documents for current user | JWT |
| GET | `/documents/{id}` | Get a single document's metadata | JWT |
| DELETE | `/documents/{id}` | Delete a document, its file, and its FAISS vectors | JWT |

> **RAG auto-processing**: When a document is uploaded, the system automatically:
> 1. Extracts text with page numbers
> 2. Chunks the text (sentence-aware, 500 chars, 50 overlap)
> 3. Generates embeddings
> 4. Stores vectors in a per-user FAISS index

### Chat

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/chat` | Send a question and get a streaming RAG response (SSE) | JWT |
| GET | `/chat/conversations` | List all conversations for current user | JWT |
| GET | `/chat/conversations/{id}/messages` | Get all messages in a conversation | JWT |

**SSE Event Types:**

| Event | Data | Description |
|-------|------|-------------|
| `sources` | `[{document_name, page_number, score}]` | Source citations before the answer |
| `token` | `{content: "..."}` | Streamed answer token |
| `done` | `{conversation_id}` | Stream complete |
| `error` | `{message}` | Error occurred |

### Agent

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/agent` | Ask the AI agent a question — streams reasoning + answer (SSE) | JWT |

The agent automatically decides whether to use tools (weather, time, calculator) or RAG (document search) based on the question. All reasoning steps are streamed to the client.

**Agent SSE Event Types:**

| Event | Data | Description |
|-------|------|-------------|
| `reasoning` | `{step, reasoning_type, tool, args, content, iteration, node}` | Agent reasoning at each step |
| `sources` | `[{document_name, page_number, chunk_id, score, preview}]` | Source citations (RAG mode) |
| `token` | `{content: "..."}` | Streamed answer token |
| `done` | `{conversation_id}` | Stream complete |
| `error` | `{message}` | Error occurred |

**Reasoning Types:**

| Type | Description |
|------|-------------|
| `decision` | LLM decided which tool to call (or to answer directly) |
| `tool_call` | Tool is being invoked with arguments |
| `tool_result` | Tool returned a result |
| `answer_generation` | Agent is generating the final answer from tool results |

### Example: Upload a Document

```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer eyJhbGciOi..." \
  -F "file=@document.pdf"
```

### Example: Chat with Streaming (SSE)

```bash
curl -N http://localhost:8000/api/v1/chat \
  -H "Authorization: Bearer eyJhbGciOi..." \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the RAG pipeline?"}'
```

**Response (SSE stream):**

```
event: sources
data: {"sources": [{"document_name": "tech_docs.txt", "page_number": 1, "score": 0.95}, ...]}

event: token
data: {"content": "The RAG pipeline"}

event: token
data: {"content": " involves three steps"}

event: done
data: {"conversation_id": 1}
```

### Example: Ask the Agent (SSE)

```bash
curl -N http://localhost:8000/api/v1/agent \
  -H "Authorization: Bearer eyJhbGciOi..." \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the weather in Tokyo?"}'
```

**Response (SSE stream):**

```
event: reasoning
data: {"step": 1, "reasoning_type": "decision", "content": "Detected weather-related question...", "iteration": 1, "node": "agent"}

event: reasoning
data: {"step": 2, "reasoning_type": "tool_call", "tool": "get_weather", "args": {"city": "Tokyo"}, "iteration": 1, "node": "tools"}

event: reasoning
data: {"step": 3, "reasoning_type": "tool_result", "tool": "get_weather", "content": "Weather in Tokyo: 16C, partly cloudy...", "iteration": 1, "node": "tools"}

event: reasoning
data: {"step": 4, "reasoning_type": "answer_generation", "content": "Tools executed successfully...", "iteration": 2, "node": "agent"}

event: token
data: {"content": "The weather in Tokyo"}

event: token
data: {"content": " is 16C with partly cloudy skies"}

event: done
data: {"conversation_id": 1}
```

### Example: List Conversations

```bash
curl http://localhost:8000/api/v1/chat/conversations \
  -H "Authorization: Bearer eyJhbGciOi..."
```

### Example: Register

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "securepass", "full_name": "John Doe"}'
```

Response:
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "full_name": "John Doe",
    "role": "user",
    "is_active": true
  }
}
```

### Example: Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "securepass"}'
```

### Example: Protected Endpoint

```bash
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer eyJhbGciOi..."
```

## Database Schema

### users (Phase 1)

```
users
├── id            INTEGER  PK, AUTOINCREMENT
├── email         VARCHAR  UNIQUE, NOT NULL
├── password_hash VARCHAR  NOT NULL (bcrypt)
├── full_name     VARCHAR  NULLABLE
├── role          VARCHAR  DEFAULT 'user'
├── is_active     BOOLEAN  DEFAULT TRUE
├── created_at    DATETIME
└── updated_at    DATETIME
```

### documents (Phase 2)

```
documents
├── id              INTEGER  PK, AUTOINCREMENT
├── user_id         INTEGER  FK → users.id (CASCADE)
├── original_filename VARCHAR(255)  NOT NULL
├── stored_filename   VARCHAR(255)  NOT NULL (UUID-based)
├── file_path        VARCHAR(512)  NOT NULL
├── file_type        VARCHAR(20)   NOT NULL (pdf/docx/txt)
├── file_size        INTEGER       NOT NULL (bytes)
├── content_text     TEXT          NULLABLE (extracted text)
├── content_chars    INTEGER       DEFAULT 0
├── status           VARCHAR(20)   DEFAULT 'processed'
├── created_at       DATETIME
└── updated_at       DATETIME
```

### document_chunks (Phase 3)

```
document_chunks
├── id              INTEGER  PK, AUTOINCREMENT
├── document_id      INTEGER  FK → documents.id (CASCADE)
├── chunk_index      INTEGER  NOT NULL (0-based sequence)
├── content          TEXT     NOT NULL (chunked text)
├── char_count       INTEGER  NOT NULL
├── page_number      INTEGER  NULLABLE (source page in original doc)
├── embedding_id     INTEGER  NOT NULL (FAISS index position)
├── created_at       DATETIME
└── Index: idx_chunks_document_id
```

### conversations (Phase 3)

```
conversations
├── id              INTEGER  PK, AUTOINCREMENT
├── user_id         INTEGER  FK → users.id (CASCADE)
├── title           VARCHAR(200)  NOT NULL
├── created_at      DATETIME
└── updated_at      DATETIME
```

### messages (Phase 3)

```
messages
├── id              INTEGER  PK, AUTOINCREMENT
├── conversation_id INTEGER  FK → conversations.id (CASCADE)
├── role            VARCHAR(20)  NOT NULL ('user' or 'assistant')
├── content         TEXT         NOT NULL
├── sources         JSON         NULLABLE (source citations array)
├── created_at      DATETIME
└── Index: idx_messages_conversation_id
```

### Vector Store (Phase 3)

Per-user FAISS indices stored on disk:

```
data/vectorstores/
└── user_{id}/
    ├── index.faiss        # FAISS IndexFlatIP (cosine similarity)
    └── id_mapping.json    # embedding_id → chunk_id mapping
```

## Testing

The backend includes 28 unit tests covering all major endpoints:

```bash
cd backend
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests/ -v
```

| Test Suite | Tests | Coverage |
|-----------|-------|----------|
| `test_health.py` | 5 | Health, readiness, root, docs |
| `test_auth.py` | 8 | Register, login, me, refresh, duplicate, wrong password |
| `test_documents.py` | 7 | Upload, list, get, delete, auth required |
| `test_chat.py` | 4 | Conversations, streaming, create, auth required |
| `test_agent.py` | 4 | Endpoint, weather routing, calculator routing, auth required |

Tests use an in-memory SQLite database with per-test isolation, `httpx.ASGITransport` for async testing, and monkeypatched working directories to prevent FAISS/upload collisions.

## CI/CD

### GitHub Actions CI (`.github/workflows/ci.yml`)
- **Backend job**: Python 3.12, installs deps, runs `pytest tests/ -v --cov`, uploads coverage report
- **Frontend job**: Node 20, runs `npm ci`, `tsc --noEmit` type check, `npm run build`, uploads `dist/` artifact
- Triggers on push/PR to `main`/`master`

### GitHub Actions CD (`.github/workflows/deploy.yml`)
- Triggers after CI passes on `main`
- Builds Docker images for backend and frontend
- Pushes to GitHub Container Registry (`ghcr.io`)
- Tags with commit SHA and `latest`

## Docker Deployment

### Production
```bash
docker compose -f docker/docker-compose.yml up -d
```

- **Backend**: Multi-stage build (`python:3.12-slim`), non-root user, healthcheck
- **Frontend**: Multi-stage build (`node:20-alpine` → `nginx:alpine`), SPA routing, API proxy
- **Nginx**: Gzip compression, SSE streaming support, security headers, long-cache for assets
- **Networks**: Isolated bridge network, named volumes for data persistence

### Development
```bash
docker compose -f docker/docker-compose.dev.yml up -d
```

- Backend: source code mounted, `uvicorn --reload`
- Frontend: Vite dev server with hot module replacement

## Development Roadmap

- [x] **Phase 1**: Project Foundation (auth, clean architecture, Docker)
- [x] **Phase 2**: Document Management (upload, text extraction, CRUD API)
- [x] **Phase 3**: RAG Engine (FAISS indexing, chunking, embeddings, vector search, chat with SSE streaming)
- [x] **Phase 4**: AI Agent (LangGraph, multi-tool ReAct agent, automatic tool/RAG routing, reasoning logs)
- [x] **Phase 5**: Production Polish (modern UI, dark mode, responsive, tests, CI/CD, Docker, screenshots)

## License

MIT
