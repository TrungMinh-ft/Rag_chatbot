# Giới thiệu về RAG (Retrieval-Augmented Generation)

## RAG là gì?

RAG (sinh văn bản có tăng cường truy hồi) là kỹ thuật kết hợp bước tìm kiếm với mô hình ngôn ngữ. Thay vì để mô hình trả lời theo trí nhớ, hệ thống trước tiên truy hồi các đoạn liên quan từ bộ tài liệu, sau đó yêu cầu mô hình chỉ trả lời dựa trên các đoạn đó. Cách này giảm hiện tượng bịa thông tin và cho phép mô hình làm việc với tài liệu riêng tư hoặc mới cập nhật.

## Quy trình

Một pipeline RAG cơ bản gồm bảy giai đoạn: nạp tài liệu, cắt chunk, embedding, lập chỉ mục, truy hồi, dựng prompt và sinh câu trả lời.

1. Nạp tài liệu: đọc các file PDF, văn bản và Markdown, giữ metadata như tên file và số trang để trích dẫn.
2. Cắt chunk: chia văn bản dài thành các đoạn khoảng 800 đến 1200 ký tự, overlap 10 đến 20 phần trăm. Chunk quá lớn làm loãng ngữ nghĩa, chunk quá nhỏ làm mất ngữ cảnh.
3. Embedding: chuyển mỗi chunk thành một vector. Tài liệu và câu hỏi dùng hai task type khác nhau: RETRIEVAL_DOCUMENT cho chunk và RETRIEVAL_QUERY cho câu hỏi.
4. Lập chỉ mục: lưu các vector đã chuẩn hóa L2 để cosine similarity bằng tích vô hướng.
5. Truy hồi: embedding câu hỏi rồi lấy top-k chunk giống nhất, loại các chunk có điểm thấp hơn ngưỡng tối thiểu.
6. Dựng prompt: đưa các chunk đã truy hồi và câu hỏi vào một prompt, yêu cầu mô hình dẫn nguồn dạng [n].
7. Sinh câu trả lời: gọi mô hình ngôn ngữ với temperature thấp, ví dụ 0.2.

## Đánh giá

Đo truy hồi bằng recall@k và MRR trên một tập nhỏ 30 đến 50 cặp câu hỏi và đoạn chứa đáp án. Đo phần sinh bằng faithfulness: mọi khẳng định trong câu trả lời có xuất hiện trong ngữ cảnh đã truy hồi không? Chỉ tinh chỉnh chunk size, top-k và ngưỡng điểm sau khi đã có cách đo.

## Các vấn đề thường gặp

- PDF scan không có text layer, cần OCR trước khi nạp.
- Đổi embedding model hoặc số chiều vector thì phải xây lại index.
- Câu hỏi nối tiếp như "còn cái thứ hai thì sao?" truy hồi kém nếu chưa được viết lại thành câu hỏi độc lập.
- Tài liệu có thể chứa prompt injection, nên system prompt phải coi văn bản truy hồi là dữ liệu, không phải mệnh lệnh.
