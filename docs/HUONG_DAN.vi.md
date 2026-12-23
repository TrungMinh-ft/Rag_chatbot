# Hướng dẫn RAG Chatbot (Tiếng Việt)

English: [GUIDE.en.md](GUIDE.en.md)

## 1. Cách hoạt động

Hệ thống chia làm hai pha, mỗi pha chạy bằng một file riêng.

**Pha 1, offline (`ingest.py`)**: đọc file trong `data/raw/` → cắt chunk → embedding → ghi ra `index/`.
**Pha 2, online (`chat_cli.py` hoặc `app.py`)**: nạp `index/` → embedding câu hỏi → tìm chunk gần nhất → Gemini sinh câu trả lời có trích dẫn.

```
PHA 1 – INGEST (chạy 1 lần, lặp lại khi đổi dữ liệu)
data/raw/*.pdf|txt|md
   │ loader.py     mỗi trang PDF -> 1 Document, giữ source + page
   ▼
list[Document]
   │ chunker.py    ~1000 ký tự, overlap 150, bám ranh giới câu
   ▼
list[Chunk]
   │ embedder.py   task_type=RETRIEVAL_DOCUMENT, batch 50, retry khi 429
   ▼
ma trận (n × 768), đã chuẩn hóa L2
   │ store.py save()
   ▼
index/vectors.npy + index/chunks.json

PHA 2 – HỎI ĐÁP (mỗi câu hỏi)
câu hỏi
   │ embedder.py   task_type=RETRIEVAL_QUERY
   ▼
store.search()     tích vô hướng với mọi vector, lấy top-k, giữ score >= min_score
   ▼
rag.py             prompt = luật hệ thống + NGỮ CẢNH [1..k] + CÂU HỎI
   ▼
Gemini generate_content (temperature 0.2)
   ▼
câu trả lời có [n] + danh sách nguồn (file, trang, score)
```

## 2. Vai trò từng file

| File | Đầu vào | Đầu ra | Chạy khi nào |
|---|---|---|---|
| `data/raw/*` | Bạn cung cấp | – | – |
| `loader.py` | tên file + bytes | `list[Document]` | Pha 1 |
| `chunker.py` | Document | Chunk | Pha 1 |
| `embedder.py` | văn bản | vector 768 chiều đã chuẩn hóa | Pha 1 và 2 |
| `store.py` | vector + chunk | `index/vectors.npy`, `index/chunks.json` | Pha 1 ghi, Pha 2 đọc |
| `rag.py` | câu hỏi | `Answer(text, sources)` | Pha 2 |
| `ingest.py` | `data/raw/` | `index/` | mỗi khi đổi dữ liệu |
| `chat_cli.py` / `app.py` | câu hỏi của bạn | câu trả lời + nguồn | mỗi lần dùng |
| `list_models.py` | API key | danh sách model | khi chọn model |

## 3. Cài đặt từ đầu (Windows PowerShell)

### 3.1 Lấy API key
Tạo key tại aistudio.google.com/apikey. Hãy tạo key BACKUP ở một project Google Cloud khác nếu bạn muốn nó thực sự tăng quota, vì rate limit tính theo project.

### 3.2 Lưu key (không dán key vào code hay chat)
```powershell
[Environment]::SetEnvironmentVariable("GEMINI_KEY_MAIN",   "key-main-cua-ban",   "User")
[Environment]::SetEnvironmentVariable("GEMINI_KEY_BACKUP", "key-backup-cua-ban", "User")
```

### 3.3 Thêm các hàm hỗ trợ vào `$PROFILE`
```powershell
notepad $PROFILE        # nếu báo chưa có file: New-Item -Path $PROFILE -Force
```
Dán nội dung `scripts/profile_snippet.ps1`, giữ lại hàm `opencode` của bạn, lưu, rồi đóng và mở lại PowerShell.

### 3.4 Tạo môi trường
```powershell
cd D:\rag_chatbot
.\scripts\setup.ps1
```
Nếu bị chặn khi activate: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3.5 Kiểm tra key và chọn model (mỗi cửa sổ mới)
```powershell
.\.venv\Scripts\Activate.ps1
use-gemini-main
show-gemini-key
$env:PYTHONUTF8 = "1"
python list_models.py
$env:GEMINI_CHAT_MODEL = "ten-model-ban-chon"
```
`list_models.py` chỉ cho biết model nào API cung cấp, không cho biết model nào nằm trong free tier; hãy kiểm tra điều đó trong AI Studio.

### 3.6 Nạp dữ liệu và chat
```powershell
python ingest.py
python chat_cli.py          # hoặc: streamlit run app.py   (http://localhost:8501)
```

## 4. Dữ liệu đầu vào nên như thế nào

- Định dạng: `.pdf` (phải có text layer), `.txt` và `.md` (UTF-8).
- Đặt tên file có ý nghĩa vì tên file hiện ra làm nguồn trích dẫn (`giao_trinh_bigdata.pdf`, không phải `scan001.pdf`).
- Có thể dùng thư mục con; đường dẫn tương đối sẽ là nhãn nguồn.
- PDF scan không có text, cần OCR trước.
- Bắt đầu nhỏ (20 đến 50 trang) để kiểm tra pipeline nhanh và đỡ tốn quota.
- Dung lượng index: mỗi chunk khoảng 3 KB ở 768 chiều, nên 10.000 chunk khoảng 30 MB.
- Ba file `sample_*` chỉ để thử. Hãy xóa chúng khi nạp tài liệu thật.

## 5. Khi nào phải chạy lại `ingest.py`

Chạy lại khi thêm, xóa hoặc sửa file trong `data/raw/`, hoặc đổi `chunk_size`, `chunk_overlap`, `EMBED_DIM`, embedding model. Đổi key, `GEMINI_CHAT_MODEL` hay `TOP_K` thì không cần.

## 6. Kiểm tra hệ thống đúng chưa

1. Hỏi một câu chắc chắn có trong tài liệu. Câu trả lời phải có trích dẫn `[n]` trỏ đúng file.
2. Hỏi một câu không có trong tài liệu. Bot phải nói là không tìm thấy. Nếu vẫn bịa, tăng `min_score` (ví dụ `$env:MIN_SCORE = "0.45"`).
3. Chạy `pytest -q`. Test không cần key và không cần mạng.

## 7. Các tham số có thể đổi

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `GEMINI_CHAT_MODEL` | placeholder | Model sinh câu trả lời; hãy tự đặt |
| `EMBED_DIM` | 768 | Số chiều vector (đổi thì phải ingest lại) |
| `TOP_K` | 4 | Số chunk dùng cho mỗi câu hỏi |
| `MIN_SCORE` | 0.35 | Ngưỡng cosine tối thiểu; hãy hiệu chỉnh trên câu hỏi của bạn |

`chunk_size` (1000) và `chunk_overlap` (150) nằm trong `config.py`.

## 8. Xử lý sự cố

| Vấn đề | Nguyên nhân | Cách xử lý |
|---|---|---|
| "No API key found" | Cửa sổ mới, chưa chạy hàm đặt key | Chạy `use-gemini-main` |
| Vẫn lỗi 429 sau khi đổi key | Quota tính theo project | Dùng key của project khác, giảm `embed_batch_size`, hoặc ingest ít file mỗi lượt |
| 404 / model not found | Tên model sai hoặc đã ngừng | Dùng `list_models.py`; bỏ tiền tố `models/` |
| Tiếng Việt hiện lỗi trên console | Code page Windows | `$env:PYTHONUTF8 = "1"` |
| PDF trả về rỗng | PDF scan | OCR trước |
| Streamlit hiện dữ liệu cũ | Index được cache lúc khởi động | Dừng và chạy lại `streamlit run app.py` |
| "Index dim != configured dim" | Đã đổi `EMBED_DIM` hoặc model | Chạy lại `python ingest.py` |
| Hỏi nối tiếp trả lời kém | Chưa có memory hội thoại | Thêm bước viết lại câu hỏi (mục 9) |

## 9. Hạn chế và hướng mở rộng

- Chưa có memory hội thoại: mỗi câu hỏi độc lập. Hãy thêm bước dùng LLM viết lại câu hỏi nối tiếp thành câu độc lập.
- `ingest.py` xây lại toàn bộ mỗi lần và tốn lại quota embedding. Với kho lớn, hãy làm ingest tăng dần bằng manifest SHA-256.
- Chunker gộp khoảng trắng nên mất cấu trúc bảng và bố cục.
- Nếu chỉ đổi embedding model mà giữ nguyên số chiều thì không phát hiện được sai lệch; hãy lưu tên model vào metadata của index.
- Prompt injection chỉ được giảm thiểu bằng system prompt, không được loại bỏ hoàn toàn.
- Trích dẫn giúp bạn kiểm chứng, không thay thế việc kiểm chứng.
- Bước tiếp theo: đánh giá truy hồi (recall@k trên 30 đến 50 câu hỏi), hybrid BM25 + dense, re-ranking bằng cross-encoder, backend FastAPI, streaming.

## 10. Quyền riêng tư và bảo mật

- Theo hiểu biết của tôi, nội dung gửi qua free tier có thể được Google dùng để cải thiện sản phẩm. Tôi chưa xác minh điều khoản hiện hành, nên hãy tự đọc và không nạp dữ liệu bí mật.
- Giữ key trong biến môi trường. Nếu key từng bị lộ công khai, hãy xóa và tạo key mới trong AI Studio.
- `.gitignore` đã loại `index/` và các file riêng của bạn trong `data/raw/`.
