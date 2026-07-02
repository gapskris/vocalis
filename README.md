# 🛡️ Vocalis Institutional AI

### Secure, Compliant, RAG-Enhanced AI Voice & Chat Platform for Regulated Domains

Welcome to **Vocalis**, an enterprise-grade, secure, and fully auditable AI chat and voice platform specifically built for highly regulated sectors (Healthcare, Finance, Legal, and Public Sector). Vocalis enables organisations to deploy LLM-powered virtual assistants with local/private data residency, offline speech capabilities, strict safety guardrails, and detailed compliance logs.

---

## 🏗️ High-Level System Architecture

Vocalis is built on a containerised, orchestrated microservices pattern that ensures complete multi-tenant isolation, high availability, and secure communication.

```mermaid
graph TD
    User([End User / UI])
    Admin([Tenant Admin])
    Super([Superadmin])

    subgraph "Vocalis Ecosystem"
        BFF{{"BFF Service<br/>(FastAPI/Auth/Orchestration)"}}
        RAG[/"RAG Service<br/>(Vector Search/Ingestion)"/]
        LLM[/"LLM Router<br/>(AI Orchestration/Memory)"/]
        VoiceSTT[/"Voice STT Service<br/>(Whisper)"/]
        VoiceTTS[/"Voice TTS Service<br/>(Piper ONNX)"/]
    end

    subgraph "Secure Infrastructure"
        PG[(PostgreSQL<br/>Relational Data)]
        QD[(Qdrant<br/>Vector Store)]
        Redis[(Redis<br/>Semantic Caching & Celery)]
        Providers[("LLM Providers<br/>(Ollama, Groq, OpenAI, Claude)")]
    end

    User <-->|JWT / WebSockets| BFF
    Admin <-->|JWT / HTTPS| BFF
    Super <-->|JWT / HTTPS| BFF

    BFF <-->|X-API-Key| RAG
    BFF <-->|X-API-Key| LLM
    BFF <-->|Internal Stream| VoiceSTT
    BFF <-->|Internal Stream| VoiceTTS

    BFF --- PG
    BFF --- Redis
    RAG --- QD
    LLM --- Providers

    style BFF fill:#e3f2fd,stroke:#1e88e5,stroke-width:2px
    style RAG fill:#f3e5f5,stroke:#8e24aa,stroke-width:2px
    style LLM fill:#e8f5e9,stroke:#43a047,stroke-width:2px
    style VoiceSTT fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style VoiceTTS fill:#fff3e0,stroke:#f57c00,stroke-width:2px
```

### Core Microservices Breakdown

1. **Backend for Frontend (BFF)**: The primary API Gateway. Handles JWT authentication, user/tenant role authorization, session state persistence, and streams real-time audio/text back to the UI.
2. **RAG Service**: The local knowledge ingestion engine. Processes corporate documentation (PDFs, text, URLs) into dense vector embeddings using FastEmbed and indexes them in Qdrant for semantic retrieval.
3. **LLM Router**: The intelligence controller. Standardises requests across multiple cloud and local LLM backends (Ollama, Groq, Anthropic, OpenAI), performs token accounting, implements semantic caching (via Redis), and handles automatic failover.
4. **Voice STT & TTS**: Low-latency offline voice processing pipeline. Speech-to-Text uses standard Whisper models. Text-to-Speech uses pre-compiled Piper TTS ONNX engines to generate high-quality voice streams completely offline, protecting user data residency.

---

## 🛡️ Regulated Domain Hardening

Vocalis addresses the core security and compliance concerns of institutional deployments:

*   **PHI / PII De-identification**: Built-in scrubbing layer that automatically sanitises Personally Identifiable Information (PII) and Protected Health Information (PHI) before forwarding requests to third-party LLM providers.
*   **Immutable Audit Ledger**: Detailed administrative logging (`CREATE_BOT`, `UPDATE_SETTINGS`, `EXCLUDE_RULES`) to ensure every AI behavior modification is trackable.
*   **Attribute-Based Access Control (ABAC)**: Document retrieval is strictly scoped to the user’s authenticated role and department, preventing internal data leaks.
*   **Resilient Fallback Hierarchy**: If cloud APIs (e.g., OpenAI, Groq) encounter outages or rate-limiting, the system automatically routes to local instances (Ollama), maintaining continuous service availability.
*   **Zero-Persistence Option**: Configure specific channels to run in memory without local chat database storage, satisfying strict GDPR/HIPAA "Right to be Forgotten" requirements.

---

## 💻 Tech Stack

*   **Backend**: Python 3.11+, FastAPI, SQLAlchemy, Alembic, Celery, Redis.
*   **Frontend**: Node.js 18+, Next.js, Vite-based Admin Console & chat-widget.
*   **Database & Vector Storage**: PostgreSQL, Qdrant Vector DB, Redis.
*   **ML & Inference**: Piper TTS (ONNX), faster-whisper, FastEmbed, Groq, Ollama.
*   **Deployment**: Docker, docker-compose, Kubernetes, Bicep, Helm.

---

## 🚀 Deployment & Orchestration

The platform is designed to be fully containerised and easily deployed across cloud or on-premise infrastructure.

### Multi-Container Orchestration (Docker Compose)
Vocalis provides pre-configured Compose files for different operational targets:
*   **Local Development**: `docker-compose -f docker-compose.dev.yml up`
*   **Production Stack**: `docker-compose -f docker-compose.prod.yml up`
*   **Cloud Ingress Mode**: `docker-compose -f docker-compose.cloud.yml up`

### Cloud Infrastructure
Production deployment manifests and IaC resources are available in the repository:
*   `/k8s`: Kubernetes resource sheets and deployments.
*   `/helm`: Helm charts for scalable routing and memory state.
*   `/bicep`: Infrastructure-as-code files for Azure-based deployments.

---

## ⚙️ Environment Configuration Template (`.env.example`)

Developers and system operators can run the project using the following template:

```env
# --- LLM Providers ---
GROQ_API_KEY=gsk_REPLACE_WITH_YOUR_KEY
OPENAI_API_KEY=sk-REPLACE_WITH_YOUR_KEY

# --- Service Endpoints ---
RAG_SERVICE_URL=http://localhost:8006
LLM_ROUTER_URL=http://localhost:8005
QDRANT_URL=http://localhost:6333
DATABASE_URL=postgresql://vocalis:vocalis@localhost:5433/vocalis

# --- Security ---
SECRET_KEY=generate_a_secure_random_key_here
SUPER_ADMIN_PASSWORD=admin
```

---

## 🔒 Security & Git Policies

Vocalis enforces strict credential hygiene. The following files are git-ignored by default to prevent accidental credential leakage:
*   Local `.env` and all `.env.*` configuration files (excluding `.env.example`).
*   Local SQLite/PostgreSQL databases (`*.db`) and dynamic chat sessions.
*   Internal/local documentation files in subdirectories are excluded to maintain a clean codebase for public deployment.
