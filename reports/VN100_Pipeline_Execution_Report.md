# Báo cáo Kết quả Chạy Toàn bộ Chuỗi Notebook — Bộ dữ liệu VN100

> **Trạng thái chạy tổng thể:** Thành công `8/8` notebooks (`exit code = 0`), tổng thời gian thực thi `1m54s` trên dữ liệu `VN100` sạch hoàn toàn từ dữ liệu gốc (`data/raw/`).

---

## Tóm tắt Thực thi Chuỗi Notebook (`02` $\to$ `09`)

| STT | Notebook | Thời gian | Trạng thái | Đầu ra chính |
| :---: | :--- | :---: | :---: | :--- |
| 02 | [02_data_preprocessing.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/02_data_preprocessing.ipynb) | `16.3s` | Thành công | `data/processed/adj_close_clean.csv` (`1187 x 98`) |
| 03 | [03_feature_extraction_returns.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/03_feature_extraction_returns.ipynb) | `8.3s` | Thành công | `data/processed/log_returns.csv` (`1186 x 98`) |
| 04 | [04_train_test_split.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/04_train_test_split.ipynb) | `9.6s` | Thành công | `train/` (`739 x 98`), `test/` (`447 x 98`) |
| 05 | [05_correlation_distance.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/05_correlation_distance.ipynb) | `9.8s` | Thành công | `train_correlation_matrix.csv`, `train_mantegna_distance_matrix.csv` |
| 06 | [06_algorithm_selection_hierarchical_vs_kmeans.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/06_algorithm_selection_hierarchical_vs_kmeans.ipynb) | `28.5s` | Thành công | `train_clusters_optimal.csv`, `linkage_k_sweep_metrics.csv`, `nb06_summary.json` |
| 07 | [07_stability_and_sector.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/07_stability_and_sector.ipynb) | `14.4s` | Thành công | `cluster_icb_mapping.csv`, `nb07_stability_summary.json` |
| 08 | [08_portfolio_backtest.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/08_portfolio_backtest.ipynb) | `11.5s` | Thành công | `nb08_backtest_metrics.csv`, `nb08_summary.json` |
| 09 | [09_kmeans_pca_comparison.ipynb](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/notebooks/09_kmeans_pca_comparison.ipynb) | `14.5s` | Thành công | `nb09_kmeans_vs_ward_comparison.csv`, `nb09_kmeans_backtest_comparison.csv`, `nb09_kmeans_summary.json` |

---

## Chi tiết Kết quả qua từng Notebook

### Notebook 02 — Tiền xử lý Dữ liệu (`02_data_preprocessing.ipynb`)
- **Dữ liệu thô đầu vào:** `100` tệp cổ phiếu VN100, kích thước thô ban đầu `1255 ngày × 100 mã` (`2022-01-03` $\to$ `2026-10-23`), có `1.525` ô khuyết (`NaN`).
- **Lọc tỷ lệ bao phủ ($\ge 90\%$):** Loại bỏ `2` mã không đủ dữ liệu là `VTP` (`684/1255 = 54.50%`) và `NAB` (`686/1255 = 54.66%`), giữ lại **`98` mã**.
- **Khử ngày nghỉ lễ toàn thị trường (`Volume = 0`):** Loại bỏ `68` ngày không giao dịch $\Rightarrow$ còn **`1187` phiên thực tế**.
- **Xử lý khuyết cục bộ (`48` ô trên `CTR`, `HHV`, `EVF`):** Sau điền khuyết còn `0` ô `NaN` (`0.00%`).
- **Đầu ra:** `data/processed/adj_close_clean.csv` (`1187 × 98`, `1574.34 KB`).

### Notebook 03 — Tính Lợi suất Logarit (`03_feature_extraction_returns.ipynb`)
- **Chuyển đổi lợi suất logarit:** $r_{i,t} = \ln(P_{i,t} / P_{i,t-1})$ từ ma trận giá `1187 × 98`.
- **Kiểm tra chất lượng:** `1186 phiên × 98 mã`, `NaN = 0`, `Inf = 0`; giá trị lợi suất nằm trong khoảng `[-0.6886, +0.3431]`.
- **Đầu ra:** `data/processed/log_returns.csv`.

### Notebook 04 — Chia Tập Train / Test (`04_train_test_split.ipynb`)
- **Chế độ chia:** Theo mốc thời gian `2024-12-31`.
  - **Tập Train:** `739 phiên × 98 mã` (`2022-01-05` $\to$ `2024-12-31`).
  - **Tập Test:** `447 phiên × 98 mã` (`2025-01-02` $\to$ `2026-10-23`).
- **Tỷ số ổn định mẫu ($Q = T / N$):** $Q_{\text{train}} = 7.54$, $Q_{\text{test}} = 4.56$ (đều đạt chuẩn $\ge 3.0$).
- **Đầu ra:** `data/processed/train/` (`train_adj_close.csv`, `train_log_returns.csv`) và `data/processed/test/` (`test_adj_close.csv`, `test_log_returns.csv`).

### Notebook 05 — Ma trận Tương quan & Khoảng cách Mantegna (`05_correlation_distance.ipynb`)
- **Thống kê cặp trên tập Train (`98 × 98`):**
  - Tương quan Pearson $\rho_{ij}$: `Mean = 0.3697`, `Min = 0.0137`, `Max = 0.9039`.
  - Khoảng cách Mantegna $d_{ij} = \sqrt{2(1 - \rho_{ij})}$: `Mean = 1.1156`, `Min = 0.4383`, `Max = 1.4045`.
- **Kiểm chứng 4 tính chất khoảng cách chuẩn:** Không âm (`True`), Đối xứng (`True`), Đồng nhất (`True`), Bất đẳng thức tam giác (`20.000 / 20.000` bộ ba hợp lệ, `0` vi phạm).
- **Đầu ra:** `train_correlation_matrix.csv`, `train_mantegna_distance_matrix.csv`.

### Notebook 06 — Phân cụm Phân cấp: Top-Down vs Bottom-Up, 4 Tiêu chí Liên kết & Chọn $K^*$ (`06_algorithm_selection_hierarchical_vs_kmeans.ipynb`)
- **So sánh tại mốc thử $K = 6$ & Độ ổn định 30 lần chạy (`ARI`):**
  - `Top-Down Bisecting K-Means`: `ARI = 0.5210 ± 0.0994`, $\Delta = +0.0938$, kích thước `[26, 24, 17, 15, 11, 5]`.
  - `Top-Down DIANA`: `ARI = 1.0000` (cố định), $\Delta = +0.2122$, nhưng dồn siêu cụm `[90, 4, 1, 1, 1, 1]`.
  - `Bottom-Up (Single / Complete / Average / Ward)`: `ARI = 1.0000` (cố định 100%).
- **Hệ số Cophenetic (`CCC`) của 4 tiêu chí Bottom-Up:** `Single = 0.8664`, `Complete = 0.6760`, `Average = 0.9046`, `Ward = 0.3615`.
- **Quét `K_RANGE = 5..10` (`24` cấu hình):** Chỉ có **`6` cấu hình khả thi** (`0` cụm đơn lẻ & `MaxShare <= 50%`), toàn bộ thuộc `Ward`.
- **Cấu hình tối ưu được chọn:** **`Ward Linkage | K* = 10`** (`Silhouette = 0.0296`, $\Delta = +0.1389$, `MaxShare = 21.4%`, kích thước `[21, 19, 13, 10, 10, 8, 7, 4, 3, 3]`).
- **Biểu đồ xuất:** `06_topdown_vs_bottomup_vn100.png`, `06_dendrograms_4_linkages_vn100.png`, `06_k_sweep_4_linkages_vn100.png`, `06_clustermap_optimal_vn100.png`.

### Notebook 07 — Độ ổn định Liên pha & Đối chiếu Phân ngành (`07_stability_and_sector.ipynb`)
- **Độ ổn định liên pha (`ARI` qua 3 năm `2022 [245p]`, `2023 [247p]`, `2024 [247p]`):**
  - `ARI` trung bình giữa 3 năm độc lập: **`0.3220 ± 0.0142`** (`2022 vs 2023 = 0.3074`, `2023 vs 2024 = 0.3173`, `2022 vs 2024 = 0.3413`).
  - `ARI` từng năm so với Toàn kỳ Train: `2022 = 0.5686`, `2023 = 0.3623`, `2024 = 0.3427` (Trung bình: **`0.4245 ± 0.1022`**).
- **Đối chiếu 10 cụm với 12 nhóm ngành chuẩn ICB cấp 1:**
  - `Overall Purity = 56.12%` (trong đó `3` cụm đạt `Purity = 100%`: Cụm 3 Hóa chất, Cụm 6 Ngân hàng, Cụm 8 Bất động sản Vingroup).
  - `ARI vs Ngành = 0.2895`.
- **Biểu đồ xuất:** `07_temporal_stability_ari_vn100.png`, `07_crosstab_clusters_vs_sector_vn100.png`.

### Notebook 08 — Danh mục Đa dạng hóa & Backtest Tập Test (`08_portfolio_backtest.ipynb`)
- **10 mã đại diện `Medoid` (`Ward K*=10`):** `GVR, SSI, DCM, PVT, MWG, MBB, PDR, VHM, TMS, VNM`.
- **Kết quả Backtest Out-of-Sample (`447` phiên Test, `2025-01-02` $\to$ `2026-10-23`):**

| Chiến lược | Số mã | Lợi suất tích lũy (%) | Lợi suất năm hóa (%) | Biến động năm hóa (%) | Sharpe Ratio | Max Drawdown (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Phân cụm Medoid (Inv-Vol)** | **10** | **+31.49%** | **+15.43%** | **21.59%** | **0.506** | **-19.29%** |
| **Phân cụm Medoid (Equal-Weight)** | **10** | **+28.40%** | **+14.09%** | **22.31%** | **0.430** | **-21.12%** |
| Phân cụm MaxSharpe (Equal-Weight) | 10 | -20.70% | -13.08% | 19.48% | -0.903 | -35.77% |
| Phân cụm MaxSharpe (Inv-Vol) | 10 | -40.95% | -29.69% | 17.30% | -1.976 | -48.57% |
| Toàn thị trường VN100 (Equal-Weight) | 98 | +9.28% | +5.00% | 21.13% | 0.024 | -21.28% |
| Ngẫu nhiên Monte Carlo (TB 1.000 lần) | 10 | +9.84% | +4.58% | 23.06% | 0.002 | -26.60% |

- **Biểu đồ xuất:** `08_out_of_sample_backtest_vn100.png`.

### Notebook 09 — Đối chứng K-Means trên Đặc trưng Rút gọn PCA (`09_kmeans_pca_comparison.ipynb`)
- **Rút gọn chiều PCA:** `PCA 5D` giữ `23.21%` phương sai; để giữ $\ge 80\%$ phương sai (`80.48%`) cần `50` thành phần chính.
- **So sánh tại $K^* = 10$:**
  - `Bottom-Up (Ward)`: `ARI (30 seeds) = 1.0000`, `Silhouette = 0.0296`, $\Delta = +0.1389$, `Singletons = 0`, `Purity = 56.12%`, `ARI liên năm = 0.3220`.
  - `K-Means (PCA 5D)`: `ARI (30 seeds) = 0.7756`, `Silhouette = 0.0273`, $\Delta = +0.1370$, `Singletons = 0`, `Purity = 55.10%`, `ARI liên năm = 0.2915`.
  - `K-Means (PCA 50D - 80%)`: `ARI (30 seeds) = 0.4234`, `Silhouette = 0.0238`, $\Delta = +0.1172$, `Singletons = 2`, `Purity = 48.98%`.
- **So sánh Backtest Out-of-Sample:**
  - `Bottom-Up Ward Medoid (Inv-Vol)`: **`+31.49%` (`Sharpe = 0.506`)** vs `K-Means PCA 5D Medoid (Inv-Vol)`: `-0.25%` (`Sharpe = -0.194`).
  - `Bottom-Up Ward Medoid (EW)`: **`+28.40%` (`Sharpe = 0.430`)** vs `K-Means PCA 5D Medoid (EW)`: `+2.10%` (`Sharpe = -0.135`).
- **Biểu đồ xuất:** `09_kmeans_pca_vs_hierarchical_vn100.png`.
