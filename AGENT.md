# AGENT.md - Bộ nhớ dự án: Phân nhóm cổ phiếu phục vụ đa dạng hóa danh mục đầu tư

> **Phiên bản:** 2.2  
> **Cập nhật lần cuối:** 2026-12-29  
> **Môn học:** Học máy (Machine Learning) - Học kỳ 7  
> **Quy mô nhóm:** 2 thành viên  
> **Thời gian thực hiện:** 2 tháng (~8 tuần)  
> **Trạng thái:** Hoàn tất tinh gọn & chạy sạch toàn bộ chuỗi Notebook `02` → `09` cho cả **VN100** và **SP100** (`8/8` notebooks `exit=0`), đã dọn sạch `scripts/` và dữ liệu cũ — Sẵn sàng đồng bộ lại Báo cáo LaTeX nếu cần

---

## 1. Tổng quan đề tài (Project Overview)

- **Tên đề tài:** Phân nhóm cổ phiếu theo mức độ đồng biến động giá phục vụ đa dạng hóa danh mục đầu tư (Stock Clustering Based on Price Co-movement for Portfolio Diversification).
- **Thị trường mục tiêu:** Chứng khoán Việt Nam — Rổ chỉ số **VN100** (HOSE).
- **Khung thời gian thu thập dữ liệu thô:** **01/01/2022 đến 23/10/2026** (~5 năm, trải qua đầy đủ các pha thị trường: Downtrend 2022, Tích lũy 2023, Phục hồi 2024–2026).
- **Mục tiêu chính:**
  1. Nghiên cứu và hiện thực hóa kỹ thuật phân cụm phân cấp gộp (**Agglomerative Hierarchical Clustering**) với 4 tiêu chí liên kết: *Single*, *Complete*, *Average*, và *Ward*.
  2. Sử dụng độ đo khoảng cách dựa trên hệ số tương quan lợi suất logarit giữa các chuỗi cổ phiếu (**Mantegna Correlation Distance Metric**).
  3. Thu thập toàn bộ dữ liệu thô (OHLCV) của các mã thuộc VN100 vào `data/raw/` qua `vnstock3`, kèm metadata nhóm ngành ICB vào `data/metadata/`.
  4. Xác định số cụm tối ưu $k$ thông qua cắt Dendrogram và **Silhouette Score**, so sánh đối chứng với thuật toán **K-Means** trên không gian đặc trưng rút gọn bằng **PCA**.
  5. Đánh giá độ ổn định của các cụm qua các giai đoạn thời gian (Temporal Stability) bằng chỉ số **Adjusted Rand Index (ARI)**.
  6. Đối chiếu cụm học được với phân ngành thực tế của doanh nghiệp (ICB / GICS sector).
  7. Xây dựng bài toán ứng dụng: Xây dựng và đánh giá danh mục đầu tư đa dạng hóa (chọn đại diện mỗi cụm) so sánh với danh mục chọn ngẫu nhiên / trọng số đều (Equal-weighted) qua các chỉ số tài chính (Sharpe Ratio, Volatility, Maximum Drawdown).

---

## 2. Cơ sở lý thuyết & Công thức toán học (Mathematical Foundations)

### 2.1. Chuỗi lợi suất logarit (Log Returns)
Với $P_{i, t}$ là giá đóng cửa điều chỉnh (Adjusted Close) của cổ phiếu $i$ tại ngày giao dịch $t$:
$$r_{i, t} = \ln\left(\frac{P_{i, t}}{P_{i, t-1}}\right)$$

### 2.2. Ma trận tương quan & Độ đo khoảng cách tương quan (Correlation Distance)
Hệ số tương quan Pearson giữa hai chuỗi lợi suất của cổ phiếu $i$ và $j$:
$$\rho_{i, j} = \frac{\sum_{t=1}^T (r_{i,t} - \bar{r}_i)(r_{j,t} - \bar{r}_j)}{\sqrt{\sum_{t=1}^T (r_{i,t} - \bar{r}_i)^2 \sum_{t=1}^T (r_{j,t} - \bar{r}_j)^2}}$$

Để thỏa mãn các tiên đề của không gian metric (đặc biệt là bất đẳng thức tam giác theo chuẩn Mantegna 1999):
$$d(i, j) = \sqrt{2(1 - \rho_{i, j})}$$
*Ghi chú:* Giá trị $d(i, j) \in [0, 2]$. Khi $\rho = 1 \Rightarrow d = 0$; khi $\rho = 0 \Rightarrow d = \sqrt{2}$; khi $\rho = -1 \Rightarrow d = 2$.

### 2.3. Các tiêu chí liên kết (Linkage Criteria) trong Agglomerative Clustering
- **Single Linkage:** $D(A, B) = \min \{d(x, y) : x \in A, y \in B\}$
- **Complete Linkage:** $D(A, B) = \max \{d(x, y) : x \in A, y \in B\}$
- **Average Linkage (UPGMA):** $D(A, B) = \frac{1}{|A||B|} \sum_{x \in A} \sum_{y \in B} d(x, y)$
- **Ward's Linkage:** Tối thiểu hóa tổng phương sai nội cụm khi gộp 2 cụm:
  $$\Delta ESS_{AB} = \frac{|A| \cdot |B|}{|A| + |B|} \|\mu_A - \mu_B\|^2$$

### 2.4. Phương pháp đối chứng (Benchmark Algorithm)
- **PCA (Principal Component Analysis):** Giảm chiều không gian chuỗi lợi suất hoặc các đặc trưng thống kê (Volatility, Beta, Skewness, Kurtosis) xuống $p$ thành phần chính giải thích $\ge 80\%$ phương sai.
- **K-Means Clustering:** Tối ưu hóa hàm mục tiêu $J = \sum_{k=1}^K \sum_{x \in C_k} \|x - \mu_k\|^2$ trên không gian PCA.

### 2.5. Chỉ số đánh giá (Evaluation Metrics)
1. **Silhouette Coefficient:** Đo lường độ gắn kết nội cụm so với độ tách biệt ngoại cụm ($s(i) = \frac{b(i) - a(i)}{\max(a(i), b(i))}$).
2. **Cophenetic Correlation Coefficient (CCC):** Đo mức độ bảo toàn khoảng cách gốc trên Dendrogram.
3. **Adjusted Rand Index (ARI):**
   - Đo lường mức độ đồng thuận giữa 2 phân cụm qua 2 khoảng thời gian (Cluster Stability: $T_1$ vs $T_2$).
   - Đo lường mức độ tương đồng giữa phân cụm học máy với phân loại ngành thực tế (Cluster vs Industry Sectors).
4. **Chỉ số đánh giá danh mục (Portfolio Metrics):**
   - Lợi suất kỳ vọng danh mục: $R_p = \mathbf{w}^T \boldsymbol{\mu}$
   - Độ biến động danh mục (Volatility): $\sigma_p = \sqrt{\mathbf{w}^T \boldsymbol{\Sigma} \mathbf{w}}$
   - Tỷ số Sharpe (Sharpe Ratio): $S_p = \frac{R_p - R_f}{\sigma_p}$
   - Mức sụt giảm tối đa (Maximum Drawdown - MDD).

---

## 3. Kiến trúc dự án & Cấu trúc thư mục (Project Structure)

```text
stock-clustering-portfolio-diversification/
│
├── AGENT.md                       # Bộ nhớ dự án & hướng dẫn AI/Developer
├── README.md                      # Giới thiệu dự án vắn tắt
├── requirements.txt               # Các thư viện Python phụ thuộc
├── .gitignore                     # Cấu hình bỏ qua file nhị phân, dữ liệu tạm
│
├── docs/                          # Tài liệu môn học, báo cáo, đề bài
│   ├── detai.txt                  # Yêu cầu gốc của đề tài
│   ├── theory_notes.md            # Ghi chú cơ sở toán học & tài liệu tham khảo
│   └── report_outline.md          # Đề cương báo cáo tiểu luận
│
├── data/                          # Dữ liệu phục vụ nghiên cứu
│   ├── raw/                       # Dữ liệu giá đóng cửa thô VN100 (CSV)
│   ├── raw_sp100/                 # Dữ liệu giá đóng cửa thô S&P 100 (CSV)
│   ├── processed/                 # Dữ liệu sạch VN100, train/ và test/
│   │   ├── train/                 # Dữ liệu Train (2022–2024): giá, lợi suất, mantegna, clusters, nb06/nb07 json
│   │   └── test/                  # Dữ liệu Test (2025–2026): giá, lợi suất, backtest, nb08/nb09 json
│   ├── processed_sp100/           # Dữ liệu sạch S&P 100, train/ và test/ (cấu trúc tương tự)
│   └── metadata/                  # vn100_symbols.csv, sp100_symbols.csv
│
├── notebooks/                     # Mã nguồn thực nghiệm duy nhất (đều hỗ trợ DATASET = "VN100" | "SP100")
│   ├── 02_data_preprocessing.ipynb      # Tiền xử lý, lọc độ bao phủ >= 90%, khử ngày nghỉ, ffill
│   ├── 03_feature_extraction_returns.ipynb # Chuyển giá điều chỉnh -> lợi suất logarit
│   ├── 04_train_test_split.ipynb        # Chia Train/Test theo thời gian hoặc tỷ lệ
│   ├── 05_correlation_distance.ipynb    # Ma trận tương quan Pearson & khoảng cách Mantegna (kiểm chứng 4 tính chất)
│   ├── 06_algorithm_selection_hierarchical_vs_kmeans.ipynb # Gộp chọn Top-Down vs Bottom-Up, 4 Linkages, Dendrogram, CCC, K*, Sorted Clustermap -> nb06_summary.json
│   ├── 07_stability_and_sector.ipynb    # Độ ổn định liên năm (ARI) & đối chiếu phân ngành (Purity, ARI) -> nb07_stability_summary.json
│   ├── 08_portfolio_backtest.ipynb      # Chọn đại diện Medoid/MaxSharpe, tỷ trọng EW/Inv-Vol & Backtest vs 1.000 Monte Carlo -> nb08_summary.json
│   └── 09_kmeans_pca_comparison.ipynb   # Đối chứng K-Means trên PCA (5D & 80%) vs Bottom-Up Ward -> nb09_kmeans_summary.json
│
├── src/                           # Chỉ giữ mã nguồn cào dữ liệu & data_loader (đã bỏ thư mục scripts/)
│   ├── __init__.py
│   ├── data_loader.py             # Tải dữ liệu (vnstock / yfinance)
│   ├── crawl_vn100.py             # Script cào dữ liệu thô VN100
│   └── crawl_sp100.py             # Script cào dữ liệu thô S&P 100
│
├── reports/                       # Báo cáo kết quả chạy và hình ảnh xuất bản
│   ├── figures/                   # Toàn bộ biểu đồ PNG (hậu tố _vn100.png / _sp100.png)
│   ├── VN100_Pipeline_Execution_Report.md
│   └── SP100_Pipeline_Execution_Report.md
│
└── tests/                         # Unit tests kiểm tra tính chính xác của hàm
    ├── test_metrics.py
    └── test_clustering.py
```

---

## 4. Kế hoạch thực hiện 8 tuần & Phân công nhiệm vụ (Roadmap & WBS)

| Tuần | Giai đoạn | Nhiệm vụ chính | Người phụ trách | Sản phẩm đầu ra |
| :--- | :--- | :--- | :--- | :--- |
| **T1 - T2** | **Phase 1: Khởi động & Thu thập dữ liệu** | - Xây dựng pipeline tải giá (50–100 mã VN100/S&P 100, 2–3 năm).<br>- Tiền xử lý, kiểm tra dữ liệu thiếu, tính log-returns.<br>- Lập bảng metadata ánh xạ mã cổ phiếu - nhóm ngành. | **Thành viên 1 & 2** | `data/raw/`, `data/processed/`, Notebook `01` |
| **T3 - T4** | **Phase 2: Xây dựng khoảng cách & Phân cụm phân cấp** | - Xây dựng ma trận tương quan & khoảng cách Mantegna.<br>- Thực nghiệm Agglomerative với 4 linkage: Single, Complete, Average, Ward.<br>- Trực quan hóa Dendrogram & Clustermap.<br>- Xác định số cụm tối ưu $k$ qua Silhouette Score. | **Thành viên 1** | Notebook `02`, `03`, module `clustering.py` |
| **T5** | **Phase 3: Đối chứng PCA + K-Means** | - Thực hiện PCA trích xuất đặc trưng từ chuỗi lợi suất/chỉ số thống kê.<br>- Huấn luyện K-Means, vẽ biểu đồ cụm trên không gian 2D/3D PCA.<br>- So sánh Silhouette và cấu trúc cụm với Hierarchical Clustering. | **Thành viên 2** | Notebook `04` |
| **T6** | **Phase 4: Đánh giá độ ổn định & Phân tích ngành** | - Chia dữ liệu thành các khung thời gian (rolling / sub-periods), đo ARI.<br>- Đối chiếu phân cụm với phân ngành ICB/GICS (Confusion Matrix, ARI/NMI). | **Thành viên 1** | Notebook `05`, module `evaluation.py` |
| **T7** | **Phase 5: Ứng dụng Đa dạng hóa danh mục** | - Chọn danh mục đại diện: 1 mã/cụm (chọn mã min volatility hoặc max Sharpe).<br>- So sánh với Benchmark (Random Portfolios 1000 mẫu & Equal-Weighted).<br>- Backtest hiệu suất: Cumulative Returns, Sharpe Ratio, Max Drawdown. | **Thành viên 2** | Notebook `06`, module `portfolio.py` |
| **T8** | **Phase 6: Hoàn thiện báo cáo & Slide bảo vệ** | - Tổng hợp toàn bộ kết quả, biểu đồ chất lượng cao vào báo cáo.<br>- Viết báo cáo tiểu luận hoàn chỉnh và slide thuyết trình.<br>- Rà soát mã nguồn, kiểm thử tái lập (reproducibility). | **Cả nhóm** | `reports/final_report.pdf`, slide bảo vệ |

---

## 5. Quy tắc phát triển & Tiêu chuẩn học máy (ML Best Practices)

Tuân thủ nghiêm ngặt kỹ năng `ml-best-practices`:
1. **Storytelling qua Notebooks:** Mọi cell mã nguồn phân tích phải đi kèm ít nhất một cell Markdown giải thích ý nghĩa kinh tế/tài chính và kết luận thống kê.
2. **Xử lý chuỗi thời gian chặt chẽ (Temporal Discipline):**
   - Không được xáo trộn ngẫu nhiên dữ liệu chuỗi thời gian (No random shuffle).
   - Khi chia tập thời gian để kiểm định độ ổn định (Stability Test), luôn chia theo thứ tự thời gian (Chronological Split: ví dụ Năm 1 vs Năm 2, hoặc Bull Market vs Bear Market).
3. **Tính toán ma trận tương quan:** Luôn kiểm tra tính xác định dương (Positive Semi-Definite) của ma trận tương quan/hiệp phương sai.
4. **Reproducibility:** Mọi thuật toán ngẫu nhiên (K-Means, PCA solver, Monte Carlo Random Portfolios) phải gán `random_state=42`.
5. **Tiêu chuẩn Code:**
   - Đặt type hint đầy đủ trong các hàm thuộc `src/`.
   - Viết docstring giải thích tham số đầu vào, đầu ra, công thức toán sử dụng.
   - Thư viện trực quan hóa: ưu tiên `seaborn` và `matplotlib` cho ấn bản in ấn/báo cáo; có thể dùng `plotly` cho dashboard/tương tác.

---

## 6. Lời khuyên và Chỉ dẫn dành cho AI Pair-Programming

- Khi làm việc với người dùng, luôn giao tiếp bằng **Tiếng Việt có dấu**, phong cách mạch lạc, học thuật nhưng thực tế.
- Khi viết, biên tập hoặc rà soát nội dung báo cáo tiểu luận, kích hoạt skill dự án [`.agents/skills/ictu-ml-report-writer/SKILL.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/.agents/skills/ictu-ml-report-writer/SKILL.md) (kết hợp văn phong sinh viên CNTT của tác giả với `Humanizer-VietAcademic` và `Vietnamizer`).
- Tạo đường dẫn nhấp được (clickable links) theo định dạng markdown `file:///path/to/file` cho mọi file và ký hiệu hàm/class.
- Luôn kiểm tra tính khả thi của dữ liệu tài chính (Yahoo Finance API `yfinance` hoặc `vnstock` cho chứng khoán Việt Nam).
- Ưu tiên tính tái lập và giải thích rõ ràng từng quyết định lựa chọn siêu tham số (như ngưỡng cắt dendrogram $k$, linkage criterion).

---

## 7. Nhật ký các phiên làm việc (Session Logs & Handover)

### Phiên 1 (2026-10-27) - Khởi động dự án, Pipeline thu thập & Thu thập hoàn tất 100 mã VN100
- **Trạng thái:** Hoàn tất Mốc 1 - Bước 1 & Bước 2 theo [docs/lo_trinh_machine_learning.md](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/lo_trinh_machine_learning.md).
- **Những việc đã làm:**
  1. Phân tích chi tiết yêu cầu đề tài từ [docs/detai.txt](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/detai.txt), xác định bài toán theo Tom Mitchell $[T, E, P]$.
  2. Thống nhất phạm vi nghiên cứu: Rổ chỉ số **VN100 (HOSE)** trong khung thời gian 5 năm (**01/01/2022 – 23/10/2026**).
  3. Xây dựng module thu thập [src/data_loader.py](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/src/data_loader.py) với kiến trúc Multi-backend (dynamic importlib, hỗ trợ vnstock v5 và fallback tự động Yahoo Finance `.VN`).
  4. Xây dựng script dòng lệnh [scripts/crawl_vn100.py](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/scripts/crawl_vn100.py) kèm thanh tiến trình `tqdm` và tính năng Resume bỏ qua mã đã cào xong.
  5. Người dùng đã tự thực thi cào dữ liệu thành công **100/100 mã cổ phiếu** thô lưu trữ độc lập tại `data/raw/{symbol}.csv`.
  6. Xây dựng bảng metadata đối chứng nhóm ngành ICB cấp 1-2 tại [data/metadata/vn100_symbols.csv](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/metadata/vn100_symbols.csv).
  7. Khởi tạo notebook [notebooks/01_data_collection_prep.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/01_data_collection_prep.ipynb) và ghi chép đề cương báo cáo tại [docs/note_dua_vao_bao_cao.md](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md).
- **Phát hiện quan trọng:** Một số cổ phiếu niêm yết muộn/chuyển sàn (như `VTP` chuyển sàn 03/2024 chỉ có ~686 phiên thay vì ~1200 phiên). Bắt buộc phải dùng `adj_close` để loại bỏ nhiễu chia cổ tức.

### Phiên 2 (2026-10-29) - Tiền xử lý Dữ liệu Thực nghiệm & Trích chọn Đặc trưng Lợi suất Logarit (Bước 3.1)
- **Trạng thái:** Hoàn tất Mốc 1 - Bước 2 (Làm sạch & Căn chỉnh lịch) & Bước 3.1 (Trích chọn Đặc trưng Lợi suất Logarit).
- **Những việc đã làm:**
  1. Commit và push toàn bộ 100 tệp CSV dữ liệu giá thô VN100 (2022–2026) lên GitHub repository sau khi mở chặn `.gitignore` (commit `6419b21`).
  2. Xây dựng module tiền xử lý cốt lõi [src/preprocessing.py](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/src/preprocessing.py):
     - Phát hiện và lọc bỏ 68 ngày nghỉ lễ sàn HOSE ($Volume = 0$) bị Yahoo Finance điền lặp giá, bảo toàn lịch giao dịch thực 1.187 phiên.
     - Lọc độ bao phủ lịch sử $\ge 90\%$: Giữ lại 98 mã cổ phiếu, loại bỏ 2 mã chuyển sàn muộn `VTP` và `NAB`.
     - Căn chỉnh lịch giao dịch chuẩn và điền khuyết 48 ô cho 3 mã `CTR`, `HHV`, `EVF` bằng phương pháp Forward-Fill (`ffill`). Dữ liệu đạt độ sạch 100% (0 NaN).
  3. Xây dựng ứng dụng web tương tác [scripts/preprocessing_app.py](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/scripts/preprocessing_app.py) (chạy tại `http://127.0.0.1:8000`) trực quan hóa so sánh Trước vs Sau xử lý, biểu đồ phân phối chuỗi lợi suất, biểu đồ Top 10 rủi ro vs lợi nhuận và bảng hồ sơ tài chính 98 mã.
  4. Thực hiện Trích chọn Đặc trưng Lợi suất Logarit $r_t = \ln(P_t / P_{t-1})$:
     - Tạo ma trận đặc trưng $1.186 \text{ phiên} \times 98 \text{ mã}$ tại [data/processed/log_returns.csv](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/log_returns.csv).
     - Tạo bảng 8 chỉ số tài chính 98 mã tại [data/processed/stock_financial_features.csv](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/stock_financial_features.csv).
  5. Thống nhất kiến trúc: Phân định ranh giới rõ ràng giữa Trích chọn Đặc trưng (Mục 3.1 - Lợi suất logarit đơn lẻ) và Biểu diễn Tri thức Liên kết (Mục 3.2 - Ma trận tương quan Pearson và Ma trận khoảng cách siêu mêtric Mantegna, hiện tạm khóa để người dùng kiểm chứng).
  6. Cập nhật tài liệu: [docs/note_dua_vao_bao_cao.md](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md), [docs/ghi_chu_data.xlsx](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/ghi_chu_data.xlsx) và script cập nhật [scripts/update_ghi_chu_excel.py](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/scripts/update_ghi_chu_excel.py).
### Phiên 3 (2026-10-30) - Bước 3.2: Biểu diễn Tri thức Quan hệ & Thiết lập Không gian Khoảng cách Siêu Mêtric Mantegna
- **Trạng thái:** Hoàn tất Mốc 1 - Bước 3.2 (Ma trận tương quan Pearson, Không gian Khoảng cách Siêu Mêtric Mantegna, Kiểm định 4 Tiên đề Metric, Phản chứng Nghịch lý Euclid, và Web App Studio v1.2.0).
- **Những việc đã làm:**
  1. Chứng minh toán học và thực nghiệm **Nghịch lý Khoảng cách Euclid (The Euclidean Paradox)**:
     - Phản chứng *Bẫy biên độ dao động (Scale Bias)* và *Bẫy ngược pha (Antiphase Trap)*.
     - Xuất bản biểu đồ minh họa khoa học [`reports/figures/euclidean_vs_pearson_paradox.png`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/reports/figures/euclidean_vs_pearson_paradox.png).
  2. Xây dựng cơ sở lý thuyết **Khoảng cách Siêu Mêtric Mantegna** $d(i, j) = \sqrt{2(1 - \rho_{i, j})}$:
     - Chứng minh hình học mặt cầu đơn vị $\mathbb{S}^{T-1}$ và 4 tiên đề mêtric (đặc biệt là bất đẳng thức tam giác loại bỏ lỗi đảo ngược phân cấp - Inversion trên Dendrogram).
     - Xuất bản biểu đồ hình học [`reports/figures/mantegna_transformation_metric.png`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/reports/figures/mantegna_transformation_metric.png).
  3. Hoàn thành và chạy live Notebook khoa học [`notebooks/02_correlation_distance.ipynb`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/02_correlation_distance.ipynb):
     - Kiểm định bất đẳng thức tam giác trên 20.000 bộ ba: $0$ vi phạm ($100\%$ hợp lệ).
     - Phát hiện các cặp đồng biến động mạnh phản ánh hoàn hảo phân ngành thực tế: `HSG - NKG` ($\rho=0.8873, d=0.4747$), `DCM - DPM` ($\rho=0.8625, d=0.5244$), `SSI - VCI` ($\rho=0.8197, d=0.6004$).
  4. Xuất bản 2 ma trận cốt lõi:
     - [`data/processed/correlation_matrix.csv`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/correlation_matrix.csv) ($98 \times 98$).
     - [`data/processed/mantegna_distance_matrix.csv`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/mantegna_distance_matrix.csv) ($98 \times 98$).
  5. Tách biệt hoàn toàn và kích hoạt ứng dụng Web Dashboard Studio v1.2.0 tại thư mục độc lập [`web_app/`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/web_app):
     - Chạy nền trực tiếp tại `http://127.0.0.1:8000`.
     - Kích hoạt tính năng tính ma trận tương quan và khoảng cách Mantegna.
     - Thêm bảng Top 10 cặp đồng pha nhất vs Top 10 cặp phân kỳ/trực giao nhất.
     - Thêm biểu đồ phân phối khoảng cách Mantegna và Bản đồ nhiệt tương tác (Heatmap Canvas) chuyển đổi mượt mà giữa $\rho$ và $d$.
   6. Tái cơ cấu và hoàn thiện hệ thống 4 Notebooks tuần tự:
      - 01_data_collection_prep.ipynb: Thu thập giá thô 100 mã.
      - 02_data_preprocessing.ipynb: Tiền xử lý, lọc VTP/NAB, khử 68 ngày lễ, điền khuyết ffill.
      - 03_feature_extraction_returns.ipynb: Trích chọn đặc trưng lợi suất logarit, kiểm định Jarque-Bera.
      - 04_correlation_distance.ipynb: Biểu diễn quan hệ tương quan Pearson và Mantegna metric.
  7. Đồng bộ tài liệu báo cáo: [`docs/note_dua_vao_bao_cao.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md).
- **Kế hoạch cho phiên tiếp theo (Phiên 5 - Mốc 2: Mô hình hóa Phân cụm):**
  - Chuyển sang **Notebook `06_hierarchical_clustering.ipynb`**:
    1. Huấn luyện Phân cụm Phân cấp (Agglomerative Hierarchical Clustering) với 4 tiêu chí liên kết: *Single*, *Complete*, *Average (UPGMA)*, và *Ward*.
    2. Vẽ Dendrogram và Clustermap sắp xếp lại theo thứ tự cụm.
    3. Đo hệ số bảo toàn khoảng cách gốc Cophenetic Correlation Coefficient (CCC).
    4. Quét số cụm tối ưu $k \in [3, 15]$ bằng Silhouette Score Analysis.

### Phiên 4 (2026-10-30) - Bước 3.3: Phân chia Train/Test Chuỗi Thời Gian & Hoàn tất Báo cáo KT1 (XeLaTeX)
- **Trạng thái:** Hoàn tất toàn diện 100% yêu cầu Bài kiểm tra 1 (Mốc 1: Bước 1, Bước 2, Bước 3.1, 3.2, 3.3).
- **Những việc đã làm:**
  1. Xây dựng và thực thi [notebooks/05_train_test_split.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/05_train_test_split.ipynb):
     - Phân chia tập dữ liệu In-Sample Train (2022--2024: 740 phiên giá, 739 phiên lợi suất) và Out-of-Sample Test (2025--2026: 447 phiên giá).
     - Độc lập tính ma trận tương quan và khoảng cách Mantegna cách ly hoàn toàn trên tập Train ($Q = 7.54 \gg 1$), lưu trữ tại `data/processed/train/`.
  2. Soạn thảo và hoàn thiện Báo cáo kỹ thuật chuẩn mực [docs/report/Bao_cao_KT1_Nhom_StockClustering.tex](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/Bao_cao_KT1_Nhom_StockClustering.tex):
     - Chuẩn hóa toàn bộ phông chữ Times New Roman bằng XeLaTeX (`fontspec`).
     - Tích hợp logo chính thức ICTU và bảng tự đánh giá 10 tiêu chí (xltabular).
     - Rà soát và tinh gọn 5 tài liệu tham khảo cốt lõi học thuật (Markowitz 1952, Mitchell 1997, Mantegna 1999, Laloux 1999, Lopez de Prado 2018) đi kèm trích dẫn `\cite` chính xác trong văn bản.
     - Hoàn thiện Phụ lục B với bảng nhật ký đóng góp của các thành viên nhóm.
  3. Xuất bản tệp PDF hoàn chỉnh: [docs/report/Bao_cao_KT1_Nhom_StockClustering.pdf](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/Bao_cao_KT1_Nhom_StockClustering.pdf).

### Phiên 5 (2026-11-09) - Thấu triệt Triết lý Giảng viên & Thiết lập Kế hoạch Evidence-Based Mốc 2 (Bài kiểm tra 2)
- **Trạng thái:** Chuẩn bị sẵn sàng 100% nền tảng lý thuyết và kế hoạch hành động thực nghiệm cho Mốc 2 (Tuần 6).
- **Những việc đã làm:**
  1. Phân tích toàn diện bộ bài giảng 9 tuần của thầy Nguyễn Tuấn Anh tại `machine-learning/` (đặc biệt là Bài 8: Học không giám sát và Phân cụm; Bài 2: Quy trình dự án ML; và Giáo trình 2026 Chương 11 & 12).
  2. Đối chiếu sâu sắc giữa bài giảng của thầy với các công trình nghiên cứu quốc tế trên Google Scholar (Mantegna 1999, Markowitz 1952, Marcos López de Prado 2016/2018, Laloux et al. 1999, Rousseeuw 1987, Sokal & Rohlf 1962), lưu trữ tại [`docs/phan_tich_bai_giang_va_tai_lieu_scholar.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/phan_tich_bai_giang_va_tai_lieu_scholar.md).
  3. Thấu triệt chỉ đạo trực tiếp từ giảng viên: *"Mọi quyết định, thuật toán, con số đều phải trải qua so sánh thực nghiệm và lựa chọn thứ tốt nhất có chỉ số chứng minh"*.
  4. Hệ thống hóa **Chuỗi 7 Quyết định Kỹ thuật có Bằng chứng Thực nghiệm** từ Mốc 1 đến Mốc 2 vào [`docs/note_dua_vao_bao_cao.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md).
  5. Xây dựng Kế hoạch 3 Vòng thực nghiệm lặp cho Mốc 2:
     - *Vòng 1:* Thử nghiệm 4 Linkages (Single, Complete, Average, Ward), đo hệ số Cophenetic CCC và phân bố kích thước cụm để bộc lộ nhược điểm Chaining effect.
     - *Vòng 2:* Quét siêu tham số $K \in [3, 15]$ theo Silhouette Score, nhận diện "điểm số ảo" và chứng minh $K^* = 6$ (Ward) là tối ưu.
     - *Vòng 3:* Xây dựng Baseline (PCA + K-Means) và kiểm định ổn định thời gian qua Adjusted Rand Index (ARI).
  6. Xây dựng "Công thức vàng 4 bước" trả lời vấn đáp cá nhân đạt điểm 10 trước giảng viên.
  7. Thống nhất phương thức triển khai: Xây dựng Notebook `06_algorithm_selection_hierarchical_vs_kmeans.ipynb` để đối chứng thuật toán không thiên vị trước khi bước sang so sánh 4 linkage.

### Phiên 6 (2026-11-10) - Bước 6: So Sánh Đối Chứng Toàn Diện 3 Trường Phái & Hoàn Thành Notebook 06
- **Trạng thái:** Hoàn tất toàn diện Quyết định Kỹ thuật số 6: Lựa chọn Thuật toán cốt lõi cho đề tài (Đáp ứng trọn vẹn Tiêu chí 1: Lựa chọn thuật toán & Tiêu chí 2: Mô hình cơ sở Baseline của Bài kiểm tra 2 - Tuần 6).
- **Những việc đã làm:**
  1. Thấu triệt chỉ đạo mở rộng đối chứng không chỉ giữa K-Means và Hierarchical Bottom-Up, mà mở rộng so sánh toàn diện **3 trường phái thuật toán phân cụm**:
     - *Phân hoạch phẳng (Flat Partitioning):* K-Means (Euclid) và K-Means (PCA 5D).
     - *Phân cấp Chia dần (Top-Down / Divisive):* Bisecting K-Means (chia nhị phân từ gốc) và DIANA (Divisive Analysis trên khoảng cách Mantegna).
     - *Phân cấp Gộp dần (Bottom-Up / Agglomerative):* Khảo sát 4 tiêu chí liên kết (*Single, Complete, Average, Ward*) trên ma trận khoảng cách Mantegna.
  2. Xây dựng và thực thi thành công 100% mã nguồn Notebook khoa học tự chứa [`notebooks/06_algorithm_selection_hierarchical_vs_kmeans.ipynb`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/06_algorithm_selection_hierarchical_vs_kmeans.ipynb) trên tập dữ liệu Train ($739 \text{ phiên} \times 98 \text{ mã}$).
  3. Thu thập các bằng chứng định lượng thực nghiệm đanh thép:
     - *Tính ổn định tái lập (Pairwise ARI qua 30 random seeds):* Flat K-Means bị bất ổn định nặng ($\overline{ARI} = 0.4722 \pm 0.1272$); Top-Down Bisecting K-Means đạt $0.5517 \pm 0.0883$ (do mỗi nhánh chia nhị phân vẫn dùng 2-Means stochastic); Bottom-Up Hierarchical đạt $ARI = 1.0000 \pm 0.0000$ tuyệt đối (tất định 100%, 0 phương sai ở mọi linkage).
     - *Khả năng bóc tách tương quan ($\Delta = \bar{\rho}_{\text{intra}} - \bar{\rho}_{\text{inter}}$):*
       - Flat K-Means (Euclid) rơi vào bẫy nghịch lý: $\Delta = -0.0018$ (ngoài cụm tương quan cao hơn trong cụm).
       - Top-Down Bisecting K-Means: $\Delta = +0.0428$.
       - Top-Down DIANA: $\Delta = +0.2122$ nhưng rơi vào **Bẫy lột vỏ ngoại lai (Outlier Peeling Trap)**, bóc 4 mã cá biệt để lại siêu cụm 90 mã $[90, 4, 1, 1, 1, 1]$ (không thể dùng phân bổ vốn).
       - Bottom-Up Ward: $\bar{\rho}_{\text{intra}} = 0.4438$ (cao nhất), $\Delta = +0.0932$ và kích thước cụm phân bổ cân bằng lý tưởng $[33, 21, 14, 13, 10, 7]$.
     - *Bảo toàn liên kết ngành vi mô:* Cặp cổ phiếu cùng ngành (`HSG-NKG`, `DCM-DPM`) tạo các hạt nhân vi mô ($d \approx 0.47 - 0.52$), Bottom-Up khóa chặt các cặp này từ đáy cây, trong khi các phương pháp top-down và flat dễ bị chia cắt sai ranh giới.
  4. Xuất bản biểu đồ khoa học 3 Panel đối chứng tại [`reports/figures/06_kmeans_vs_hierarchical_comparison.png`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/reports/figures/06_kmeans_vs_hierarchical_comparison.png) và đồng bộ vào [`docs/report/images/hinh_kmeans_vs_hierarchical.png`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/images/hinh_kmeans_vs_hierarchical.png).
  5. Đồng bộ hóa toàn bộ tài liệu dự án: Cập nhật đầy đủ Mục 1, Mục 8, Mục 9, Mục 11–14 trong [`docs/note_dua_vao_bao_cao.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md) (bao gồm sửa trùng lặp số mục 10, đồng bộ toàn bộ số liệu thực nghiệm 3 trường phái từ Notebook 06 và tách bạch trạng thái bước tiếp theo tại Notebook 07). Chuẩn hóa toàn bộ văn bản Markdown trong Notebook 06 theo phong cách con người súc tích, học thuật, đúng trọng tâm.
- **Kế hoạch cho bước tiếp theo (Notebook 07):**
  - Chuyển sang **Notebook `07_hierarchical_clustering_linkages.ipynb`**:
    1. Huấn luyện và so sánh chi tiết 4 tiêu chí liên kết: *Single*, *Complete*, *Average (UPGMA)*, và *Ward* trên ma trận khoảng cách Mantegna tập Train.
    2. Vẽ 4 cây phả hệ Dendrogram, đo hệ số tương quan Cophenetic (CCC).
    3. Nhận diện hiện tượng xâu chuỗi (Chaining effect) của Single Linkage.
    4. Quét siêu tham số số cụm $K \in [3, 15]$ bằng Silhouette Score Analysis để chốt số cụm tối ưu $K^* = 6$.

### Phiên 7 (2026-11-12) - Bước 7: So Sánh 4 Tiêu Chí Liên Kết, Chốt Ward & $K^* = 10$ (Hoàn Thành Notebook 07)
- **Trạng thái:** Hoàn tất toàn diện Quyết định Kỹ thuật số 7 (*Chọn tiêu chí liên kết*) và Quyết định Kỹ thuật số 8 (*Chọn số cụm tối ưu $K^*$*), đáp ứng đầy đủ Tiêu chí 1–7 của Bài kiểm tra 2 (Tuần 6).
- **Những việc đã làm:**
  1. Xây dựng và thực thi tự chứa 100% [`notebooks/07_hierarchical_clustering_linkages.ipynb`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/07_hierarchical_clustering_linkages.ipynb) (qua script [`scripts/create_nb07.py`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/scripts/create_nb07.py)) trên dữ liệu tập Train ($739 \text{ phiên} \times 98 \text{ mã}$).
  2. Kiểm chứng tính hợp lệ toán học của **Ward Linkage** trên khoảng cách Mantegna thông qua đẳng thức Euclid trên mặt cầu đơn vị $\mathbb{S}^{T-1}$ với sai số cực đại chỉ $3.77 \times 10^{-15}$.
  3. **Vòng 1 (CCC & Dendrogram):** `Average` ($CCC = 0.9046$), `Single` ($0.8664$), `Complete` ($0.6760$), `Ward` ($0.3615$). Xuất biểu đồ `07_dendrograms_4_linkages.png`.
  4. **Vòng 2 (Quét $K \in [3, 15]$ & Ma trận Đa tiêu chí):**
     - Lật tẩy điểm số Silhouette ảo ở $K=3$ của `Single` và `Average` (`0.1486`, nhưng dồn `98.0%` mã vào 1 cụm `[96, 1, 1]`).
     - Trong $52$ cấu hình khảo sát, chỉ có **$11$ cấu hình** vượt qua bộ lọc khả thi (`0 Singleton` & `MaxShare <= 50%`) và 100% thuộc về **Ward Linkage**.
     - Trong dải danh mục $K \in [5, 10]$, ma trận đa tiêu chí chốt **Ward Linkage tại $K^* = 10$** (`Composite Score = 0.5889`, `Silhouette = 0.0296`, $\Delta = +0.1389$, `Norm Entropy = 0.9203`, `0 Singleton`, kích thước `[21, 19, 13, 10, 10, 8, 7, 4, 3, 3]`).
  5. **Vòng 3A & 3B (Đối chứng 2 biến thể Baseline & Block Sub-sampling):**
     - Đối chứng tại $K^*=10$: Bottom-Up Ward ($\Delta = +0.1389$) vượt trội cả `KMeans_PCA_5D` ($\Delta = +0.0771$, $30.50\%$ phương sai, $1$ Singleton) lẫn `KMeans_PCA_45D_80pct` ($\Delta = +0.0224$, $80.34\%$ phương sai, bị lời nguyền số chiều).
     - Kiểm định Block Sub-sampling ($B=30$, $80\%$ khối phiên): Ward đạt $\Delta = +0.1398 \pm 0.0114$ và `Silhouette = 0.0317 ± 0.0037` (cao gần gấp đôi Baseline `+0.0736 ± 0.0093` và `0.0188 ± 0.0029`), trong khi `ARI` đạt `0.6914 ± 0.1215` (so với `0.8485 ± 0.0823` của `PCA 5D` do Ward nhạy hơn ở các nhánh hợp nhất mức cao cho mã ranh giới).
  6. **Phân tích hồ sơ 10 cụm & Error Analysis:** Tách rõ các khối thuần ngành (*Ngân hàng* 13 mã $\bar{\rho}=0.600$, *Vingroup* 3 mã $\bar{\rho}=0.534$, *Phân bón* 4 mã $\bar{\rho}=0.670$, *Chứng khoán-Thép* 10 mã $\bar{\rho}=0.696$); chỉ ra các mã ranh giới có Silhouette âm (`TCB -0.1421`, `SBT -0.1233`, `CTD -0.1132`, `VCB -0.1123`).
  7. **Xuất bản Artifact & Đồng bộ tài liệu:** Lưu 5 bộ biểu đồ vào `reports/figures/` & `docs/report/images/`, xuất [`data/processed/train/train_clusters_optimal.csv`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/train/train_clusters_optimal.csv), `linkage_k_sweep_metrics.csv`, `nb07_summary.json` và cập nhật [`docs/note_dua_vao_bao_cao.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md).
  8. **Chuẩn hóa văn phong Markdown toàn diện (Notebooks 01–07):** Chuẩn hóa đồng bộ cách diễn đạt của toàn bộ 7 notebook theo phong cách kỹ thuật con người (ngắn gọn, súc tích, dựa trên số liệu thực tế, không có từ ngữ trừu tượng hoa mỹ). Thống nhất định dạng cấu trúc chung: Header chuẩn hóa (`Mục tiêu, Dữ liệu, Phương pháp, Các bước thực hiện`), tiêu đề mục rõ ràng, và ô Tổng kết thống nhất 3 phần tiếng Việt (`Câu hỏi & Trả lời`, `Kết quả phân tích dữ liệu chính`, `Nhận định & Hướng đi tiếp theo`). Toàn bộ 100% code cells và kết quả thực thi được bảo lưu nguyên vẹn (0 lỗi). Đồng bộ cả 2 generator scripts `create_nb06.py` và `create_nb07.py`.
- **Kế hoạch cho bước tiếp theo (Notebook 08):**
  - Chuyển sang **Notebook `08_stability_and_sector.ipynb`**: Đánh giá tính ổn định liên pha theo chu kỳ năm (*2022 Downtrend* vs *2023 Tích lũy* vs *2024 Phục hồi*) bằng `ARI` và đối chiếu 10 cụm tối ưu với 11 nhóm ngành thực tế chuẩn ICB.

### Phiên 8 (2026-11-13) - Bước 9: Đánh Giá Độ Ổn Định Liên Pha & Đối Chiếu 11 Phân Ngành ICB (Hoàn Thành Notebook 08)
- **Trạng thái:** Hoàn thành 100% Notebook `08_stability_and_sector.ipynb` (9/10 bước toàn dự án), đáp ứng trọn vẹn toàn bộ 7 tiêu chí nhóm của Mốc 2 (Bài kiểm tra 2 - Tuần 6).
- **Những việc đã làm:**
  1. Xây dựng và thực thi tự chứa 100% [`notebooks/08_stability_and_sector.ipynb`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/08_stability_and_sector.ipynb) qua [`scripts/create_nb08.py`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/scripts/create_nb08.py) (13 cells: 6 code cells, 7 markdown cells; 0 lỗi).
  2. **Thực nghiệm 1 (Độ ổn định liên pha - Temporal Stability):**
     - Huấn luyện độc lập mô hình Ward trên 3 chu kỳ: 2022 (Downtrend 245 phiên), 2023 (Tích lũy 247 phiên), 2024 (Phục hồi 247 phiên).
     - Đo ma trận đối xứng ARI: Tương đồng giữa các pha độc lập đạt trung bình $ARI = 0.3220 \pm 0.0142$ ($2022 \text{ vs } 2023: 0.3074$; $2023 \text{ vs } 2024: 0.3173$; $2022 \text{ vs } 2024: 0.3413$).
     - Tương đồng giữa từng pha với Toàn kỳ Train: 2022 đạt **$0.5686$**, 2023 đạt **$0.3623$**, 2024 đạt **$0.3427$** (trung bình $0.4245$). Khẳng định mô hình nắm bắt cấu trúc rủi ro cốt lõi của giai đoạn thị trường giảm mà vẫn thích ứng linh hoạt với các pha phục hồi.
  3. **Thực nghiệm 2 (Đối chiếu 10 cụm với 11 ngành ICB cấp 1):**
     - Ánh xạ 41 mô tả ngành ban đầu về 11 ngành ICB cấp 1 chuẩn quốc tế.
     - Lập ma trận chéo $10 \times 11$: $NMI = 0.5339$, $V\text{-Measure} = 0.5339$, $ARI_{ICB} = 0.2895$, độ thuần khiết bình quân $Purity = 60.20\%$.
     - **3 cụm đạt Purity 100%:** Cụm 6 (13/13 Ngân hàng thương mại), Cụm 3 (4/4 Phân bón - Hóa chất `DCM, DPM, DGC, BFC`), Cụm 8 (3/3 Họ Vingroup `VIC, VHM, VRE`).
     - **Cụm liên ngành High-Beta:** Cụm 2 gom 7 mã Chứng khoán và 3 mã Thép (`HPG, HSG, NKG`), chứng minh thuật toán phát hiện tính chất đồng chu kỳ thanh khoản thị trường sâu sắc hơn phân ngành danh nghĩa.
     - **Cụm phòng thủ:** Cụm 10 gom các mã vốn hóa lớn/điều tiết (`VCB, TCB, SSB` cùng `VNM, SAB, VJC, SCS, VPI`).
  4. **Xuất bản Artifacts & Đồ thị:**
     - Biểu đồ lưu vào `reports/figures/` và `docs/report/images/`: `08_temporal_stability_ari.png` và `08_crosstab_clusters_vs_icb.png`.
     - File dữ liệu: [`cluster_icb_mapping.csv`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/train/cluster_icb_mapping.csv) và [`nb08_stability_summary.json`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/train/nb08_stability_summary.json).
- **Kế hoạch cho bước tiếp theo:**
  - Hoàn thiện Báo cáo Tiểu luận LaTeX cho Bài kiểm tra 2 (`Bao_cao_KT2_Nhom_StockClustering.tex`).
  - Chuẩn bị cẩm nang vấn đáp 3 câu hỏi cá nhân (Tiêu chí 8, 9, 10).
  - Triển khai **Notebook `09_portfolio_backtest.ipynb`** (Ứng dụng danh mục Markowitz & Backtest Out-of-Sample 2025–2026).

### Phiên 9 (2026-11-13 – 2026-11-27) - Hoàn thiện Tích hợp Báo cáo KT2 vào Master XeLaTeX, Chuẩn hóa Dàn trang & Đẩy Mã nguồn lên Git
- **Trạng thái:** Hoàn tất 100% mục tiêu Mốc 2 (Bài kiểm tra số 2). Báo cáo tổng thể tích hợp liên tục vào tệp XeLaTeX duy nhất, xuất bản PDF đạt tiêu chuẩn in ấn (0 lỗi Overfull hbox/vbox, 0 trang trắng thừa), đồng bộ mã nguồn lên Git.
- **Những việc đã làm:**
  1. **Chuẩn hóa đường dẫn tương đối và môi trường thực thi trên IDE:**
     - Thiết lập cơ chế tự động định vị `PROJECT_ROOT` chuẩn mực cho cả 8 notebooks (`01` đến `08`), giải quyết triệt để lỗi `FileNotFoundError` khi chạy tương tác trong các môi trường IDE (Cursor, VS Code, Antigravity) do working directory bị trỏ nhầm vào thư mục con `notebooks/`.
     - Chạy kiểm thử xác nhận notebook `08_stability_and_sector.ipynb` và các notebook tiền nhiệm thực thi trơn tru, không phát sinh lỗi.
  2. **Tổng hợp nội dung Báo cáo Kiểm tra số 2 vào Báo cáo Master:**
     - Tuân thủ chiến lược cấu trúc tài liệu của giảng viên: duy trì một tệp báo cáo duy nhất tích lũy qua các mốc kiểm tra [`docs/report/Bao_cao_KT1_Nhom_StockClustering.tex`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/Bao_cao_KT1_Nhom_StockClustering.tex).
     - Giữ nguyên toàn bộ nội dung Mốc 1 (Chương 1, 2, 3), bổ sung trọn vẹn nội dung Mốc 2:
       - **Chương 4:** Thực nghiệm phân cụm và so sánh đối chứng mô hình (đối chứng 3 thuật toán phân cụm: Flat K-Means vs Top-Down Bisecting/DIANA vs Bottom-Up Agglomerative; chứng minh toán học đẳng thức mặt cầu $\mathbb{S}^{T-1}$; đánh giá 4 tiêu chí liên kết; quét $K \in [3, 15]$ theo hàm điểm tổng hợp đa mục tiêu Composite Score chốt $K^*=10$; kiểm định Block Sub-sampling 30 lần với 2 Baseline; phân tích mẫu ranh giới Silhouette âm).
       - **Chương 5:** Đánh giá độ ổn định liên pha và đối chiếu phân ngành ICB (độ ổn định thời gian qua ma trận ARI 3 chu kỳ; bóc tách 3 hình thái cụm: thuần ngành, cụm liên ngành High-Beta chu kỳ thanh khoản, cụm phòng thủ điều tiết).
       - **Bảng tự đánh giá 10 tiêu chí chấm điểm của Bài kiểm tra số 2.**
       - **Cập nhật danh mục dùng chung:** Danh mục hình ảnh (thêm 8 hình), Danh mục bảng (thêm 4 bảng), Danh mục từ viết tắt (bổ sung thuật ngữ RMT, UPGMA, ESS, ICB, NMI, HRP, CVaR...), Tài liệu tham khảo, Phụ lục A (danh mục mã nguồn 8 notebooks), Phụ lục B (nhật ký đóng góp chi tiết tuần 1 đến tuần 6).
  3. **Khắc phục lỗi căn lề, dàn trang và loại bỏ hoàn toàn các trang trắng thừa:**
     - Chuẩn hóa Danh mục từ viết tắt bằng bảng động `xltabular`, giữ nguyên cỡ chữ 13pt Times New Roman chuẩn mực, ngắt trang tự nhiên và khử hoàn toàn trang trắng phân tách trước đó.
     - Khắc phục triệt để lỗi tràn lề (`Overfull \hbox` giảm từ hàng chục cảnh báo về đúng **0**) tại toàn bộ các bảng, công thức toán và code listing từ Chương 4 trở đi.
     - Xử lý triệt để trang trắng rỗng trước Phụ lục B: Thu gọn độ giãn hàng `\arraystretch{1.02}`, độ giãn dòng `\setstretch{1.0}`, khoảng cách chèn bảng `\intextsep{6pt}` của Bảng B.1, giúp tiêu đề Phụ lục B và trọn vẹn bảng vừa khít trên đúng 1 trang (Trang 57). Báo cáo đạt chuẩn `Overfull \vbox = 0`.
     - Chuẩn hóa chữ thường trong Mục lục: *"so sánh"* tại Chương 4 và *"và đối chiếu"* tại Chương 5.
     - Rà soát toàn bộ văn bản, thay thế triệt để các cụm từ *"trường phái phân cụm"* bằng *"thuật toán phân cụm"*.
  4. **Xuất bản ấn phẩm PDF hoàn chỉnh:**
     - Biên dịch thành công với XeLaTeX: [`docs/report/Bao_cao_KT1_Nhom_StockClustering.pdf`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/Bao_cao_KT1_Nhom_StockClustering.pdf) (70 trang PDF gồm phần số La Mã đầu tài liệu và 57 trang nội dung chính, 0 trang rỗng thừa).
  5. **Đồng bộ hóa Git & Push Remote:**
     - Tạo commit `f1b5203`: `feat: hoan thien thuc nghiem phan cum moc 2, tich hop bao cao KT2 vao master XeLaTeX va chuan hoa trinh bay`.
     - Đẩy toàn bộ 52 tệp (3 notebook mới, các bảng CSV kết quả cụm, biểu đồ độ phân giải cao, mã nguồn và tệp PDF báo cáo) lên remote repository GitHub (`origin/main`).
- **Kế hoạch cho bước tiếp theo (Mốc 3 - Bài kiểm tra số 3 & Đồ án hoàn thiện):**
  - **Triển khai Notebook `09_portfolio_backtest.ipynb`:**
    1. Thiết lập các chiến lược phân bổ danh mục đầu tư đa dạng hóa dựa trên 10 cụm máy học (chọn 1 đại diện/cụm theo tiêu chí Min-Variance hoặc Max-Sharpe, phân bổ tỷ trọng Equal-Weighted và Inverse-Volatility / Hierarchical Risk Parity - HRP).
    2. Thiết lập các danh mục cơ sở (Baseline Portfolios): Toàn thị trường VN100 trọng số đều, Danh mục chọn ngẫu nhiên Monte Carlo ($N=1.000$ danh mục).
    3. Thực hiện Backtest ngoài mẫu (Out-of-Sample) trên tập Test 2025–2026 (447 phiên) hoàn toàn độc lập: đo lường Cumulative Return, Annualized Return, Annualized Volatility, Sharpe Ratio, Maximum Drawdown (MDD).
  - Tích hợp nội dung Mốc 3 (Chương 6: Ứng dụng xây dựng danh mục đầu tư đa dạng hóa & Backtest Out-of-Sample) vào báo cáo Master để hình thành Báo cáo Tổng kết Hoàn chỉnh môn học.

### Phiên 10 (2026-11-27) - Hoàn thiện Thực nghiệm Mốc 3: Tối ưu hóa RMT/Ledoit-Wolf, Consensus Ward, Ablation Study & Backtest Out-of-Sample (Notebook 09)
- **Trạng thái:** Hoàn tất 100% phần mã nguồn, thực nghiệm định lượng và xuất bản biểu đồ cho **Mốc 3 (Bài kiểm tra số 3 - Tuần 8)**. Đã đồng bộ dữ liệu sang [`docs/note_dua_vao_bao_cao.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md). Sẵn sàng viết Chương 6 và cập nhật báo cáo Master XeLaTeX.
- **Những việc đã làm:**
  1. **Rà soát hiện trạng & thiết kế bộ tiêu chí 10/10 cho Mốc 3:**
     - Đối chiếu [Tiêu chí chấm.txt](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/machine-learning/Ti%C3%AAu%20tr%C3%AD%20ch%E1%BA%A5m%20c%C3%A1c%20b%C3%A0i%20ki%E1%BB%83m%20tra%20v%C3%A0%20b%C3%A0i%20thi/Ti%C3%AAu%20tr%C3%AD%20ch%E1%BA%A5m.txt) (TC 1–10 của Bài kiểm tra 3) với cấu trúc báo cáo hiện hành; bảo đảm nguyên tắc không rò rỉ tập Test (mọi bước tối ưu siêu tham số, chọn đại diện và tính trọng số đều thực hiện thuần túy trên Train 2022–2024).
     - Cài đặt bổ sung `scikit-learn` và `seaborn`, đồng bộ kernel `python3` sang Python 3.14 để thực thi trực tiếp toàn bộ Jupyter Notebook không lỗi.
  2. **Xây dựng & thực thi thành công Notebook `09_portfolio_backtest.ipynb`:**
     - Khởi tạo tự động qua [`scripts/create_nb09.py`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/scripts/create_nb09.py) và chạy trọn vẹn 11 cells tại [`notebooks/09_portfolio_backtest.ipynb`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/09_portfolio_backtest.ipynb).
     - **Chẩn đoán hạn chế Mốc 2 & Cải tiến dữ liệu (RMT-MP & Ledoit–Wolf):**
       - Ma trận tương quan Train gốc có $\kappa = 572.45$; phổ Marchenko–Pastur ($\lambda_- = 0.4043, \lambda_+ = 1.8609$) tách được **4 trị riêng tín hiệu** và **94 trị riêng nhiễu**.
       - **RMT-MP Denoising** giảm $\kappa \to 89.51$ (6,4 lần), nâng Silhouette mẫu (`0.0296` $\to$ `0.0349`) nhưng phát sinh 3 Singleton ở $K=10$.
       - **Ledoit–Wolf Shrinkage** ($\hat{\delta} = 0.0144$) giảm $\kappa \to 491.32$, tăng `Train Delta` (`0.1389` $\to$ `0.1472`) và `CV ARI` (`0.6138` $\to$ `0.6286`) mà giữ **`0 Singleton`**.
     - **Thử nghiệm thuật toán mới, Grid Search Train CV & Ablation Study (15 khối Train CV):**
       - Khảo sát 42 cấu hình (`{Raw, Ledoit-Wolf, RMT-MP}` $\times$ `{Ward, Consensus Ward}` $\times$ $K \in [6, 12]$), thu được 31 cấu hình khả thi (`0 Singleton`).
       - Quán quân điểm tổng hợp CV: **`Consensus Ward (RMT-MP, K=7)`** (`Composite = 0.9209`, `CV Sil = 0.0413`, `CV Delta = +0.1602`, `CV ARI = 0.7138 ± 0.1021`).
       - Đối chứng thêm `Spectral (RMT-MP, K=10)` (bị `6 Singleton`, quá khớp khi `Test Sil = -0.0513`) và `GMM (PCA 5D, K=10)` (`CV ARI = 0.5662`, `Test Sil = -0.0104`).
     - **Đánh giá tổng quát hóa & Backtest Out-of-Sample (447 phiên Test: 2025–2026):**
       - Tổng quát hóa cấu trúc cụm: các biến thể Ward/Consensus giữ $\Delta_{\text{test}} = +0.1096\text{--}+0.1271$, vượt Baseline `KMeans_PCA_5D` (`+0.0939`).
       - Phát hiện **bẫy Mean-Reversion** khi chọn đại diện theo `MaxSharpe` quá khứ (`-20.70%` đến `-24.16%`) hoặc `HRP` 98 mã (`-16.62%`), trong khi chọn **Medoid (tâm hình học cụm)** cho hiệu suất vượt trội:
         - `VN100 Equal-Weighted (98 mã)`: `+9.28%` (`AnnRet = +5.13%`, `Vol = 20.98%`, `Sharpe = 0.030`, `MDD = -21.28%`).
         - `Monte Carlo 1.000 Random (K=10)`: `+9.87%` (`AnnRet = +5.11% ± 9.67%`, `Sharpe = 0.022 ± 0.430`, `MDD = -26.70%`).
         - `Baseline KMeans5D [Medoid+InvVol]`: `+11.33%` (`Sharpe = 0.071`, `MDD = -27.39%`).
         - `Mốc 2 Ward Raw K10 [Medoid+InvVol]`: `+29.10%` (`Sharpe = 0.517`, `MDD = -18.83%`).
         - `Mốc 3 CV#1 Consensus RMT-MP K7 [Medoid+MinVar]`: `+18.88%` (`Sharpe = 0.274`, `MDD = -24.16%`).
         - **`Mốc 3 Consensus Ward (Ledoit–Wolf, K=10) [Medoid+InvVol]`** (10 mã: `MBB, VHM, TMS, VNM, VCI, NVL, GVR, MWG, DCM, PC1`): **`+33.07%`** (`AnnRet = +17.47%`, `Vol = 21.27%`, **`Sharpe = 0.610`**, **`MDD = -18.07%`**); biến thể `[Medoid+MinVar]` đạt **`+30.39%`** với **`MDD = -15.99%`** thấp nhất toàn bảng.
  3. **Xuất bản Artifacts & Biểu đồ (300 DPI) + Đồng bộ ghi chú báo cáo:**
     - Xuất 4 bảng số liệu: [`nb09_grid_search_cv.csv`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/train/nb09_grid_search_cv.csv), [`nb09_ablation_cv.csv`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/train/nb09_ablation_cv.csv), [`nb09_backtest_metrics.csv`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/test/nb09_backtest_metrics.csv), [`nb09_summary.json`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/data/processed/test/nb09_summary.json).
     - Xuất 4 biểu đồ vào `reports/figures/` và `docs/report/images/`: `hinh_rmt_eigenvalues_and_errors.png`, `hinh_cv_grid_search_ablation.png`, `hinh_generalization_train_vs_test.png`, `hinh_out_of_sample_backtest.png`.
     - Cập nhật đầy đủ nội dung Mốc 3 (Mục 1, 10, 12, 13, 17) vào [`docs/note_dua_vao_bao_cao.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/note_dua_vao_bao_cao.md).
- **Kế hoạch cho bước tiếp theo:** Đã hoàn tất tích hợp trong Phiên 11.

### Phiên 11 (2026-11-27) - Thiết kế Skill Văn phong Tác giả, Quy trình Viết--Rà soát 3 Skill, Viết Chương 6 Mốc 3 & Chuẩn hóa Toàn bộ Báo cáo Master XeLaTeX
- **Trạng thái:** Hoàn tất 100% phần báo cáo tích lũy **Bài kiểm tra số 3 (Mốc 3)**, rà soát chuẩn hóa toàn văn bản từ Front Matter đến Phụ lục B theo quy trình 3 skill, biên dịch thành công PDF 83 trang đạt chuẩn `Overfull \hbox = 0`, `Overfull \vbox = 0`, không lỗi biên dịch và không trang trắng thừa.
- **Những việc đã làm:**
  1. **Thiết kế Project Skill & Quy trình vận hành kết hợp 3 Skill:**
     - Khảo sát trực tiếp 275 đoạn văn / 376 câu từ mẫu viết gốc `D:\HocTap\HK6\MKTS\Bao_Cao_Digital_Marketing_Nhom_1.docx` (không dùng `"chúng tôi"`, dùng `"nhóm"` / `"nhóm em"`, trung vị 26 từ/câu, lập luận quy nạp từ số liệu rồi phân tích nguyên nhân).
     - Xây dựng bộ skill nội bộ dự án: [`SKILL.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/.agents/skills/ictu-ml-report-writer/SKILL.md), [`author-voice-profile.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/.agents/skills/ictu-ml-report-writer/references/author-voice-profile.md), và quy trình 4 chặng [`workflow-pipeline.md`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/.agents/skills/ictu-ml-report-writer/references/workflow-pipeline.md) kết hợp `ictu-ml-report-writer`, `humanizer-viet-academic` (`kiem_tra.py`), `vietnamizer` và kiểm chuẩn XeLaTeX.
  2. **Viết trọn vẹn Mốc 3 & Rà soát chuẩn hóa toàn bộ [`Bao_cao_KT1_Nhom_StockClustering.tex`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/Bao_cao_KT1_Nhom_StockClustering.tex):**
     - **Viết mới Chương 6** (*Tối ưu hóa, cải tiến mô hình và ứng dụng danh mục đầu tư*), cập nhật **Kết luận và Hướng phát triển** (bổ sung phần Mốc 3 và 3 hạn chế thực tế), **Bảng tự đánh giá 10 tiêu chí Mốc 3** (`tab:tudanhgia_kt3`), bổ sung tài liệu tham khảo `Ledoit & Wolf (2004)` và `Von Luxburg (2007)`, cập nhật **Phụ lục A** (9 notebooks) và **Phụ lục B** (nhật ký Tuần 1–8 dạng `xltabular`).
     - **Rà soát văn phong & đối chiếu số liệu Chương 1–5 và Front Matter:** Cập nhật Lời cam đoan, Bảng phân công nhiệm vụ, Mở đầu (9 notebooks, 6 chương), Hình 1.1 TikZ (7 khối hoàn tất); gỡ sạch dấu `;` chen câu, cụm *"một cách"*, sáo ngữ *"bứt phá/giao thoa/chấn động"*, lỗi Markdown `**...**` sót lại; đồng bộ 4 bảng/số liệu theo JSON/CSV gốc (phương sai PCA 5D/45D `30.50%` & `80.34%`, `tab:sosanh_baseline_subsampling`, `tab:mau_ranh_gioi` 46/98 mã âm & Top 6 `TCB, SBT, CTD, VCB, VIX, SSB`, và `tab:chiso_icb` `56.12%` / `55/98` trên 12 nhóm).
  3. **Kiểm định Linter & Xuất bản PDF chuẩn:**
     - Chạy `kiem_tra.py --che-do hoc-thuat`: 626 câu văn (trung bình 30.4 âm tiết/câu), 52 cảnh báo (10 `[VA-L2-14]` đều nằm trong công thức toán học `$...$`).
     - Tách cấu trúc mô-đun theo Mục lục tại [`docs/report/`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report): [`main.tex`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/main.tex) + [`preamble.tex`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/preamble.tex) + `frontmatter/` (6 tệp) + `chapters/` (7 tệp) + `backmatter/` (4 tệp sau khi gỡ bỏ `BẢNG TỰ ĐÁNH GIÁ THEO TIÊU CHÍ CHẤM`).
     - Biên dịch XeLaTeX 2 lượt `main.tex` -> [`main.pdf`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/main.pdf): **78 trang PDF**, `Overfull \hbox = 0`, `Overfull \vbox = 0`, `0` lỗi biên dịch, `0` tham chiếu thiếu, `0` trang trắng thừa.

### Phiên 12 (2026-12-07) - Mở rộng Học tổ hợp Voting / Consensus Clustering trên nhánh `feat/voting-consensus-clustering`
- **Trạng thái:** Hoàn tất tích hợp **Heterogeneous Voting / Consensus Clustering** (theo Bài 9: Học tổ hợp) vào Notebook 09 và Báo cáo LaTeX Chương 6 trên nhánh tách riêng `feat/voting-consensus-clustering` (giữ nguyên nhánh `main` tại commit `238221d`).
- **Những việc đã làm:**
  1. **Quản lý nhánh Git an toàn:** Commit toàn bộ trạng thái hoàn chỉnh Phiên 10–11 lên nhánh `main` (`238221d`), sau đó tạo và chuyển sang nhánh mới `feat/voting-consensus-clustering`.
  2. **Triển khai Voting / Consensus Clustering đa mô hình (`scripts/create_nb09.py` & `notebooks/09_portfolio_backtest.ipynb`):**
     - Kết hợp $M = 5$ thuật toán cơ sở khác loại thuộc 4 họ (`Ward`, `Complete`, `KMeans PCA 5D`, `GMM PCA 5D`, `Spectral Clustering`) bằng:
       - *Hungarian Hard Voting* (`Voting_Hard_Unif`, `Voting_Hard_Wgt`) dùng `scipy.optimize.linear_sum_assignment`.
       - *Co-association Consensus Clustering* (`Voting_Cons_Unif`, `Voting_Cons_Wgt`) với trọng số đều hoặc trọng số nội tại $\Delta_{\text{in-fold}}$.
     - Mở rộng Grid Search lên `126` cấu hình (`86` cấu hình khả thi `k_eff == K`, `0 Singleton`, `MaxShare <= 50%`) và Ablation Study lên `11` mô hình.
     - Xuất biểu đồ mới [`09_voting_consensus_matrix.png`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/reports/figures/09_voting_consensus_matrix.png) (đồng bộ sang [`hinh_voting_consensus_matrix.png`](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/images/hinh_voting_consensus_matrix.png)): ARI đa dạng giữa 5 mô hình cơ sở đạt `0.4585 ± 0.1253`.
     - Kết quả đối chứng: Trên Train CV tại $K=10$, `Voting_Cons` đạt `Composite CV` cao nhất (`0.6171` Raw / `0.5882` LW), và `Hard Vote Unif (LW, K=10)` đạt `Test Delta = +0.1229` cao nhất nhóm $K=10$ không Singleton, đạt Out-of-Sample `+19.47%` (`Sharpe = 0.279`, vượt VN100 `+9.28%` và Baseline `+11.33%`), nhưng vẫn thấp hơn Bagging đồng nhất `Consensus Ward (Ledoit–Wolf, K=10)` (`+33.07%`, `Sharpe = 0.610`) do ảnh hưởng từ `GMM`/`Spectral`.
  3. **Cập nhật & Kiểm định Báo cáo LaTeX (`docs/report/`):** Cập nhật Chương 6, Mở đầu, Kết luận, Tài liệu tham khảo (`fred2005`), Phụ lục B; kiểm tra văn phong `kiem_tra.py` và biên dịch lại `main.pdf`.

### Phiên 13 (2026-12-28 – 2026-12-29) - Tinh gọn toàn bộ chuỗi Notebook `02` → `09`, Dọn dẹp dự án & Chạy sạch 2 bộ dữ liệu VN100 / SP100
- **Trạng thái:** Hoàn tất 100% chuỗi thực nghiệm tinh gọn, thuần túy **Phân cụm phân cấp (`02` → `08`)** kèm nhánh đối chứng riêng **K-Means trên PCA (`09`)**, đáp ứng trọn vẹn 4/4 nhiệm vụ của [docs/detai.txt](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/detai.txt). Tất cả 8 notebook đều hỗ trợ chuyển đổi linh hoạt `DATASET = "VN100" | "SP100"` và phần Markdown tổng quát (không gắn cứng số liệu theo 1 thị trường).
- **Những thay đổi chính:**
  1. **Tái cấu trúc & Tinh gọn chuỗi Notebook:**
     - **Notebook 03:** Chỉ giữ chuyển đổi giá điều chỉnh sang chuỗi lợi suất logarit.
     - **Đảo Notebook 04 ↔ 05:** `04_train_test_split.ipynb` (chia Train/Test trước, hỗ trợ chế độ `date` / `ratio`) → `05_correlation_distance.ipynb` (tính Pearson & khoảng cách Mantegna trên Train; đổi `"tiên đề"` → `"tính chất"`, bổ sung công thức Pearson & giải thích 20.000 bộ ba ngẫu nhiên).
     - **Gộp Notebook 07 cũ vào Notebook 06:** Loại bỏ `K-Means`, chỉ giữ đối chiếu **Top-Down (`Bisecting K-Means`, `DIANA`) vs Bottom-Up (4 Linkages)**; chạy lặp 30 lần tính `ARI` thật cho cả 3 phương pháp; đổi thuật ngữ dễ hiểu (`"tất định"` → `"cố định"`, `"bẫy lột vỏ ngoại lai"` → `"hiện tượng tách mã lẻ, dồn siêu cụm"`, `"tái lập"` → `"ổn định qua các lần chạy"`); lược bỏ các chỉ số phụ (`Normalized Entropy`, `Composite Score`, `Block Sub-sampling`, `PCA 2D`, kiểm chứng Euclid ở Mục 3.1); hợp nhất biến `K_RANGE` (mặc định `range(5, 11)`, chọn trực tiếp cấu hình khả thi có Silhouette cao nhất); bổ sung công thức & giải thích ký hiệu cho `SSE`, `DIANA`, `Bottom-Up`, `ARI`, `CCC`, `Silhouette`, `Δ`; xuất `nb06_summary.json`.
     - **Xóa Notebook 07 cũ, đánh số lại `08 → 07` và `09 → 08`:**
       - `07_stability_and_sector.ipynb`: Bỏ `K-Means PCA`, chỉ giữ đúng **2 chỉ số cốt lõi (`ARI` và `Purity`)**, tách Cell 1 thành 3 mục rõ ràng, đổi tên cột `'Số mã ngành ưu thế'` → `'Số mã ngành trùng với ICB'`, bổ sung công thức `Purity` & `ARI`, xuất `nb07_stability_summary.json`.
       - `08_portfolio_backtest.ipynb`: Tinh gọn theo đúng Nhiệm vụ 4b (bỏ RMT/Ledoit-Wolf/Voting/K-Means/GMM/Spectral); giữ chọn đại diện `Medoid` & `MaxSharpe`, tỷ trọng `EW` & `Inv-Vol` (in đầy đủ cả 2 bảng tỷ trọng), đối chứng `Toàn thị trường EW` và `1.000` danh mục ngẫu nhiên Monte Carlo; xuất `nb08_summary.json`.
     - **Tạo mới `09_kmeans_pca_comparison.ipynb`:** Nhánh đối chứng riêng **K-Means trên PCA (`PCA 5D` & `PCA >= 80%`)** so sánh trực diện 1-1 với `Bottom-Up Ward` về `ARI 30 seeds`, `Silhouette`, `Δ`, `ARI liên năm`, `Purity`, `ARI vs Ngành`, và Backtest Out-of-Sample.
  2. **Dọn dẹp mã nguồn & dữ liệu:**
     - Xóa `36` script/cache không liên quan trong `scripts/` và `src/`.
     - Di chuyển `crawl_vn100.py` và `crawl_sp100.py` vào `src/` (cập nhật docstring), xóa hoàn toàn thư mục `scripts/`.
     - Dọn sạch `39` tệp/thư mục dữ liệu đã xử lý & hình ảnh cũ (`data/processed/`, `data/processed_sp100/`, `reports/figures/`), giữ nguyên dữ liệu gốc (`data/raw/`, `data/raw_sp100/`, `data/metadata/`).
  3. **Chạy sạch toàn bộ chuỗi `02` → `09` và lập báo cáo `.md` cho cả 2 bộ dữ liệu:**
     - **`VN100` (`8/8 exit=0`, `1m54s`):** Báo cáo tại [reports/VN100_Pipeline_Execution_Report.md](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/reports/VN100_Pipeline_Execution_Report.md).
       - `Ward K*=10`: `ARI 30 seeds = 1.0000`, `Sil = 0.0296`, `Δ = +0.1389`, `ARI liên năm = 0.3220`, `Purity = 56.12%`.
       - Backtest Test (`447p`): `Medoid (Inv-Vol)` đạt **`+31.49%` (`Sharpe = 0.506`, `MDD = -19.29%`)** vs `VN100 EW` (`+9.28%`, `Sharpe = 0.024`) vs `Monte Carlo 1.000` (`+9.84%`, `Sharpe = 0.002`) vs `K-Means PCA 5D Medoid (Inv-Vol)` (`-0.25%`, `Sharpe = -0.194`).
     - **`SP100` (`8/8 exit=0`, `1m53s`):** Báo cáo tại [reports/SP100_Pipeline_Execution_Report.md](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/reports/SP100_Pipeline_Execution_Report.md).
       - `Ward K*=10`: `ARI 30 seeds = 1.0000`, `Sil = 0.0824`, `Δ = +0.1927`, `ARI liên năm = 0.3796`, `Purity = 69.70%` (`4` cụm `100%`).
       - Backtest Test (`454p`): `Medoid (Inv-Vol)` đạt **`+51.53%` (`Vol = 11.55%`, `Sharpe = 1.650`, `MDD = -9.42%`)**, `Medoid (EW)` đạt **`+55.13%` (`Sharpe = 1.586`)** vs `SP100 EW` (`+47.65%`, `Sharpe = 1.197`) vs `Monte Carlo 1.000` (`+48.08%`, `Sharpe = 0.986`).





