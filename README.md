# RAGCommerce — Ecommerce Support Agent

An agentic customer support chatbot for **Panda Ecommerce**, a Bangladeshi ecommerce platform. The bot is powered by Google Gemini and uses Retrieval-Augmented Generation (RAG) alongside live database tools to answer product questions, manage orders, and retrieve company knowledge — all through a Gradio web interface.

---

## Quick Start

### Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.14+ |
| [uv](https://docs.astral.sh/uv/) | latest |
| Google Gemini API key | [Get one free](https://aistudio.google.com/app/apikey) |
| SerpAPI key *(optional)* | [serpapi.com](https://serpapi.com/manage-api-key) |
| HuggingFace token *(optional)* | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) |

### 1. Clone and install

```powershell
git clone <repo-url>
cd "RAGCommerce Ecommerce Support Agent"
uv sync
```

### 2. Configure environment

```powershell
copy .env.example .env
```

Open `.env` and fill in your keys:

```env
GOOGLE_API_KEY="your_google_api_key_here"
GEMINI_MODEL="gemini-3.5-flash"
SERPAPI_KEY="your_serp_api_key_here"
HF_TOKEN="your_huggingface_token_here"
```

### 3. Run

```powershell
uv run python app.py
```

Open **http://127.0.0.1:7860** in your browser. The first run builds the vector store and seeds the product catalogue — this takes about 30–60 seconds. Subsequent runs load both from disk and start in a few seconds.

---

## Overview

RAGCommerce is built around a **tool-calling agentic loop**: the LLM decides which tool to invoke based on the user's message, executes it, incorporates the result, and loops until it can give a final answer. No hardcoded routing — the model handles intent classification.

```
User message
     │
     ▼
  Gemini LLM ──── tool call? ────► Tool execution
     ▲                                    │
     └────────────── tool result ◄────────┘
     │
     ▼ (no more tool calls)
  Final response → Gradio UI
```

---

## Architecture

The application is split across four Python modules. Running `app.py` is the only entry point — it imports from the others, which trigger their initialization automatically.

```
app.py → answer.py → ingest.py
                   → models.py
```

| File | Responsibility |
|---|---|
| `models.py` | Pydantic schemas for data models and all tool inputs |
| `ingest.py` | Loads `documents/**/*.md`, embeds with HuggingFace, persists to ChromaDB |
| `answer.py` | SQLite setup, product seeding, tool functions, LLM initialization |
| `app.py` | System prompt, agentic loop, Gradio UI launch |

### LLM

Uses `ChatGoogleGenerativeAI` from `langchain-google-genai` (native Gemini SDK). The OpenAI-compatible Gemini endpoint is intentionally avoided — Gemini thinking models attach a `thought_signature` to tool call responses that the OpenAI shim strips, causing multi-turn tool use to fail.

### RAG

Knowledge base documents in `documents/` are chunked (`chunk_size=500`, `chunk_overlap=100`) and embedded using `all-MiniLM-L6-v2` (HuggingFace). Embeddings are stored in ChromaDB at `./chroma/`. The collection is built on first run and reused on subsequent runs. Delete `./chroma/` to force a full rebuild.

Each subfolder under `documents/` becomes a `doc_type` metadata tag on its chunks, allowing the retriever to carry provenance information.

### Database

SQLite (`sqlite3.db`) stores three tables:

| Table | Description |
|---|---|
| `products` | AI-generated on first run via structured Gemini output |
| `orders` | Customer orders; `order_id` is a random 4-byte hex string |
| `order_items` | Line items linking orders to products with quantity |

Delete `sqlite3.db` to reseed products on the next run.

---

## Tools

The LLM has access to seven tools, each defined as a Pydantic schema (input validation) paired with a Python function (execution):

| Tool | Description |
|---|---|
| `FetchKnowledge` | Semantic search over the RAG knowledge base |
| `SearchProducts` | Query the products table by name or ID |
| `CreateOrder` | Place a new order with customer details and line items |
| `TrackOrder` | Retrieve full order details by order ID |
| `UpdateOrder` | Update the email or phone on an existing order |
| `CancelOrder` | Mark an order as cancelled |
| `WebSearch` | Live Google search via SerpAPI |

---

## Knowledge Base

The `documents/` directory is the RAG source. Add or edit `.md` files and restart the app (or delete `./chroma/`) to update the bot's knowledge.

```
documents/
├── company/
│   ├── about.md
│   ├── faq.md
│   ├── payment-methods.md
│   ├── return-and-refund-policy.md
│   ├── shipping-and-delivery.md
│   └── terms-and-conditions.md
└── employees/
    └── (one .md per employee)
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Google Gemini via `langchain-google-genai` |
| Embeddings | `all-MiniLM-L6-v2` via `langchain-huggingface` |
| Vector store | ChromaDB via `langchain-chroma` |
| Database | SQLite (stdlib) |
| UI | Gradio |
| Data validation | Pydantic v2 |
| Dependency management | uv |

---

## Project Structure

```
.
├── app.py              # Entry point — system prompt, chat loop, Gradio UI
├── answer.py           # LLM, SQLite, tool functions
├── ingest.py           # Document loading and ChromaDB setup
├── models.py           # Pydantic schemas
├── documents/          # RAG knowledge base (markdown files)
├── chroma/             # ChromaDB persistence (auto-created)
├── sqlite3.db          # SQLite database (auto-created)
├── pyproject.toml
├── .env.example
└── CLAUDE.md
```

---

## Configuration Reference

| Variable | Required | Description |
|---|---|---|
| `GOOGLE_API_KEY` | Yes | Gemini API key from Google AI Studio |
| `GEMINI_MODEL` | Yes | Gemini model name, e.g. `gemini-3.5-flash` |
| `SERPAPI_KEY` | No | Required only for the `WebSearch` tool |
| `HF_TOKEN` | No | Increases HuggingFace download rate limits |
