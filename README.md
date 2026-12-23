# RAG Chatbot (Gemini free tier) · English / Tiếng Việt

A local RAG chatbot built with the Gemini API. It reads English and Vietnamese documents, builds a local vector index, and answers questions in a terminal or Streamlit UI.

Chatbot RAG chạy trên máy của bạn và dùng Gemini API. Ứng dụng đọc tài liệu tiếng Anh, tiếng Việt, tạo chỉ mục vector local và trả lời trong terminal hoặc giao diện Streamlit.

**Full guides / Hướng dẫn đầy đủ:** [English](docs/GUIDE.en.md) · [Tiếng Việt](docs/HUONG_DAN.vi.md)

## Project structure / Cấu trúc dự án

```text
Rag_chatbot/
├── app.py              # Streamlit web interface / giao diện web
├── chat_cli.py         # Terminal chat / chat trong terminal
├── ingest.py           # Read documents and build the local index / nạp tài liệu và tạo chỉ mục
├── rag.py              # Retrieve relevant chunks and generate answers / tìm đoạn liên quan và tạo câu trả lời
├── loader.py           # Read PDF, TXT, and Markdown files / đọc file PDF, TXT và Markdown
├── chunker.py          # Split documents into searchable chunks / chia tài liệu thành các đoạn
├── embedder.py         # Create Gemini embeddings / tạo vector embedding bằng Gemini
├── store.py            # Save and search vectors / lưu và tìm vector
├── config.py           # Read API key and app settings / đọc API key và cấu hình
├── list_models.py      # List available Gemini models / liệt kê model Gemini khả dụng
├── requirements.txt    # Python dependencies / thư viện Python cần cài
├── docs/               # Detailed English and Vietnamese guides / hướng dẫn chi tiết EN và VI
├── tests/              # Offline tests / test chạy offline
├── data/raw/            # Your input documents; local only, ignored by Git / tài liệu đầu vào, chỉ lưu local
└── index/               # Generated vector index; local only, ignored by Git / chỉ mục tự tạo, chỉ lưu local
```

The flow is: documents in `data/raw/` → `ingest.py` loads, splits, and embeds them → `index/` stores the local index. When you ask a question, `rag.py` retrieves relevant chunks and uses Gemini to answer; `chat_cli.py` and `app.py` provide the chat interfaces.

Luồng xử lý: tài liệu trong `data/raw/` → `ingest.py` đọc, chia đoạn và tạo embedding → chỉ mục local được lưu trong `index/`. Khi bạn đặt câu hỏi, `rag.py` tìm các đoạn liên quan rồi dùng Gemini tạo câu trả lời; `chat_cli.py` và `app.py` cung cấp giao diện chat.

## Quick start for Windows / Bắt đầu nhanh trên Windows

### 1. Get the project and install dependencies / Tải dự án và cài thư viện

Install Python first, then run these commands in PowerShell:

Cài Python trước, sau đó chạy các lệnh này trong PowerShell:

```powershell
git clone https://github.com/TrungMinh-ft/Rag_chatbot.git
cd Rag_chatbot

py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
New-Item -ItemType Directory -Force data\raw | Out-Null
```

If PowerShell blocks activation, allow it for this window only and activate again:

Nếu PowerShell chặn kích hoạt môi trường ảo, chỉ cho phép trong cửa sổ hiện tại rồi kích hoạt lại:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Set your Gemini API key / Thiết lập Gemini API key

Create an API key in [Google AI Studio](https://aistudio.google.com/app/apikey). Set it in the current PowerShell window:

Tạo API key trong [Google AI Studio](https://aistudio.google.com/app/apikey). Đặt key trong cửa sổ PowerShell hiện tại:

```powershell
$env:GOOGLE_GENERATIVE_AI_API_KEY = "paste-your-key-here"
$env:PYTHONUTF8 = "1"
python list_models.py
```

Choose an available chat model shown by `list_models.py`, then set its name without the `models/` prefix:

Chọn model chat khả dụng được `list_models.py` hiển thị, rồi đặt tên model không kèm tiền tố `models/`:

```powershell
$env:GEMINI_CHAT_MODEL = "your-model-name"
```

The key and model setting apply to this PowerShell window. Set them again in a new window. Never paste a real API key into a file or commit it to Git.

Key và model chỉ có hiệu lực trong cửa sổ PowerShell hiện tại. Hãy đặt lại trong cửa sổ mới. Không ghi API key thật vào file hoặc commit lên Git.

### 3. Add documents and chat / Thêm tài liệu và trò chuyện

Copy your PDF, TXT, or Markdown documents into `data/raw/`. That folder is local-only and ignored by Git. Build the index, then start the terminal chat:

Chép tài liệu PDF, TXT hoặc Markdown vào `data/raw/`. Thư mục này chỉ dùng local và được Git bỏ qua. Tạo chỉ mục rồi mở chat trong terminal:

```powershell
python ingest.py
python chat_cli.py
```

For the Streamlit interface, run `streamlit run app.py`. Re-run `python ingest.py` after adding, removing, or changing documents.

Để dùng giao diện Streamlit, chạy `streamlit run app.py`. Chạy lại `python ingest.py` sau khi thêm, xóa hoặc sửa tài liệu.

## Run tests / Chạy test

```powershell
pytest -q
```

## Notes / Lưu ý

- Run `ingest.py` again after changing documents or embedding settings. / Chạy lại `ingest.py` khi thay đổi tài liệu hoặc cấu hình embedding.
- Gemini rate limits apply per project, not per key. A backup key helps only when it belongs to a different project. / Rate limit Gemini tính theo project, không theo key. Key dự phòng chỉ hữu ích khi thuộc project khác.
- Do not ingest confidential documents unless you have checked the terms for your Gemini plan. / Không nạp tài liệu mật nếu bạn chưa kiểm tra điều khoản của gói Gemini đang dùng.
