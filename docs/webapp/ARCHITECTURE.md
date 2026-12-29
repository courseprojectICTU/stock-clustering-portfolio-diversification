# Kiến trúc Ứng dụng: Chatbot Trợ lý Đầu tư Giảm Rủi ro Tài chính

> **Phiên bản:** 1.0  
> **Ngày lập:** 2026-12-29  
> **Mục tiêu:** Xây dựng web app đồ án môn học nhẹ, triển khai nhanh, tách bạch **Backend** và **Frontend**, deploy **100% lên Cloudflare bằng `wrangler`** (không cần Render, không bị ngủ đông khi demo).

---

## 1. Lựa chọn Công nghệ (Tech Stack)

| Tầng | Công nghệ | Lý do chọn |
| :--- | :--- | :--- |
| **Offline ML Pipeline** | Python Notebooks (`02` → `09`) + script xuất JSON | Giữ nguyên kết quả phân cụm `VN100` và `S&P 100` đã chạy sạch, không cần chạy lại `scikit-learn`/`scipy` trên server |
| **Backend (API & LLM)** | **Cloudflare Workers** + **TypeScript** + **Hono** (nhẹ ~12KB) | Tách biệt rõ route API, xử lý tra cứu ma trận $98 \times 98$ chỉ mất vài ms, hỗ trợ `wrangler secret` an toàn |
| **Mô hình Ngôn ngữ (LLM)** | **Viettel AI `VAI-1.3`** (qua `fetch` REST API) | Tối ưu tiếng Việt tự nhiên, hỗ trợ function calling / JSON schema; có **fallback** theo luật nếu thiếu key hoặc API lỗi |
| **Frontend (UI)** | **HTML + Tailwind CSS (CDN) + Vanilla JS + Chart.js (CDN)** | Không cần bước build React/Vite nặng nề, mở là sửa được ngay, tải siêu nhanh qua Cloudflare Static Assets |
| **Deploy & Hosting** | **Cloudflare Workers with Static Assets (`wrangler`)** | 1 dự án, 1 lệnh `wrangler deploy`, chung origin nên **không dính lỗi CORS** |
| **Dữ liệu Serving** | JSON tĩnh được build từ `data/processed/` & `data/processed_sp100/` | Nhẹ (chỉ vài trăm KB – ~1–2 MB), không cần thuê database |

---

## 2. Sơ đồ Kiến trúc Tổng thể

```mermaid
flowchart LR
    subgraph Offline["1. Offline Pipeline (Local)"]
        NB["Notebooks 02 -> 09<br/>(VN100 & SP100)"]
        CSV["data/processed/<br/>data/processed_sp100/"]
        EXP["scripts/export_webapp_data.py"]
        NB --> CSV --> EXP
    end

    subgraph CF["2. Cloudflare (1 lệnh: wrangler deploy)"]
        JSON["Static JSON Bundles<br/>(vn100.json, sp100.json)"]
        FE["Frontend Static Assets<br/>(index.html, app.js, styles.css)"]
        BE["Worker Backend (Hono + TS)<br/>/api/*"]
        EXP --> JSON
        JSON --> BE
        FE <-->|REST JSON| BE
    end

    subgraph External["3. External LLM"]
        VAI["Viettel AI VAI-1.3 API"]
    end

    User["Người dùng / Giảng viên"] <--> FE
    BE <-->|"fetch + VAI_API_KEY"| VAI
```

### Nguyên tắc "Chống bịa số liệu" (Grounding)
1. **LLM (`VAI-1.3`) KHÔNG tự tính toán** và không tự nhớ dữ liệu cổ phiếu.
2. Mọi chỉ số (tương quan Pearson, khoảng cách Mantegna, cụm `Ward K*=10`, mã `Medoid`, tỷ trọng `Inverse-Volatility`, `Sharpe`, `Max Drawdown`) đều được **Worker Backend tính toán trực tiếp** từ dữ liệu JSON của dự án.
3. LLM chỉ làm 2 việc:
   - Hiểu câu hỏi tiếng Việt → chọn đúng 1 trong 4 tool phân tích.
   - Đọc kết quả JSON thật từ Backend → diễn giải lại ngắn gọn, dễ hiểu kèm cảnh báo rủi ro.

---

## 3. Cấu trúc Thư mục Đề xuất (`webapp/`)

Giữ nguyên toàn bộ cấu trúc nghiên cứu hiện tại ở thư mục gốc và chỉ thêm thư mục `webapp/` độc lập:

```text
stock-clustering-portfolio-diversification/
├── data/                         # Dữ liệu hiện có (KHÔNG chỉnh sửa)
│   ├── metadata/
│   ├── processed/                # Kết quả VN100
│   └── processed_sp100/          # Kết quả S&P 100
│
├── webapp/
│   ├── scripts/
│   │   └── export_data.py        # Chuyển CSV/JSON từ data/ -> src/data/*.json
│   ├── public/                   # FRONTEND (Cloudflare Static Assets)
│   │   ├── index.html            # Giao diện chính (Hybrid: Chat + Card trực quan)
│   │   ├── app.js                # Gọi API, render chat, Quick Prompts, Chart.js
│   │   └── styles.css            # Tinh chỉnh giao diện tối giản
│   ├── src/                      # BACKEND (Cloudflare Worker - TypeScript)
│   │   ├── index.ts              # Entry point Hono + định tuyến /api/*
│   │   ├── types.ts              # Kiểu dữ liệu Request / Response / Dataset
│   │   ├── data/                 # JSON sinh tự động bởi export_data.py
│   │   │   ├── vn100.json
│   │   │   └── sp100.json
│   │   ├── services/
│   │   │   ├── analytics.ts      # 4 hàm lõi: check, suggest, related, backtest
│   │   │   ├── dataLoader.ts     # Nạp & cache dữ liệu VN100 / SP100
│   │   │   └── vaiClient.ts      # Gọi VAI-1.3 (tool calling + giải thích + fallback)
│   │   └── prompts/
│   │       └── systemPrompt.ts   # Ràng buộc vai trò, ngôn ngữ & guardrail từ chối dự đoán giá
│   ├── wrangler.jsonc            # Cấu hình Worker + Static Assets + env vars
│   ├── package.json
│   ├── tsconfig.json
│   └── .dev.vars.example         # Mẫu biến môi trường local (KHÔNG commit key thật)
```

---

## 4. Biến Môi trường & Bảo mật

| Biến | Nơi lưu | Ý nghĩa |
| :--- | :--- | :--- |
| `VAI_API_KEY` | `wrangler secret put VAI_API_KEY` (prod) / `.dev.vars` (local) | Khóa API Viettel AI `VAI-1.3` — **tuyệt đối không đưa vào Frontend hoặc commit Git** |
| `VAI_BASE_URL` | `wrangler.jsonc` (`vars`) | `https://viettelai.vn/model-as-a-service/v1` (gọi `/chat/completions`, chuẩn OpenAI-compatible) |
| `VAI_MODEL` | `wrangler.jsonc` (`vars`) | `VAI-1.3` |

### Quy tắc Guardrail (An toàn nội dung)
- Từ chối lịch sự nếu người dùng hỏi: *"Ngày mai mã X tăng hay giảm?"*, *"Giá mục tiêu tháng sau"*, *"Tin tức vĩ mô hôm nay"*.
- Mọi phản hồi phân tích phải gắn thông điệp: *“Dữ liệu phân tích dựa trên lịch sử (`2022–2026`), chỉ phục vụ mục đích học thuật và hỗ trợ giảm rủi ro tập trung, không phải khuyến nghị đầu tư.”*

---

## 5. Lệnh Vận hành Dự kiến

```bash
# 1. Xuất dữ liệu mới nhất từ data/processed* sang JSON cho Worker
python webapp/scripts/export_data.py

# 2. Chạy thử toàn bộ Backend + Frontend tại local
cd webapp
npm install
npx wrangler dev

# 3. Đưa API key thật lên Cloudflare (chỉ làm 1 lần)
npx wrangler secret put VAI_API_KEY

# 4. Deploy toàn bộ lên Cloudflare
npx wrangler deploy
```
