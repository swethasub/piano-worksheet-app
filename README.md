Piano Worksheet App: Component Purposes and Architecture
Architecture diagram
                         ┌──────────────────────────────┐
  Teacher / Student      │  curl, browser, any client    │
  "6 bass clef problems" └──────────────┬───────────────┘
                                        │ HTTP POST /chat (JSON)
                                        ▼
┌───────────────────────────────────────────────────────────────────┐
│  LAYER 1 · PRESENTATION / API                                     │
│  backend/app.py  (Flask)                                          │
│  Routes: /health · /chat · /tools    Whitelist · count clamp 1–20 │
└───────┬───────────────────────────────────────────────▲───────────┘
        │ route_request(message)                         │ plan
        ▼                                                │
┌───────────────────────────────────────────────────────┴───────────┐
│  LAYER 2 · AI DECISION                                             │
│  backend/llm_router.py  (LangChain + OpenAI gpt-4o-mini)           │
│  Input: text · Output: {"tool": ..., "arguments": {...}}           │
└───────┬───────────────────────────────────────────────────────────┘
        │ (API call)                                  
        ▼
     OpenAI chat API

        │ tools/call  (JSON-RPC 2.0)   ← from app.py
        ▼
┌───────────────────────────────────────────────────────────────────┐
│  LAYER 3 · ORCHESTRATION (MCP-style dispatcher)                   │
│  mcp_server/server.py  (PianoMCPServer)                           │
│  tools/list · tools/call · routes by tool name · error format     │
└───────┬───────────────────────────────────────┬──────────────────┘
        │ worksheet tools                        │ question tool
        ▼                                        ▼
┌──────────────────────────┐   ┌─────────────────────────────────────────┐
│  LAYER 4a · CORE LOGIC   │   │  LAYER 4b · RAG                         │
│  mcp_server/piano_tools  │   │  mcp_server/rag_tools.py                │
│  No AI, no network       │   │  load_notes · retrieve · guardrail ·    │
│  Random notes + answer   │   │  answer_piano_question                  │
│  key                     │   └───────┬──────────────────────┬──────────┘
└──────────────────────────┘           │ SQL <=>              │ embed / chat
                                       ▼                      ▼
                     ┌──────────────────────────────┐   OpenAI APIs
                     │  DATA · Postgres + pgvector  │   text-embedding-3-small
                     │  table: knowledge_chunks     │   gpt-4o-mini
                     │  (runs in Docker, port 5432) │
                     └──────────────▲───────────────┘
                                    │ load (ingestion)
                     ┌──────────────┴───────────────┐
                     │ knowledge/piano_notes.txt    │
                     │ teaching notes, source data  │
                     └──────────────────────────────┘

Configuration: .env (OPENAI_API_KEY, DATABASE_URL) read by llm_router.py and rag_tools.py
Request paths
Worksheet:  client → app.py → llm_router → app.py → server.py → piano_tools
Question:   client → app.py → llm_router → app.py → server.py → rag_tools → Postgres + OpenAI
Small talk: client → app.py → llm_router → app.py (reply returned directly)
Component purposes
Client (curl / browser)
Purpose: sends a chat message to the system and displays the JSON response. It has no logic of its own.

backend/app.py: Flask API layer
Purpose: the single HTTP entry point. It receives requests, asks the router for a plan, enforces the allowed-tool whitelist and count limits, runs the selected tool through the MCP dispatcher, and returns JSON.

/health: confirms the server is alive.
/chat: main pipeline.
/tools: returns the tool menu.
backend/llm_router.py: AI decision layer
Purpose: converts free-form text into a structured plan. It calls the chat model with a system prompt that lists the tools, parses the JSON reply, falls back to a safe none reply on bad output, and clamps worksheet counts. It never generates worksheet content or answers questions itself.

mcp_server/server.py: MCP-style dispatcher
Purpose: the switchboard. It holds the tool registry, answers tools/list, and routes tools/call to the matching function. It wraps every result or error in the standard JSON-RPC shape. It contains no music or retrieval logic.

mcp_server/piano_tools.py: worksheet generator
Purpose: produces treble, bass, and mixed clef worksheets from fixed note lists using random selection, with an answer key that matches the problems. It is deterministic in structure, makes no AI or network calls, and is independent of Flask and MCP.

mcp_server/rag_tools.py: retrieval-augmented answering
Purpose: answers teaching questions from the notes only. It has four jobs:

Ingestion (load_notes): split notes into paragraphs, embed them, store them in Postgres, replacing the source's previous rows.
Retrieval (retrieve): embed the question and run a pgvector cosine-distance search for the top matches.
Guardrail: refuse with "I don't know" when the best match is below MIN_SCORE, without calling the chat model.
Generation: ask the chat model to answer from the retrieved paragraphs and return them as sources.
knowledge/piano_notes.txt: source knowledge
Purpose: the teaching material the system is allowed to answer from. Editing it and re-running load_notes() changes what the system knows.

Postgres + pgvector (knowledge_chunks table)
Purpose: persistent storage and similarity search for note paragraphs. Each row holds the source name, paragraph text, its 1,536-dimension embedding, and the embedding model name, so mismatched models are detectable. Runs in a Docker container on port 5432.

OpenAI APIs
Purpose: external model services. gpt-4o-mini routes requests and writes RAG answers. text-embedding-3-small converts text to vectors for both notes and questions. Both require the key in .env.

.env (configuration)
Purpose: holds the OpenAI key and database URL on the local machine. It is read at startup and excluded from git. .env.example documents the same settings with placeholders.

backend/requirements.txt
Purpose: the list of Python packages needed to run the project, so any environment can be recreated with one install command.

.gitignore, README.md, LICENSE
Purpose: .gitignore keeps secrets, virtual environments, and generated files out of the repository. README.md explains setup and usage. LICENSE states the terms under which others may use the code.

