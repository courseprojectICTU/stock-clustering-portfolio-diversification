# Báo cáo Kết quả Chạy Toàn bộ Chuỗi Notebook — Bộ dữ liệu S&P 100 (SP100)

> **Trạng thái chạy tổng thể:** Thành công `8/8` notebooks (`exit code = 0`), tổng thời gian thực thi `1m53s` trên dữ liệu `SP100` sạch hoàn toàn từ dữ liệu gốc (`data/raw_sp100/`).

---

## Tóm tắt Thực thi Chuỗi Notebook (`02` $\to$ `09`)

| STT | Notebook | Thời gian | Trạng thái | Đầu ra chính |
| :---: | :--- | :---: | :---: | :--- |
| 02 | [02_data_preprocessing.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/02_data_preprocessing.ipynb) | `10.9s` | Thành công | `data/processed_sp100/adj_close_clean.csv` (`1207 x 99`) |
| 03 | [03_feature_extraction_returns.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/03_feature_extraction_returns.ipynb) | `7.8s` | Thành công | `data/processed_sp100/log_returns.csv` (`1206 x 99`) |
| 04 | [04_train_test_split.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/04_train_test_split.ipynb) | `9.5s` | Thành công | `train/` (`752 x 99`), `test/` (`454 x 99`) |
| 05 | [05_correlation_distance.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/05_correlation_distance.ipynb) | `10.5s` | Thành công | `train_correlation_matrix.csv`, `train_mantegna_distance_matrix.csv` |
| 06 | [06_algorithm_selection_hierarchical_vs_kmeans.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/06_algorithm_selection_hierarchical_vs_kmeans.ipynb) | `31.4s` | Thành công | `train_clusters_optimal.csv`, `linkage_k_sweep_metrics.csv`, `nb06_summary.json` |
| 07 | [07_stability_and_sector.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/07_stability_and_sector.ipynb) | `14.2s` | Thành công | `cluster_icb_mapping.csv`, `nb07_stability_summary.json` |
| 08 | [08_portfolio_backtest.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/08_portfolio_backtest.ipynb) | `12.3s` | Thành công | `nb08_backtest_metrics.csv`, `nb08_summary.json` |
| 09 | [09_kmeans_pca_comparison.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/09_kmeans_pca_comparison.ipynb) | `15.6s` | Thành công | `nb09_kmeans_vs_ward_comparison.csv`, `nb09_kmeans_backtest_comparison.csv`, `nb09_kmeans_summary.json` |

---

## Chi tiết Kết quả qua từng Notebook

### Notebook 02 — Tiền xử lý Dữ liệu (`02_data_preprocessing.ipynb`)
- **Dữ liệu thô đầu vào:** `101` tệp cổ phiếu S&P 100, kích thước thô ban đầu `1207 ngày × 101 mã` (`2022-01-03` $\to$ `2026-10-23`), có `1.341` ô khuyết (`NaN`).
- **Lọc tỷ lệ bao phủ ($\ge 90\%$):** Loại bỏ `2` mã không đủ dữ liệu là `SNDK` (`426/1207 = 35.29%`) và `GEV` (`647/1207 = 53.60%`), giữ lại **`99` mã**.
- **Khử ngày nghỉ lễ & khuyết cục bộ:** `0` ngày ngoài lịch giao dịch chung và `0` ô khuyết cục bộ $\Rightarrow$ dữ liệu sạch `100%` (`NaN = 0.00%`).
- **Đầu ra:** `data/processed_sp100/adj_close_clean.csv` (`1207 × 99`, `2131.63 KB`).

### Notebook 03 — Tính Lợi suất Logarit (`03_feature_extraction_returns.ipynb`)
- **Chuyển đổi lợi suất logarit:** $r_{i,t} = \ln(P_{i,t} / P_{i,t-1})$ từ ma trận giá `1207 × 99`.
- **Kiểm tra chất lượng:** `1206 phiên × 99 mã`, `NaN = 0`, `Inf = 0`; giá trị lợi suất nằm trong khoảng `[-0.4326, +0.3071]`.
- **Đầu ra:** `data/processed_sp100/log_returns.csv`.

### Notebook 04 — Chia Tập Train / Test (`04_train_test_split.ipynb`)
- **Chế độ chia:** Theo mốc thời gian `2024-12-31`.
  - **Tập Train:** `752 phiên × 99 mã` (`2022-01-04` $\to$ `2024-12-31`).
  - **Tập Test:** `454 phiên × 99 mã` (`2025-01-02` $\to$ `2026-10-23`).
- **Tỷ số ổn định mẫu ($Q = T / N$):** $Q_{\text{train}} = 7.60$, $Q_{\text{test}} = 4.59$ (đều đạt chuẩn $\ge 3.0$).
- **Đầu ra:** `data/processed_sp100/train/` và `data/processed_sp100/test/`.

### Notebook 05 — Ma trận Tương quan & Khoảng cách Mantegna (`05_correlation_distance.ipynb`)
- **Thống kê cặp trên tập Train (`99 × 99`):**
  - Tương quan Pearson $\rho_{ij}$: `Mean = 0.2991`, `Min = -0.0570`, `Max = 0.9977`.
  - Khoảng cách Mantegna $d_{ij} = \sqrt{2(1 - \rho_{ij})}$: `Mean = 1.1771`, `Min = 0.0679`, `Max = 1.4540`.
- **Kiểm chứng 4 tính chất khoảng cách chuẩn:** Không âm (`True`), Đối xứng (`True`), Đồng nhất (`True`), Bất đẳng thức tam giác (`20.000 / 20.000` bộ ba hợp lệ, `0` vi phạm).
- **Đầu ra:** `train_correlation_matrix.csv`, `train_mantegna_distance_matrix.csv`.

### Notebook 06 — Phân cụm Phân cấp: Top-Down vs Bottom-Up, 4 Tiêu chí Liên kết & Chọn $K^*$ (`06_algorithm_selection_hierarchical_vs_kmeans.ipynb`)
- **So sánh tại mốc thử $K = 6$ & Độ ổn định 30 lần chạy (`ARI`):**
  - `Top-Down Bisecting K-Means`: `ARI = 0.6996 ± 0.1009`, $\Delta = +0.1348$, kích thước `[36, 32, 14, 11, 3, 3]`.
  - `Top-Down DIANA`: `ARI = 1.0000` (cố định), $\Delta = +0.1815$, kích thước `[40, 31, 17, 8, 2, 1]` (vẫn xuất hiện cụm 1 mã).
  - `Bottom-Up (Single / Complete / Average / Ward)`: `ARI = 1.0000` (cố định 100%).
- **Hệ số Cophenetic (`CCC`) của 4 tiêu chí Bottom-Up:** `Single = 0.7157`, `Complete = 0.7309`, `Average = 0.8239`, `Ward = 0.6579`.
- **Quét `K_RANGE = 5..10` (`24` cấu hình):** Có **`7` cấu hình khả thi** (`0` cụm đơn lẻ & `MaxShare <= 50%`), gồm `6` cấu hình `Ward` và `1` cấu hình `Complete (K=10)`.
- **Cấu hình tối ưu được chọn:** **`Ward Linkage | K* = 10`** (`Silhouette = 0.0824`, $\Delta = +0.1927$, `MaxShare = 21.2%`, kích thước `[21, 14, 12, 11, 10, 9, 9, 7, 3, 3]`).
- **Biểu đồ xuất:** `06_topdown_vs_bottomup_sp100.png`, `06_dendrograms_4_linkages_sp100.png`, `06_k_sweep_4_linkages_sp100.png`, `06_clustermap_optimal_sp100.png`.

### Notebook 07 — Độ ổn định Liên pha & Đối chiếu Phân ngành (`07_stability_and_sector.ipynb`)
- **Độ ổn định liên pha (`ARI` qua 3 năm `2022 [250p]`, `2023 [250p]`, `2024 [252p]`):**
  - `ARI` trung bình giữa 3 năm độc lập: **`0.3796 ± 0.0396`** (`2022 vs 2023 = 0.4254`, `2023 vs 2024 = 0.3846`, `2022 vs 2024 = 0.3288`).
  - `ARI` từng năm so với Toàn kỳ Train: `2022 = 0.3961`, `2023 = 0.5359`, `2024 = 0.4231` (Trung bình: **`0.4517 ± 0.0606`**).
- **Đối chiếu 10 cụm với 11 nhóm ngành chuẩn (`SP100`):**
  - **`Overall Purity = 69.70%`** (có **`4` cụm đạt `Purity = 100%`**: Cụm 1 Dầu khí `[COP, CVX, XOM]`, Cụm 2 Công nghiệp Quốc phòng `[GD, LMT, RTX]`, Cụm 3 Chăm sóc sức khỏe `10` mã, Cụm 6 Công nghệ thông tin `12` mã).
  - **`ARI vs Ngành = 0.4194`**.
- **Biểu đồ xuất:** `07_temporal_stability_ari_sp100.png`, `07_crosstab_clusters_vs_sector_sp100.png`.

### Notebook 08 — Danh mục Đa dạng hóa & Backtest Tập Test (`08_portfolio_backtest.ipynb`)
- **10 mã đại diện `Medoid` (`Ward K*=10`):** `XOM, GD, JNJ, KO, DUK, LRCX, BKNG, MSFT, BAC, MA`.
- **Kết quả Backtest Out-of-Sample (`454` phiên Test, `2025-01-02` $\to$ `2026-10-23`):**

| Chiến lược | Số mã | Lợi suất tích lũy (%) | Lợi suất năm hóa (%) | Biến động năm hóa (%) | Sharpe Ratio | Max Drawdown (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Phân cụm Medoid (Inv-Vol)** | **10** | **+51.53%** | **+23.07%** | **11.55%** | **1.650** | **-9.42%** |
| **Phân cụm Medoid (Equal-Weight)** | **10** | **+55.13%** | **+24.37%** | **12.85%** | **1.586** | **-11.47%** |
| Phân cụm MaxSharpe (Equal-Weight) | 10 | +50.68% | +22.76% | 15.92% | 1.178 | -16.77% |
| Phân cụm MaxSharpe (Inv-Vol) | 10 | +44.16% | +20.30% | 15.15% | 1.076 | -15.17% |
| Toàn thị trường SP100 (Equal-Weight) | 99 | +47.65% | +21.63% | 14.73% | 1.197 | -16.50% |
| Ngẫu nhiên Monte Carlo (TB 1.000 lần) | 10 | +48.08% | +21.26% | 17.47% | 0.986 | -17.14% |

- **Biểu đồ xuất:** `08_out_of_sample_backtest_sp100.png`.

### Notebook 09 — Đối chứng K-Means trên Đặc trưng Rút gọn PCA (`09_kmeans_pca_comparison.ipynb`)
- **Rút gọn chiều PCA:** `PCA 5D` giữ `30.65%` phương sai; để giữ $\ge 80\%$ phương sai (`80.50%`) cần `46` thành phần chính.
- **So sánh tại $K^* = 10$:**
  - `Bottom-Up (Ward)`: `ARI (30 seeds) = 1.0000`, `Silhouette = 0.0824`, $\Delta = +0.1927$, `Singletons = 0`, `Purity = 69.70%`, `ARI liên năm = 0.3796`, `ARI vs Ngành = 0.4194`.
  - `K-Means (PCA 5D)`: `ARI (30 seeds) = 0.7906`, `Silhouette = 0.0792`, $\Delta = +0.1933$, `Singletons = 0`, `Purity = 64.65%`, `ARI liên năm = 0.3252`, `ARI vs Ngành = 0.3285`.
  - `K-Means (PCA 46D - 80%)`: `ARI (30 seeds) = 0.5193`, `Silhouette = 0.0792`, $\Delta = +0.1976$, `Singletons = 0`, `Purity = 67.68%`, `ARI vs Ngành = 0.4020`.
- **So sánh Backtest Out-of-Sample:**
  - `Bottom-Up Ward Medoid (Inv-Vol)`: `+51.53%` (`Vol = 11.55%`, `Sharpe = 1.650`, **`MDD = -9.42%`** — rủi ro thấp nhất!).
  - `Bottom-Up Ward Medoid (EW)`: `+55.13%` (`Vol = 12.85%`, `Sharpe = 1.586`, `MDD = -11.47%`).
  - `K-Means PCA 5D Medoid (Inv-Vol)`: `+60.48%` (`Vol = 12.43%`, `Sharpe = 1.790`, `MDD = -10.54%`).
  - `K-Means PCA 5D Medoid (EW)`: `+65.80%` (`Vol = 14.34%`, `Sharpe = 1.679`, `MDD = -12.35%`).
  - `Toàn thị trường SP100 (EW)`: `+47.65%` (`Vol = 14.73%`, `Sharpe = 1.197`, `MDD = -16.50%`).
- **Biểu đồ xuất:** `09_kmeans_pca_vs_hierarchical_sp100.png`.
