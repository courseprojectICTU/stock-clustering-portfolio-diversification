# Đặc tả Dữ liệu & API Backend (Cloudflare Worker)

Tài liệu này định nghĩa chính xác nguồn dữ liệu đầu vào từ dự án hiện có, các REST API của Backend và 4 Function Tools kết nối với **Viettel AI `VAI-1.3`**.

---

## 1. Ánh xạ Dữ liệu từ Repository sang JSON Serving

Script `webapp/scripts/export_data.py` sẽ đọc các file có sẵn (giữ nguyên cả 2 thị trường `vn100` và `sp100`):

| Nguồn VN100 (`data/`) | Nguồn S&P 100 (`data/`) | Trường trong `vn100.json` / `sp100.json` |
| :--- | :--- | :--- |
| `metadata/vn100_symbols.csv` | `metadata/sp100_symbols.csv` | `symbolsMeta`: tên, ngành ICB/GICS |
| `processed/train/train_clusters_optimal.csv` | `processed_sp100/train/train_clusters_optimal.csv` | `clusters`: mapping `symbol -> cluster_id`, cờ `medoid` |
| `processed/train/cluster_icb_mapping.csv` | `processed_sp100/train/cluster_icb_mapping.csv` | `clusterInfo`: ngành chiếm ưu thế, độ tinh khiết (`purity`) |
| `processed/train/train_correlation_matrix.csv` | `processed_sp100/train/train_correlation_matrix.csv` | `corrMatrix`: ma trận tương quan Pearson (làm tròn 4 số lẻ cho nhẹ) |
| `processed/train/train_mantegna_distance_matrix.csv` | `processed_sp100/train/train_mantegna_distance_matrix.csv` | `distMatrix`: ma trận khoảng cách Mantegna (4 số lẻ) |
| `processed/train/train_log_returns.csv` | `processed_sp100/train/train_log_returns.csv` | `trainStats`: biến động năm hóa (`volatility`), lợi suất TB, giá gần nhất để tính Inverse-Volatility |
| `processed/test/test_log_returns.csv` | `processed_sp100/test/test_log_returns.csv` | `testDates` & `testReturns`: chuỗi lợi suất giai đoạn Test (`2025–2026`) để vẽ biểu đồ backtest |
| `processed/test/nb08_backtest_metrics.csv` | `processed_sp100/test/nb08_backtest_metrics.csv` | `benchmarkMetrics`: kết quả chuẩn (`Medoid Inv-Vol`, `EW`, `Monte Carlo`) |
| `processed/train/nb06_summary.json` | `processed_sp100/train/nb06_summary.json` | `modelMeta`: `linkage`, `k_optimal`, `silhouette` |

> **Lưu ý tối ưu dung lượng:** Chỉ giữ `test_log_returns` (không nhúng cả `adj_close` đầy đủ) và làm tròn số thực 4–5 chữ số thập phân để tổng kích thước mỗi file JSON luôn nhẹ (an toàn trong giới hạn bundle của Cloudflare Workers).

---

## 2. Danh sách REST API Endpoints

Tất cả endpoint trả về `application/json`, nhận tham số thị trường `market: "vn100" | "sp100"` (mặc định `"vn100"`).

### 2.1. `GET /api/health`
Kiểm tra trạng thái Worker và dữ liệu.
```json
{
  "ok": true,
  "markets": ["vn100", "sp100"],
  "llmConfigured": true
}
```

### 2.2. `GET /api/meta?market=vn100`
Trả danh sách mã cổ phiếu (để Frontend làm autocomplete / gợi ý), danh sách cụm và thống kê mô hình.
```json
{
  "market": "vn100",
  "kOptimal": 10,
  "linkage": "Ward",
  "symbolCount": 98,
  "symbols": [
    { "symbol": "MBB", "clusterId": 6, "sector": "Ngân hàng", "isMedoid": true, "volatility": 0.2412 }
  ],
  "clusters": [
    { "clusterId": 6, "size": 10, "medoid": "MBB", "dominantSector": "Ngân hàng", "purity": 1.0 }
  ]
}
```

### 2.3. `POST /api/check-portfolio`
Chấm điểm đa dạng hóa và phát hiện rủi ro trùng cụm.
* **Request:**
```json
{
  "market": "vn100",
  "holdings": [
    { "symbol": "SSI", "weight": 0.4 },
    { "symbol": "VCI", "weight": 0.3 },
    { "symbol": "MBB", "weight": 0.3 }
  ]
}
```
*(Nếu không truyền `weight`, mặc định chia đều.)*
* **Response:**
  * `diversificationScore`: điểm `0–100` (dựa trên số cụm phân biệt & tương quan cặp có trọng số)
  * `riskLevel`: `"Thấp"` | `"Trung bình"` | `"Cao"`
  * `avgPairwiseCorr`: tương quan trung bình nội bộ danh mục
  * `duplicateClusters`: danh sách cụm bị dồn nhiều mã (`SSI`, `VCI`)
  * `warnings`: mảng cảnh báo ngắn gọn bằng tiếng Việt
  * `suggestedAdditions`: Top 3 mã `Medoid` từ các cụm chưa có mặt và có tương quan thấp nhất

### 2.4. `POST /api/suggest-portfolio`
Gợi ý danh mục phân tán rủi ro theo ngân sách.
* **Request:**
```json
{
  "market": "vn100",
  "budget": 50000000,
  "numStocks": 5,
  "strategy": "inv_vol"
}
```
* **Response:**
  * `allocations`: mảng gồm `symbol`, `clusterId`, `sector`, `weight`, `amount`, `volatility`, `corrToAvg`
  * `avgPairwiseCorr`: tương quan trung bình danh mục gợi ý
  * `expectedComparison`: so sánh nhanh với `VN100 Equal-Weight` và `Medoid Inv-Vol` (số liệu từ `nb08`)

### 2.5. `GET /api/related-stocks?market=vn100&symbol=MBB&top=5`
Tìm mã **sinh đôi** (tương quan cao, khoảng cách Mantegna nhỏ) và mã **đối lập/độc lập** (giúp phòng thủ/giảm rủi ro).
* **Response:**
  * `target`: thông tin mã gốc (`symbol`, `clusterId`, `sector`, `isMedoid`)
  * `mostSimilar`: Top `N` mã có khoảng cách `d` nhỏ nhất (kèm `sameCluster`, `sameSector`)
  * `leastCorrelated`: Top `N` mã có khoảng cách `d` lớn nhất (đề xuất ghép cặp giảm rủi ro)

### 2.6. `POST /api/backtest`
So sánh danh mục người dùng với các danh mục chuẩn trong giai đoạn Out-of-Sample (`2025–2026`).
* **Request:**
```json
{
  "market": "vn100",
  "holdings": [
    { "symbol": "SSI", "weight": 0.5 },
    { "symbol": "MBB", "weight": 0.5 }
  ]
}
```
* **Response:**
  * `dates`: danh sách ngày
  * `userCurve`: đường cong vốn chuẩn hóa gốc `100`
  * `medoidInvVolCurve`: đường cong vốn danh mục `Medoid Inv-Vol`
  * `marketEqualWeightCurve`: đường cong vốn toàn rổ thị trường
  * `metrics`: bảng `cumulativeReturn`, `annualizedVolatility`, `sharpe`, `maxDrawdown`

### 2.7. `POST /api/chat`
Endpoint chính cho **Chatbot Trợ lý Đầu tư Giảm Rủi ro Tài chính**.
* **Request:**
```json
{
  "market": "vn100",
  "message": "Tôi đang cầm SSI, VCI, MBB thì có rủi ro trùng lặp không?",
  "history": []
}
```
* **Response:**
```json
{
  "reply": "Danh mục của bạn đang tập trung rủi ro ở cặp SSI và VCI...",
  "intent": "check_portfolio",
  "usedLlm": true,
  "cards": [
    {
      "type": "portfolio_check",
      "data": { "...": "kết quả thật từ analytics.ts" }
    }
  ],
  "disclaimer": "Phân tích dựa trên dữ liệu lịch sử 2022–2026, không phải khuyến nghị đầu tư."
}
```

---

## 3. Đặc tả 4 Function Tools cho `VAI-1.3`

Worker gọi endpoint `POST https://viettelai.vn/model-as-a-service/v1/chat/completions` (chuẩn OpenAI-compatible, `model: "VAI-1.3"`, header `Authorization: Bearer ${VAI_API_KEY}`) và truyền danh sách tool sau:

| Tên Tool | Tham số chính | Ánh xạ hàm nội bộ |
| :--- | :--- | :--- |
| `check_portfolio` | `market`, `symbols[]`, `weights[]?` | `analytics.checkPortfolio()` |
| `suggest_portfolio` | `market`, `budget`, `numStocks` (`3..10`) | `analytics.suggestPortfolio()` |
| `find_related_stocks` | `market`, `symbol`, `top` (`3..10`) | `analytics.findRelatedStocks()` |
| `compare_backtest` | `market`, `symbols[]`, `weights[]?` | `analytics.compareBacktest()` |

### Cơ chế Fallback An toàn (Rất hữu ích khi demo)
Nếu `VAI_API_KEY` chưa cấu hình hoặc API tạm thời chậm/lỗi:
- Worker tự động chạy **bộ phân loại từ khóa nhẹ (rule-based)** + bóc tách mã cổ phiếu hợp lệ bằng regex đối chiếu với danh sách `symbolsMeta`.
- Vẫn gọi đúng hàm `analytics.*`, trả về thẻ trực quan (`cards`) đầy đủ và câu giải thích mẫu chuẩn xác. → **Không bao giờ bị "chết đứng" lúc thuyết trình.**
