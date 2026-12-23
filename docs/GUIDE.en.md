# RAG Chatbot Guide (English)

Tiếng Việt: [HUONG_DAN.vi.md](HUONG_DAN.vi.md)

## 1. How it works

The system has two phases, each run by its own script.

**Phase 1, offline (`ingest.py`)**: read files in `data/raw/` → chunk → embed → write `index/`.
**Phase 2, online (`chat_cli.py` or `app.py`)**: load `index/` → embed the question → find the nearest chunks → Gemini writes a cited answer.

```
PHASE 1 – INGEST (run once, repeat when data changes)
data/raw/*.pdf|txt|md
   │ loader.py     one Document per PDF page, keeps source + page
   ▼
list[Document]
   │ chunker.py    ~1000 chars, 150 overlap, snaps to sentence boundaries
   ▼
list[Chunk]
   │ embedder.py   task_type=RETRIEVAL_DOCUMENT, batches of 50, retry on 429
   ▼
matrix (n × 768), L2-normalized
   │ store.py save()
   ▼
index/vectors.npy + index/chunks.json

PHASE 2 – QUESTION ANSWERING (per question)
question
   │ embedder.py   task_type=RETRIEVAL_QUERY
   ▼
store.search()     dot product with all vectors, top-k, keep score >= min_score
   ▼
rag.py             prompt = system rule + CONTEXT [1..k] + QUESTION
   ▼
Gemini generate_content (temperature 0.2)
   ▼
answer with [n] citations + source list (file, page, score)
```

## 2. What each file does

| File | Input | Output | Runs in |
|---|---|---|---|
| `data/raw/*` | You provide | – | – |
| `loader.py` | file name + bytes | `list[Document]` | Phase 1 |
| `chunker.py` | Document | Chunk | Phase 1 |
| `embedder.py` | text | 768-dim normalized vector | Phase 1 and 2 |
| `store.py` | vectors + chunks | `index/vectors.npy`, `index/chunks.json` | Phase 1 writes, Phase 2 reads |
| `rag.py` | question | `Answer(text, sources)` | Phase 2 |
| `ingest.py` | `data/raw/` | `index/` | whenever data changes |
| `chat_cli.py` / `app.py` | your question | answer + sources | each use |
| `list_models.py` | API key | list of models | when choosing a model |

## 3. Setup from scratch (Windows PowerShell)

### 3.1 Get API keys
Create a key at aistudio.google.com/apikey. Create the BACKUP key in a different Google Cloud project if you want it to add quota, because rate limits are per project.

### 3.2 Save the keys (do not paste keys into code or chat)
```powershell
[Environment]::SetEnvironmentVariable("GEMINI_KEY_MAIN",   "your-main-key",   "User")
[Environment]::SetEnvironmentVariable("GEMINI_KEY_BACKUP", "your-backup-key", "User")
```

### 3.3 Add the helper functions to `$PROFILE`
```powershell
notepad $PROFILE        # if it says the file does not exist: New-Item -Path $PROFILE -Force
```
Paste the contents of `scripts/profile_snippet.ps1`, keep your own `opencode` function, save, then close and reopen PowerShell.

### 3.4 Create the environment
```powershell
cd D:\rag_chatbot
.\scripts\setup.ps1
```
If activation is blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3.5 Check the key and choose a model (each new window)
```powershell
.\.venv\Scripts\Activate.ps1
use-gemini-main
show-gemini-key
$env:PYTHONUTF8 = "1"
python list_models.py
$env:GEMINI_CHAT_MODEL = "your-model-name"
```
`list_models.py` shows which models the API exposes. It does not show which are in your free tier; check that in AI Studio.

### 3.6 Ingest and chat
```powershell
python ingest.py
python chat_cli.py          # or: streamlit run app.py   (http://localhost:8501)
```

## 4. Input data guidelines

- Formats: `.pdf` (needs a text layer), `.txt` and `.md` (UTF-8).
- Use meaningful file names: they appear as citations (`bigdata_textbook.pdf`, not `scan001.pdf`).
- Subfolders are fine; the relative path becomes the source label.
- Scanned PDFs have no text and need OCR first.
- Start small (20 to 50 pages) to test the pipeline cheaply.
- Index size: each chunk is about 3 KB at 768 dimensions, so 10,000 chunks is about 30 MB.
- The three `sample_*` files are for testing. Delete them when you add your own documents.

## 5. When to re-run `ingest.py`

Re-run when you add, remove or edit files in `data/raw/`, or change `chunk_size`, `chunk_overlap`, `EMBED_DIM` or the embedding model. Changing the key, `GEMINI_CHAT_MODEL` or `TOP_K` does not require it.

## 6. Verify it works

1. Ask something you know is in the documents. The answer should have `[n]` citations pointing to the right file.
2. Ask something that is not in the documents. The bot should say it was not found. If it still invents an answer, raise `min_score` (for example `$env:MIN_SCORE = "0.45"`).
3. Run `pytest -q`. Tests need no key and no network.

## 7. Settings you can change

| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_CHAT_MODEL` | placeholder | Generation model; set it explicitly |
| `EMBED_DIM` | 768 | Vector size (re-ingest if changed) |
| `TOP_K` | 4 | Chunks used per question |
| `MIN_SCORE` | 0.35 | Minimum cosine similarity; tune on your own questions |

`chunk_size` (1000) and `chunk_overlap` (150) are in `config.py`.

## 8. Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| "No API key found" | New window, key function not run | Run `use-gemini-main` |
| 429 even after switching key | Quota is per project | Use a key from another project, lower `embed_batch_size`, or ingest fewer files per run |
| 404 / model not found | Wrong or retired model name | Use `list_models.py`; drop the `models/` prefix |
| Garbled Vietnamese in console | Windows code page | `$env:PYTHONUTF8 = "1"` |
| Empty PDF result | Scanned PDF | OCR first |
| Streamlit shows old data | Index cached at startup | Stop and restart `streamlit run app.py` |
| "Index dim != configured dim" | Changed `EMBED_DIM` or model | Re-run `python ingest.py` |
| Poor follow-up answers | No conversation memory | Add query rewriting (see section 9) |

## 9. Limitations and extensions

- No conversation memory: each question is independent. Add an LLM step that rewrites follow-ups into standalone questions.
- `ingest.py` rebuilds everything each time and re-spends embedding quota. For big collections, add incremental ingest with a SHA-256 manifest.
- The chunker collapses whitespace, so tables and layout are lost.
- If you change only the embedding model but keep the same dimension, the mismatch is not detected; store the model name in the index metadata.
- Prompt injection is mitigated by the system prompt, not eliminated.
- Citations let you verify answers; they do not replace verification.
- Next steps: retrieval evaluation (recall@k on 30 to 50 questions), hybrid BM25 + dense search, cross-encoder re-ranking, FastAPI backend, streaming responses.

## 10. Privacy and security

- Free-tier content may be used by Google to improve its products, as far as I know. I have not verified the current terms, so read them yourself and do not ingest confidential data.
- Keep keys in environment variables. If a key was ever exposed publicly, delete it and create a new one in AI Studio.
- `.gitignore` excludes `index/` and your own files in `data/raw/`.
