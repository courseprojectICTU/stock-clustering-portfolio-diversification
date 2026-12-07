# Kịch bản thuyết trình 10 slide: Voting & Consensus Clustering (Khung 5W2H)

- **Slide đi kèm:** [`reports/Voting_Consensus_Clustering_10_Slides.pptx`](../reports/Voting_Consensus_Clustering_10_Slides.pptx)
- **Tổng thời lượng dự kiến:** **6 – 7 phút** (trung bình 35–40 giây/slide) + hỏi đáp.
- **Phong cách nói:** Tự nhiên, ngắn gọn, đi thẳng vào con số và lý do kỹ thuật.

---

## Slide 01/10 — Trang bìa & Khung 5W2H tổng quan *(~30 giây)*
> **Lời nói:**
> "Dạ thưa thầy và các bạn, hôm nay em xin trình bày phần mở rộng **Học tổ hợp bằng Voting và Consensus Clustering** cho bài toán phân nhóm cổ phiếu VN100 phục vụ đa dạng hóa danh mục đầu tư.
> Nhìn nhanh theo khung 5W2H trên slide: bài toán kết hợp **5 thuật toán phân cụm khác loại** trên tập **98 mã VN100** chia làm 2 giai đoạn **Train 2022–2024** và **Test 2025–2026**, nhằm giảm nhiễu vùng ranh giới và giữ được `0` cụm đơn lẻ ở mức $K=10$."
>
> **Chuyển tiếp:** *"Trước hết, vì sao chúng ta cần kết hợp nhiều mô hình?"*

---

## Slide 02/10 — WHY & WHAT: 3 phương pháp kết hợp tiêu biểu *(~40 giây)*
> **Lời nói:**
> "Ở luồng trước, mô hình đơn lẻ **Ward Raw** tuy tách tương quan tốt nhưng vẫn có tới **46/98 mã mang Silhouette âm** ở vùng biên và độ ổn định **CV ARI chỉ đạt 0.6138**.
> Trong Học tổ hợp có 3 phương pháp kết hợp tiêu biểu:
> - Thứ nhất là **Bagging**: huấn luyện song song trên các mẫu tái lấy mẫu bootstrap để **giảm phương sai**, tiêu biểu như Random Forest hay Consensus Ward.
> - Thứ hai là **Boosting**: huấn luyện tuần tự, mô hình sau sửa lỗi cho mô hình trước để **giảm thiên lệch**, như AdaBoost và Gradient Boosting.
> - Thứ ba là **Stacking và Voting**: kết hợp nhiều mô hình **khác loại** thông qua mô hình meta hoặc cơ chế bỏ phiếu. Trong bài toán phân cụm, hướng này chính là **Voting và Consensus Clustering**."
>
> **Chuyển tiếp:** *"Vậy khi áp dụng Voting vào phân cụm không giám sát, có khó khăn gì khác với phân loại?"*

---

## Slide 03/10 — WHAT & WHY: Voting / Consensus Clustering trong phân cụm *(~40 giây)*
> **Lời nói:**
> "Khó khăn lớn nhất là **nhãn cụm bị hoán vị tự do**: Cụm số 1 của Ward có thể chính là Cụm số 4 của K-Means, nên mình không thể đếm nhãn trực tiếp để bỏ phiếu như bài toán phân loại.
> Để giải quyết, nhóm áp dụng hai cách:
> - **Hard Voting** dùng thuật toán **Hungarian** căn chỉnh nhãn các mô hình về cùng hệ quy chiếu rồi mới bỏ phiếu đa số.
> - **Consensus Clustering** bỏ qua tên nhãn, chỉ xét **từng cặp cổ phiếu $(i, j)$ có nằm cùng cụm hay không** qua ma trận đồng thuận $C_{ij}$.
> Để tổ hợp hiệu quả theo Bài 9, hai điều kiện bắt buộc đều đã thỏa: mỗi mô hình thành phần đều tách tương quan tốt hơn ngẫu nhiên ($\Delta > 0$) và đủ đa dạng với **ARI trung bình 0.4585**."
>
> **Chuyển tiếp:** *"Sau đây là 4 bước cụ thể để chạy Consensus Clustering trên dữ liệu VN100."*

---

## Slide 04/10 — HOW • Bước 1: Chạy 5 thuật toán khác loại *(~35 giây)*
> **Lời nói:**
> "**Bước 1**, nhóm đưa cùng một bộ dữ liệu Train gồm **739 phiên × 98 mã** đã làm mượt ma trận tương quan bằng **Ledoit–Wolf**, cố định $K=10$, vào **5 thuật toán thuộc 4 họ khác nhau**:
> - Họ phân cấp gộp dần gồm **Ward Linkage** và **Complete Linkage**;
> - Họ phân hoạch tâm cụm gồm **K-Means (PCA 5D)**;
> - Mô hình xác suất gồm **GMM (PCA 5D)**;
> - Và phân cụm đồ thị gồm **Spectral Clustering**.
> Mức đóng góp theo độ tách biệt tương quan $\Delta$ của cả 5 mô hình khá cân bằng, từ **17.06% đến 22.71%**."
>
> **Chuyển tiếp:** *"Từ 5 kết quả phân cụm độc lập đó, em chuyển sang Bước 2."*

---

## Slide 05/10 — HOW • Bước 2: So sánh cặp & tính đồng thuận $C_{ij}$ *(~40 giây)*
> **Lời nói:**
> "**Bước 2**, thay vì nhìn nhãn cụm, ta xét từng cặp cổ phiếu: cùng cụm ghi **1**, khác cụm ghi **0**, rồi lấy trung bình theo công thức $C_{ij} = \frac{1}{M}\sum I(L_i^{(m)} = L_j^{(m)})$.
> Bảng phía dưới là số liệu thực tế trên VN100 với $M=5$:
> - Cặp cùng lõi ngành Ngân hàng **MBB – ACB**: cả 5/5 thuật toán xếp chung, $C_{ij} = \mathbf{1.00}$.
> - Cặp đồng pha High-Beta **SSI – HPG**: 4/5 thuật toán đồng ý, $C_{ij} = \mathbf{0.80}$.
> - Cặp vùng ranh giới **VCB – TCB**: chỉ 2/5 đồng ý, $C_{ij} = \mathbf{0.40}$.
> - Còn **MBB – VNM** thuộc hai nhóm hoàn toàn tách biệt nên $C_{ij} = \mathbf{0.00}$."
>
> **Chuyển tiếp:** *"Gom toàn bộ các cặp này lại, ta thu được ma trận đồng thuận ở Bước 3."*

---

## Slide 06/10 — HOW • Bước 3: Ma trận đồng thuận $98 \times 98$ *(~35 giây)*
> **Lời nói:**
> "**Bước 3**, ta dựng ma trận vuông đối xứng $98 \times 98$, đường chéo chính bằng `1.00`, các phần tử nằm trong $[0, 1]$.
> Trên **Hình (a)** bên trái sau khi sắp xếp theo cụm, các khối vuông xanh đậm dọc đường chéo thể hiện những nhóm cổ phiếu có đồng thuận `0.80–1.00` như Ngân hàng, Chứng khoán–Thép hay Vingroup; còn các ô vàng nhạt thể hiện vùng ranh giới nơi 5 mô hình không hoàn toàn đồng ý.
> **Hình (b)** bên phải xác nhận độ đa dạng: `Complete` khác biệt nhất (`ARI` chỉ `0.24–0.36`), giúp bổ sung góc nhìn cho tổ hợp."
>
> **Chuyển tiếp:** *"Cuối cùng ở Bước 4, mình dùng ma trận này để phân cụm lần cuối."*

---

## Slide 07/10 — HOW • Bước 4: Chuyển khoảng cách & phân cụm lần cuối *(~35 giây)*
> **Lời nói:**
> "Ở **Bước 4**, nhóm chuyển ma trận đồng thuận sang khoảng cách bằng công thức $D_{ij} = 1 - C_{ij}$. Cần lưu ý về mặt toán học là $1 - C_{ij}$ không nhất thiết thỏa mọi tiên đề của một metric, tuy nhiên nhóm đã kiểm chứng đối chiếu với $D_{ij} = \sqrt{1 - C_{ij}}$ thì cả hai cho **kết quả 10 cụm giống hệt nhau với ARI = 1.0**.
> Đưa ma trận khoảng cách này vào **Agglomerative Clustering (Average Linkage)** và cắt tại $K = 10$, ta thu được phân hoạch cuối cùng có **0 cụm đơn lẻ**, **Train Delta = +0.1603** và **CV ARI = 0.6277**."
>
> **Chuyển tiếp:** *"Cụ thể 10 cụm thu được gồm những mã nào, mời thầy và các bạn xem slide kết quả."*

---

## Slide 08/10 — HOW MUCH • Kết quả phân cụm cuối cùng *(~35 giây)*
> **Lời nói:**
> "Đây là **kết quả phân cụm cuối cùng 98 mã chia vào 10 cụm** của Consensus Clustering (đã xuất đầy đủ ra tệp `nb09_consensus_clusters.csv`).
> Các cụm phản ánh rất sát cấu trúc dòng tiền thực tế trên sàn HOSE:
> - **Cụm 6 (14 mã, tâm Medoid MBB)** gom trọn khối Ngân hàng thương mại.
> - **Cụm 2 (11 mã, Medoid VCI)** gom nhóm chu kỳ cao Chứng khoán và Thép.
> - **Cụm 8 (4 mã, Medoid VHM)** tách riêng hệ sinh thái Vingroup và MSN.
> - **Cụm 7 (4 mã, Medoid VNM)** và **Cụm 9 (5 mã, Medoid SCS)** giữ nhóm phòng thủ vốn hóa lớn và logistics."
>
> **Chuyển tiếp:** *"Vậy khi đem đi đối chứng và Backtest thực tế so với luồng cũ thì kết quả ra sao?"*

---

## Slide 09/10 — HOW WELL • So sánh luồng trước vs Voting / Consensus Clustering *(~50 giây)*
> **Lời nói:**
> "Trên cùng bộ dữ liệu, cùng quy tắc chọn đại diện **Medoid** và phân bổ **Inverse-Volatility**, khi kiểm thử Out-of-Sample **447 phiên giai đoạn 2025–2026**, kết quả cho thấy hai điểm rất thú vị:
> - **Thứ nhất, về chất lượng tách cụm trên CV:** **Consensus Clustering** đạt `CV Delta = +0.1528` và `CV ARI = 0.6277` cao nhất nhóm $K=10$; còn **Hard Voting** đạt `Test Delta = +0.1229` cao nhất ngoài mẫu và lợi suất **+19.47%** (`Sharpe = 0.279`), vượt xa mức **+9.28%** (`Sharpe = 0.030`) của VN100.
> - **Thứ hai, về hiệu suất danh mục đầu tư:** **Bagging đồng nhất Consensus Ward** vẫn giữ ngôi đầu với **+33.07%** (`Sharpe = 0.610`, `MDD = -18.07%`), cao hơn cả luồng Mốc 2 (**+29.10%**).
> Nguyên nhân là vì trong Consensus Clustering đa mô hình, `GMM` và `Spectral` yếu hơn trên không gian Mantegna đã kéo lệch một số mã biên làm đổi 2 đại diện phòng thủ (`TMS, NVL` sang `SCS, PDR`). Điều này chứng minh đúng nhận định trong Bài 9: kết hợp thêm các mô hình yếu hơn không bảo đảm vượt qua mô hình phù hợp nhất với hình học dữ liệu."
>
> **Chuyển tiếp:** *"Em xin tổng kết nhanh toàn bộ phần này theo khung 5W2H."*

---

## Slide 10/10 — SO WHAT • Tổng kết 5W2H & Khuyến nghị *(~30 giây)*
> **Lời nói:**
> "Tổng kết lại theo 5W2H: nhóm đã thử nghiệm đầy đủ 4 bước **Consensus Clustering** từ 5 thuật toán khác họ, giải quyết trọn vẹn bài toán hoán vị nhãn và khẳng định mọi phương pháp tổ hợp đều vượt trội thị trường chung.
> Về ứng dụng: nên dùng **Consensus Clustering đa mô hình** khi cần kiểm chứng độ đồng thuận cấu trúc cụm một cách khách quan; còn khi triển khai danh mục đầu tư thực tế trên VN100, **Consensus Ward (Bagging đồng nhất trên Ledoit–Wolf)** vẫn là lựa chọn tối ưu nhất nhờ `Sharpe = 0.610`.
> Em xin cảm ơn thầy và các bạn đã lắng nghe, rất mong nhận được câu hỏi góp ý ạ!"

---

## Phụ lục chuẩn bị Hỏi – Đáp nhanh với Giảng viên (Q&A Cheat-Sheet)

1. **Hỏi: Vì sao em lại chọn khoảng cách $D_{ij} = \sqrt{1 - C_{ij}}$ trong code mà bài học ghi $D_{ij} = 1 - C_{ij}$? Hai công thức có làm thay đổi kết quả không?**
   - **Đáp:** Dạ $C_{ij}$ có tính chất tương tự một hạt nhân xác định dương (PSD), nên $\sqrt{1 - C_{ij}}$ bảo toàn tính chất khoảng cách Euclid chuẩn hóa hơn $1 - C_{ij}$. Tuy nhiên em đã chạy kiểm chứng cả hai trên dữ liệu Train `Ledoit–Wolf (K=10)` với `Average Linkage`: kết quả thu được **giống hệt nhau 100% (`ARI = 1.0`, cùng 10 cụm và `Train Delta = +0.1603`)**.

2. **Hỏi: Tại sao Voting / Consensus Clustering lại cho Sharpe thấp hơn `Consensus Ward` (+19.47% / +17.40% so với +33.07%)? Có phải phương pháp này bị lỗi không?**
   - **Đáp:** Dạ không phải lỗi mà đúng với nguyên lý Bài 9 (mục 9.2.1d): Voting chỉ thắng khi các mô hình cơ sở có năng lực tương đương và bổ trợ lỗi cho nhau. Trên hình học mặt cầu $\mathbb{S}^{T-1}$ của khoảng cách Mantegna, `Ward` tối ưu trực tiếp phương sai nội cụm nên rất mạnh, trong khi `GMM (PCA 5D)` và `Spectral` kém ổn định ngoài mẫu (`Test Sil` lần lượt là `-0.0104` và `-0.0513`). Khi bỏ phiếu ngang hàng, các mô hình yếu kéo lệch biên của vài cụm phòng thủ, làm đổi đại diện Medoid và giảm Sharpe danh mục.

3. **Hỏi: Trong Consensus Clustering ở Bước 2, nếu tăng hoặc giảm số mô hình thành phần (ví dụ bỏ GMM/Spectral, chỉ giữ Ward + Complete + K-Means) hoặc đổi linkage ở Bước 4 thì kiểm tra thế nào?**
   - **Đáp:** Dạ trong `scripts/create_nb09.py`, hàm `get_hetero_base_labels` và `consensus_voting_labels` được tách độc lập nên có thể bỏ bớt mô hình thành phần hoặc đổi `method="average"` thành `"complete"`/`"ward"` ngay lập tức và chạy lại toàn bộ 15 khối Train CV trong khoảng 3 phút để đối chiếu công bằng mà không chạm vào tập Test.
