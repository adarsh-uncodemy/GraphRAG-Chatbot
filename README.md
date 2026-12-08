# GraphRAG Knowledge Graph Chatbot

A runnable starter project for a **hybrid graph + retrieval** chatbot.

**Theme:** light orange · black · white  
**Stack:** FastAPI · Ollama · simple file/memory graph store (Neo4j optional)

---

## What you get

| Path | Purpose |
|------|---------|
| `backend/` | FastAPI API (upload, chat, graph, health) |
| `frontend/` | Chat UI matching the light-orange theme |
| `docs/` | Full project handbook (HTML documentation site) |
| `sample_data/` | Example document to upload |
| `scripts/` | Health-check helper |

---

## Requirements

1. **Python 3.10+**
2. **Ollama** (recommended) — https://ollama.com  
   ```bash
   ollama pull llama3.2
   # optional embeddings model
   ollama pull nomic-embed-text
   ```
3. (Optional) **Neo4j** if you want a real graph database later.

---

## Quick start (run the project)

```bash
# 1. Go to backend
cd backend

# 2. Create virtualenv
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# edit .env if needed (Ollama URL / model names)

# 5. Start the API (also serves the frontend)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open in your browser:

- **Chat UI:** http://127.0.0.1:8000/
- **API docs:** http://127.0.0.1:8000/docs
- **Handbook:** open `docs/index.html` in a browser (or serve the docs folder)

### Try it

1. Upload `sample_data/sample_knowledge.txt`
2. Ask: *What is GraphRAG?* or *How does hybrid retrieval work?*
3. Check the Sources panel and Graph snapshot in the sidebar

---

## Optional: PDF / DOCX support

```bash
pip install pypdf python-docx
```

Then you can upload those formats as well.

---

## Project structure

```
graphrag-chatbot/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── api/routes.py
│   │   ├── services/   # store, llm
│   │   ├── models/
│   │   └── utils/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   └── js/app.js
├── docs/               # full HTML handbook (light-orange theme)
├── sample_data/
├── scripts/
├── README.md           # this guide
└── .gitignore
```

---

## API overview

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Ollama / app status |
| GET | `/api/documents` | List uploaded docs |
| POST | `/api/documents/upload` | Upload file |
| DELETE | `/api/documents/{id}` | Remove document |
| POST | `/api/chat` | Ask a question (returns answer + citations) |
| GET | `/api/graph` | Graph snapshot (nodes & edges) |

---

## Notes on the current implementation

- **Retrieval** uses keyword scoring so the project runs without embedding models.  
  You can later plug in Ollama embeddings or `sentence-transformers`.
- **Graph store** is a local JSON-backed store so you do not need Neo4j to start.  
  The documented Neo4j path remains valid for production upgrades.
- **Entity extraction** is best-effort via Ollama when available.
- Answers are grounded in retrieved chunks and include citations.

---

## Documentation handbook

The complete project handbook lives in `docs/index.html`  
(theme already switched to **light orange / black / white**).

Open it directly or serve the folder:

```bash
cd docs
python3 -m http.server 5500
# then visit http://127.0.0.1:5500
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| “Backend offline” | Start uvicorn on port 8000 |
| Ollama offline | Start Ollama app / `ollama serve` and pull a model |
| Empty answers | Upload a document first, then ask again |
| CORS issues | Set `CORS_ORIGINS=*` in `.env` |

Health check script:

```bash
python3 scripts/health_check.py
```

---

## License / usage

This is a starter educational project derived from the GraphRAG handbook.  
Adapt freely for your own experiments.
