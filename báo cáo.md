# Báo cáo phân tích project: Phân nhóm cổ phiếu phục vụ đa dạng hóa danh mục đầu tư

> **Môn học:** Học máy (Machine Learning) – Học kỳ 7
> **Nhóm 1 – Lớp CNTT K22G:** Trần Phương Đoàn (DTC235200199), Hà Văn Dũng (DTC235200121)
> **Giảng viên:** Nguyễn Tuấn Anh
> **Thời điểm phân tích:** 23/12/2026 (dựa trên trạng thái thực tế của repository)

---

## 1. Nội hàm của project

Project là một tiểu luận học phần Học máy, giải bài toán **phân nhóm cổ phiếu theo mức độ đồng biến động giá (price co-movement)** trên rổ chỉ số **VN100** của sàn HOSE, từ đó xây dựng danh mục đầu tư đa dạng hóa nhằm giảm rủi ro phi hệ thống theo lý thuyết Markowitz.

Cách tiếp cận tổng thể gồm 3 lớp phương pháp chồng lên nhau:

1. **Biểu diễn quan hệ:** lợi suất logarit → hệ số tương quan Pearson → khoảng cách siêu mêtric Mantegna $d(i,j) = \sqrt{2(1 - \rho_{ij})}$, khắc phục nghịch lý khoảng cách Euclid và thỏa mãn 4 tiên đề mêtric.
2. **Mô hình phân cụm (học không giám sát):** đối chứng 3 trường phái (K-Means phẳng, phân cấp Top-Down, phân cấp Bottom-Up), chốt **Agglomerative Hierarchical Clustering** làm mô hình chính, **K-Means trên PCA 5D** làm baseline. Khảo sát 4 tiêu chí liên kết (Single, Complete, Average, Ward), chốt **Ward Linkage với K\* = 10 cụm**.
3. **Đánh giá và ứng dụng:** độ ổn định liên pha bằng Adjusted Rand Index (ARI), đối chiếu cụm với 11–12 nhóm ngành chuẩn ICB, rồi backtest danh mục chọn đại diện mỗi cụm trên giai đoạn Out-of-Sample. Ở Mốc 3, mô hình được nâng cấp thêm khử nhiễu ma trận tương quan (RMT Marchenko–Pastur, Ledoit–Wolf) và học tổ hợp (Consensus/Bagging, Voting đa mô hình).

Triết lý xuyên suốt là **evidence-based**: mọi quyết định kỹ thuật đều được đưa lên bàn cân so sánh thực nghiệm và chốt bằng chỉ số định lượng (đã hệ thống thành chuỗi 9 quyết định có bằng chứng).

## 2. Input của project

| Nhóm input | Chi tiết |
| :--- | :--- |
| **Dữ liệu giá thô** | 100 mã VN100 (HOSE), OHLCV từ **01/01/2022 đến 23/10/2026 (~5 năm)**, lưu 100 file CSV tại `data/raw/`. Nguồn cào: vnstock3, fallback Yahoo Finance. |
| **Metadata** | Bảng 100 mã kèm nhóm VN30/VNMidCap và phân ngành ICB tại `data/metadata/vn100_symbols.csv`. |
| **Sau tiền xử lý** | Lọc 2 mã thiếu dữ liệu (VTP, NAB), bỏ 68 ngày nghỉ lễ, điền khuyết Forward-fill → ma trận giá sạch **98 mã × 1.187 phiên** (`adj_close`). |
| **Đặc trưng** | Ma trận lợi suất logarit **1.186 phiên × 98 mã**; ma trận tương quan Pearson và khoảng cách Mantegna **98 × 98**; bảng 8 chỉ số tài chính của 98 mã. |
| **Chia dữ liệu** | Train In-Sample 2022–2024 (**739 phiên lợi suất**, tỷ số RMT $Q = 7,54$) / Test Out-of-Sample 2025–2026 (**447 phiên**). |
| **Input trực tiếp của mô hình** | Ma trận khoảng cách Mantegna trên tập Train (`train_mantegna_distance_matrix.csv`), đối chứng với lợi suất gốc và không gian PCA cho K-Means. |

## 3. Output của project

**Kết quả khoa học chính:**

| Nội dung | Kết quả tiêu biểu |
| :--- | :--- |
| Chọn linkage | CCC: Average 0,9046, Single 0,8664, Complete 0,6760, Ward 0,3615. Chỉ 11/52 cấu hình đạt chuẩn danh mục (0 Singleton, MaxShare ≤ 50%), 100% thuộc Ward. |
| Chốt số cụm | **Ward, K\* = 10**: Silhouette 0,0296, Δ = +0,1389, kích thước cụm [21, 19, 13, 10, 10, 8, 7, 4, 3, 3], 0 Singleton. |
| Đối chiếu baseline | K-Means PCA 5D: Δ = +0,0771; PCA 45D: Δ = +0,0224 (Ward gấp 1,8 lần và 6,2 lần). |
| Độ ổn định liên pha | ARI trung bình **0,3220 ± 0,0142** giữa 3 pha 2022–2023–2024; pha Downtrend 2022 đạt ARI 0,5686 so với toàn kỳ Train. |
| Đối chiếu ngành ICB | NMI 0,5339, V-Measure 0,5339, ARI với ICB 0,2895; 3 cụm thuần khiết 100% (13 ngân hàng, 4 hóa chất/phân bón, 3 họ Vingroup); phát hiện cụm liên ngành Chứng khoán + Thép (High-Beta). |
| Mốc 3 – khử nhiễu | κ ma trận tương quan: Raw 572,45 → Ledoit–Wolf 491,32 → RMT-MP 89,51 (giảm 6,4 lần); Grid Search 126 cấu hình, 86 khả thi; Ablation Study 11 mô hình. |
| Backtest Out-of-Sample | Danh mục **Consensus Ward (Ledoit–Wolf, K=10) [Medoid + InvVol]**: **+33,07%**, Sharpe **0,610**, MDD −18,07% (10 mã: MBB, VHM, TMS, VNM, VCI, NVL, GVR, MWG, DCM, PC1). So với VN100 Equal-Weighted (+9,28%, Sharpe 0,030) và Monte Carlo 1.000 danh mục ngẫu nhiên (+9,87%, Sharpe 0,022). |

**Artifacts xuất bản:**

- **9 notebook** hoàn chỉnh (01–09) tại `notebooks/`, chạy tái lập được, tự định vị `PROJECT_ROOT`.
- **Dữ liệu kết quả:** 98×98 correlation/distance, nhãn cụm 98 mã (`train_clusters_optimal.csv`), ánh xạ cụm–ngành ICB, các file JSON/CSV tóm tắt từng mốc (`nb07_summary.json`, `nb08_stability_summary.json`, `nb09_summary.json`, `nb09_grid_search_cv.csv`, `nb09_ablation_cv.csv`, `nb09_backtest_metrics.csv`).
- **Báo cáo tiểu luận XeLaTeX** tại `docs/report/` (frontmatter, 6 chương, kết luận, tài liệu tham khảo, phụ lục A/B), biên dịch thành `main.pdf` (khoảng 78 trang, chuẩn 0 Overfull theo AGENT.md).
- **Slide thuyết trình 10 trang** (`reports/Voting_Consensus_Clustering_10_Slides.pptx`) và kịch bản 5W2H + Q&A vấn đáp (`docs/kich_ban_thuyet_trinh_voting_consensus.md`).
- **Web app trực quan** tại `web_app/` (chạy ở http://127.0.0.1:8000), hỗ trợ kiểm toán dữ liệu, biểu đồ phân phối khoảng cách, heatmap tương quan, là công cụ phụ trợ ngoài pipeline chính.

## 4. Tình trạng thực tế của project

**Điểm mạnh – phần đã hoàn thành:**

- Hoàn thành **10/10 bước thực nghiệm** theo ghi chú `docs/note_dua_vao_bao_cao.md`, trải đủ 3 mốc kiểm tra (KT1, KT2, KT3), dữ liệu và số liệu kết quả khớp 100% với các file JSON/CSV đã kiểm tra.
- **Git sạch** tại nhánh `feat/voting-consensus-clustering`, 4 commit mới nhất về học tổ hợp Voting/Consensus và tài liệu thuyết trình, đã có remote `origin/main` đồng bộ.
- Báo cáo Master LaTeX đầy đủ cấu trúc, `main.pdf` (12,6 MB) được dựng lại lần cuối ngày 07/12/2026, sau khi tích hợp Chương 6 về Voting/Consensus Clustering.

**Điểm lệch cần lưu ý (so với kiến trúc mô tả trong AGENT.md):**

1. **Module `src/` chưa đầy đủ.** AGENT.md mô tả codebase gồm `data_loader.py`, `metrics.py`, `clustering.py`, `evaluation.py`, `portfolio.py`, nhưng thực tế git chỉ theo dõi `src/data_loader.py`. Các module `preprocessing`, `clustering`, `evaluation` chỉ còn sót lại dạng `.pyc` trong `__pycache__`, không có mã nguồn `.py`. Toàn bộ pipeline thực tế đang nằm tự chứa bên trong các notebook và `web_app/preprocessing.py`. Nếu cần tái sử dụng hoặc chấm điểm cấu trúc mã nguồn, nhóm nên tái lập các module này từ code trong notebook.
2. **Tài liệu nội bộ chưa nhất quán hoàn toàn.** `docs/note_dua_vao_bao_cao.md` (Mục 16.2) vẫn ghi Purity 60,20% với 59/98 mã trên 11 ngành, trong khi file `nb08_stability_summary.json` và báo cáo LaTeX đã cập nhật về 56,12% với 55/98 mã trên 12 nhóm ICB. Khi viết báo cáo cuối cần dùng số liệu từ JSON (56,12%).
3. **Còn lại chủ yếu là phần trình bày.** Khối lượng khoa học đã trọn vẹn; công việc còn lại nằm ở khâu hoàn thiện báo cáo tổng kết cuối kỳ, bảo vệ trước hội đồng và dọn dẹp mã nguồn cho khớp kiến trúc đã công bố.
