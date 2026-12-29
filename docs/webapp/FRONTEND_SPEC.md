# Thiết kế Giao diện Frontend — Light Spatial 3D & Glassmorphism

> **Định hướng thẩm mỹ:** Hiện đại · Tông sáng · Thoáng · Ít chữ · Chiều sâu **3D tinh tế** (phong cách Fintech cao cấp kiểu Stripe / Apple Light).  
> **Công nghệ giữ gọn nhẹ:** `HTML` + `Tailwind CSS (CDN)` + `Vanilla JS` + `Chart.js (CDN)` + **Three.js (CDN, lightweight WebGL 3D cluster orb — kèm fallback Canvas 2D)** — **không cần bước build**.

---

## 1. Bảng Màu & Kiểu Chữ (Light Spatial Palette)

| Vai trò | Mã màu / Giá trị | Mục đích |
| :--- | :--- | :--- |
| **Nền chính (Canvas)** | `#F5F7FB` + ambient glow `#E0F2FE` (xanh băng) & `#EDE9FE` (tím sương) | Sáng, dịu mắt trên máy chiếu, giúp card kính nổi khối rõ |
| **Bề mặt Card (Glass)** | `rgba(255, 255, 255, 0.78)` + `blur(18px)` + viền `#FFFFFF` | Tạo độ nổi 3D mềm với bóng đa lớp (`0 12px 32px rgba(15,23,42,0.06)`) |
| **Chữ chính / phụ** | `#0F172A` (Slate 900) / `#64748B` (Slate 500) | Độ tương phản cao, thoáng, sạch |
| **Màu nhấn (Primary)** | Gradient `#4F46E5` → `#0EA5E9` (Indigo → Sky) | Nút gửi, tab đang chọn, điểm sáng AI Orb |
| **Rủi ro Thấp (Safe)** | `#10B981` (nền `#ECFDF5`) | Điểm đa dạng hóa ≥ 70, mã phòng thủ |
| **Rủi ro Trung bình** | `#F59E0B` (nền `#FFFBEB`) | Điểm 45–69 |
| **Rủi ro Cao (Alert)** | `#EF4444` (nền `#FEF2F2`) | Điểm < 45, cảnh báo trùng cụm |
| **10 màu cụm 3D** | Bảng màu pastel bão hòa vừa (Indigo, Sky, Teal, Emerald, Amber, Coral, Rose, Violet, Cyan, Slate) | Dễ phân biệt 10 cụm `Ward K*=10` trên không gian sáng |

* **Font chữ:** **`Be Vietnam Pro`** (hiện đại, dấu tiếng Việt sắc nét) + **`tabular-nums`** cho mọi con số tài chính (`+31.46%`, `ρ = 0.22`).

---

## 2. Điểm Nhấn 3D Có Ý Nghĩa (Không Rối Mắt)

1. **Mạng Cụm Cổ phiếu 3D Tương tác (Live 3D Cluster Stage):**
   - Dùng `Three.js` (CDN) dựng **10 cụm cổ phiếu nổi trong không gian 3D** (các mã cùng cụm xoay quanh **hạt nhân Medoid** lớn hơn, sáng nhẹ hơn; nối đường mảnh theo độ tương quan).
   - **Tương tác thật:** Kéo chuột để xoay 360°, cuộn để zoom, rê vào hạt hiện tooltip gọn (`MBB · Cụm 6 · Ngân hàng`).
   - **Đồng bộ trực tiếp với Chatbot:** Khi người dùng hỏi `SSI, VCI, MBB`, khối 3D **tự động làm nổi bật đúng 3 mã**, vẽ **đường đỏ** giữa cặp trùng cụm (`SSI–VCI`) và **đường xanh** tới mã đề xuất phòng thủ (`TMS`, `VNM`, `VHM`).
   - *An toàn hiệu năng:* Nếu trình duyệt không hỗ trợ WebGL → tự động rơi về bản vẽ Canvas 2D có hiệu ứng xoay parallax mượt.
2. **AI Orb 3D (Logo Trợ lý):**
   - Quả cầu ánh sáng glossy gradient (pure CSS 3D) ở header; thở/xoay nhịp nhẹ khi `VAI-1.3` đang suy luận.
3. **Thẻ Kính Nổi 3D (Soft Tilt Cards):**
   - Card kết quả có bóng 2 tầng và nghiêng nhẹ `±2°` (`perspective: 900px`) khi rê chuột, mang lại cảm giác không gian hiện đại nhưng vẫn giữ đọc số cực rõ.

---

## 3. Bố Cục Hai Trạng Thái (Tối Giản — Ít Chữ)

### 3.1. Trạng thái Chào (Empty State — Ấn tượng ngay giây đầu)
```text
+-------------------------------------------------------------------+
|  [Orb 3D] RiskCopilot        ( VN100 | S&P 100 )     ● VAI-1.3    |
+-------------------------------------------------------------------+
|                                                                   |
|                 [  Khối Mạng Cụm 3D lớn, xoay êm  ]               |
|                   "Đa dạng hóa thông minh hơn"                    |
|                                                                   |
|    [Khám SSI,VCI,MBB] [Chia 50tr] [Khác nhịp MBB] [Test 2025-26]  |
|                                                                   |
|       +-------------------------------------------+               |
|       |  Hỏi về danh mục hoặc mã cổ phiếu...  [→] |               |
|       +-------------------------------------------+               |
|          Số liệu lịch sử 2022–2026 · Không phải khuyến nghị       |
+-------------------------------------------------------------------+
```
*Không có sidebar chữ dài, không có đoạn văn giới thiệu.*

### 3.2. Trạng thái Hội Thoại (Active State — Chia đôi 58% / 42%)
```text
+-------------------------------------------------------------------+
|  [Orb 3D] RiskCopilot        ( VN100 | S&P 100 )   ● VAI-1.3  [↺] |
+------------------------------------+------------------------------+
|  CỘT CHAT HYBRID (58%)             |  LIVE 3D CLUSTER STAGE (42%) |
|                                    |                              |
|  [Chip gợi ý nhanh cuộn ngang]     |  +------------------------+  |
|                                    |  |  Mạng Cụm 3D tương tác |  |
|  (User) SSI, VCI, MBB có ổn không? |  |  - Highlight SSI, VCI  |  |
|                                    |  |  - Nối đỏ cặp trùng    |  |
|  (Bot) 2–3 dòng ngắn gọn, dễ đọc.  |  |  - Kéo xoay / Zoom     |  |
|  +------------------------------+  |  |                        |  |
|  | CARD KÍNH NỔI (Gauge / Chart)|  |  |  [Tất cả] [Highlight]  |  |
|  +------------------------------+  |  +------------------------+  |
|                                    |  Chú thích 1 dòng cực gọn    |
|  [Thanh nhập Floating Pill...] [→] |  (98 mã · 10 cụm · Ward)     |
+------------------------------------+------------------------------+
```
*Trên điện thoại / màn hình hẹp:* Khối 3D thu gọn thành nút mở drawer/modal để vùng chat luôn thoáng.

---

## 4. Thiết Kế 4 Thẻ Kết Quả Trực Quan (`Ít chữ — Nhiều số to`)

| `card.type` | Thành phần chính | Yếu tố thị giác |
| :--- | :--- | :--- |
| **`portfolio_check`** | **Ring Gauge 0–100** (Đỏ/Vàng/Xanh) + 2 KPI lớn (`Số cụm`, `ρ nội bộ`) + chip cảnh báo trùng cụm + 3 chip mã gợi ý | Bấm vào chip mã gợi ý → tự hỏi tiếp hoặc highlight trên 3D |
| **`portfolio_suggest`** | **Doughnut Chart** (`Chart.js`) ở trái + bảng siêu gọn (`Mã · % · Tiền`) ở phải | Con số căn phải `tabular-nums`, badge cụm có màu trùng với khối 3D |
| **`related_stocks`** | 2 cột song song: **Cùng nhịp** vs **Khác nhịp (Phòng thủ)** | Thanh ngang mảnh biểu diễn hệ số $\rho$ và khoảng cách $d$ |
| **`backtest_compare`** | **Smooth Line Chart** (`Chart.js`) 3 đường (`Bạn`, `Medoid Inv-Vol`, `Thị trường`) + 3 ô KPI nhỏ (`Lợi suất`, `Sharpe`, `MDD`) | Vùng tô gradient mờ dưới đường `Medoid Inv-Vol` |

---

## 5. Quy Tắc Tinh Gọn UX
- **Header 1 dòng** duy nhất (chiều cao `64px`), nổi dạng glass pill.
- **Mặc định ít chữ:** Không hiển thị đoạn disclaimer dài; đặt 1 dòng mảnh mờ `11px` ở đáy.
- **Nút chuyển `[VN100 | S&P 100]`:** Chuyển tức thì cả màu chấm, nhãn cụm trên **Khối 3D**, 4 nút gợi ý nhanh và dữ liệu API.
- **Trạng thái tải:** AI Orb đập nhịp + 3 chấm sóng mờ (skeleton nhẹ), không dùng popup xoay thô.
- **Reset nhanh (`↺`):** Quay về Màn hình Chào 3D ban đầu — rất tiện khi chuyển lượt demo trước hội đồng.
