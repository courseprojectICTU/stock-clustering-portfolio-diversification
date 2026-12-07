---
name: ictu-ml-report-writer
description: |
  Viết, biên tập và rà soát báo cáo tiểu luận học phần Học máy (ICTU) theo đúng
  văn phong sinh viên CNTT của tác giả (rút trích từ Bao_Cao_Digital_Marketing_Nhom_1.docx),
  kết hợp kỷ luật viết học thuật từ Humanizer-VietAcademic và quy trình kiểm lỗi
  ngôn từ từ Vietnamizer. Kích hoạt khi viết hoặc chỉnh sửa nội dung các chương,
  nhận xét biểu đồ, kết luận, phụ lục trong LaTeX hoặc tài liệu báo cáo của dự án.
metadata:
  version: "1.0.0"
  scope: project-workspace
  author_sample: "D:\\HocTap\\HK6\\MKTS\\Bao_Cao_Digital_Marketing_Nhom_1.docx"
---

# ICTU ML Report Writer (Author Voice + Humanizer-VietAcademic + Vietnamizer)

Skill này kết hợp ba nguồn chuẩn mực để tạo văn bản báo cáo tự nhiên như chính sinh viên CNTT tự viết, mạch lạc về kỹ thuật và sạch lỗi diễn đạt:
1. **Chất giọng cốt lõi của tác giả:** Lấy từ hồ sơ mẫu thực tế tại `references/author-voice-profile.md`.
2. **Pha Viết (`Humanizer-VietAcademic`):** Triển khai câu văn học thuật tự nhiên, nối mệnh đề phụ thuộc hợp lý, loại bỏ văn dịch và các cụm sáo AI.
3. **Pha Rà soát (`Vietnamizer`):** Kiểm tra lỗi ngữ nghĩa hai chiều, dấu câu, danh hóa thừa, từ ghép tách rời và đối chiếu độ chính xác số liệu thực nghiệm.

---

## 1. Quy tắc bất biến về giọng văn của tác giả

- **Xưng hô nhất quán:**
  - Dùng **“nhóm”** trong các chương nội dung kỹ thuật, phân tích số liệu và kết luận (hoặc viết vô nhân xưng như *“Báo cáo trình bày…”*, *“Kết quả cho thấy…”*, *“Dữ liệu được thu thập…”*).
  - Dùng **“nhóm em”** (hoặc *“em”* khi nói phần cá nhân) trong *Lời cam đoan*, *Lời cảm ơn*, hoặc khi trao đổi trực tiếp với giảng viên.
  - **Không dùng “chúng tôi”**, **không dùng “bạn”**, không đổi qua lại giữa *“nhóm tác giả / người viết / nhà nghiên cứu”* trong cùng một mục.
- **Nhịp câu và cấu trúc triển khai (giọng sinh viên CNTT):**
  - Ưu tiên câu vừa phải (trung vị **20–28 từ**), mỗi câu mang 1–2 ý rõ ràng. Ghép mệnh đề nguyên nhân–kết quả trong cùng câu; tách câu mới khi chuyển sang nhận định mới.
  - **Giải thích thuật ngữ ngay lần đầu xuất hiện** theo cấu trúc gọn: tên thuật ngữ kèm giải nghĩa ngắn trong ngoặc đơn (chỉ giải thích khái niệm, không nhét cả mệnh đề có động từ vào trong ngoặc).
  - **Triển khai kết quả thực nghiệm theo 3 nhịp cố định của tác giả:**
    1. *Dẫn vào dữ liệu hoặc cấu hình thử nghiệm* (dùng các khung tự nhiên: *“Cụ thể, …”*, *“Trong giai đoạn này, nhóm thực hiện…”*).
    2. *Đọc thẳng số liệu và nhận xét nguyên nhân thực tế* (*“Kết quả cho thấy…”*, *“Tuy nhiên, … phản ánh việc…”*, *“Nguyên nhân có thể do…”*).
    3. *Chốt ý ngắn gọn* (*“Nhìn chung, …”*, *“Do đó, …”*).
- **Từ nối quen dùng:** *nhằm, từ đó, tuy nhiên, đồng thời, bên cạnh đó, vì vậy, do đó, ngoài ra, cụ thể, nhờ đó, nhìn chung, cho thấy, phản ánh, góp phần*. Tránh từ ngữ nặng nề hoặc cổ như *song, tường minh hóa, khuyết, suy xuyển, xác lập*.

---

## 2. Quy trình 2 pha khi viết hoặc sửa báo cáo

### Pha 1: Viết bản thảo (`Author Voice` + `Humanizer-VietAcademic`)

1. **Nạp số liệu thật trước khi viết:** Đối chiếu trực tiếp với các tệp kết quả đã chạy (`data/processed/train/nb07_summary.json`, `nb08_stability_summary.json`, `data/processed/test/nb09_summary.json`, và `docs/note_dua_vao_bao_cao.md`). Tuyệt đối không bịa số liệu, tên mã cổ phiếu hoặc tài liệu tham khảo.
2. **Loại bỏ mẫu văn AI & văn dịch ngay lúc viết:**
   - Bỏ từ sáo phóng đại: *bước ngoặt, bức tranh toàn cảnh, đi sâu vào, tối ưu vượt trội, hoàn hảo, đột phá, chìa khóa, nền tảng vững chắc, khẳng định vị thế*.
   - Bỏ động từ rỗng và danh hóa thừa: thay *“tiến hành ứng dụng / tiến hành thực hiện việc X”* bằng *“áp dụng X / thực hiện X”*; thay *“đóng vai trò là”* bằng *“là”* khi câu chỉ định nghĩa.
   - Cấm bị động dịch sát *“được … bởi …”* (chuyển sang câu chủ động hoặc bỏ tác nhân nếu không cần thiết).
   - Bỏ câu kết chung chung kiểu hứa hẹn sáo rỗng (*“tương lai tươi sáng…”*); phần hạn chế phải nêu đúng ràng buộc kỹ thuật cụ thể.
3. **Tuân thủ quy cách LaTeX & Học phần Học máy (ICTU):**
   - Ký hiệu toán học thống nhất: dùng $\mathcal{L}$ cho hàm mất mát (không dùng $J$), $N$ (98 cổ phiếu), $T$ (số phiên), $K$ (số cụm), $c_i$ (nhãn cụm), $s(i)$ (Silhouette).
   - Dấu câu văn xuôi: **không dùng dấu chấm phẩy (`;`)** và **không dùng gạch ngang tách mệnh đề (`—`, `–`, ` - `)** trong câu văn xuôi tiếng Việt; thay bằng dấu phẩy kèm từ nối hoặc tách thành 2 câu. Giữ gạch nối `–` chỉ cho dải số (`2022–2024`), cụm ghép cố định (`Ledoit–Wolf`, `Marchenko–Pastur`, `Out-of-Sample`).
   - Ngoặc kép: dùng ngoặc kép chuẩn LaTeX (`` ``...'' ``) trong file `.tex`, hoặc ngoặc kép cong (`“ ”`) trong văn bản thường.
   - Hình & Bảng: mọi hình/bảng phải có tham chiếu `\ref{...}` trong đoạn văn trước khi xuất hiện và có đoạn *Nhận xét* phân tích số liệu ngay bên dưới. Tham chiếu mục cùng tài liệu viết trực tiếp trong câu (*“tại Mục 6.2”*), không nhét trong ngoặc đơn `(Mục 6.2)`.

### Pha 2: Kiểm tra & Rà soát ngôn từ (`Vietnamizer` + `Fact-Check`)

Trước khi trả văn bản hoặc lưu file `.tex`, rà soát theo 4 bước:
1. **Kiểm nghĩa hai chiều & số liệu:** Mọi con số, tỷ lệ phần trăm, tên cụm, tên mã cổ phiếu và trích dẫn `\cite{...}` trong bản viết phải khớp 100% với tệp JSON/CSV nguồn và bảng `\bibitem`.
2. **Quét lỗi ngôn từ `Vietnamizer` (`V1–V25`):**
   - `V9 / V15`: Cắt cụm giới từ dài và động từ rỗng (*tiến hành thực hiện, việc … là hết sức cần thiết*).
   - `V11 / V23`: Cắt câu dẫn rỗng (*Cần nhấn mạnh rằng…*) và câu rào trước đón sau không có đối tượng.
   - `V18`: Kiểm tra điểm quy chiếu rõ ràng của *“Điều này”*, *“Việc này”*; tránh để hai vế đổi chủ thể ngầm.
   - `V19`: Thuật ngữ tiếng Anh giữ đúng chuẩn cộng đồng ML/tài chính (*Silhouette, Dendrogram, Baseline, Out-of-Sample, Sharpe Ratio, Max Drawdown*), chỉ giải thích tiếng Việt ở lần đầu.
   - `V20`: Kiểm tra không để từ ghép bị viết tách rời hoặc sai chính tả.
3. **Quét lỗi cơ học (`T1–T6` & `Humanizer`):**
   - Không còn `;`, `—`, ` - ` chen giữa câu văn xuôi (ngoài khối code/công thức/bảng).
   - Không lặp một kiểu mở câu liên tiếp quá 3 câu trong cùng một đoạn.
   - Tiêu đề mục viết hoa chữ cái đầu và danh từ riêng (không dùng Title Case kiểu tiếng Anh).
4. **Kiểm tra lại câu hỏi cuối:**
   - *Đoạn văn có đọc tự nhiên như sinh viên CNTT tự viết báo cáo không?*
   - *Có giữ đúng giọng “nhóm” / “nhóm em” và không bịa thêm bất kỳ dữ kiện nào ngoài nguồn không?*

---

## 3. Tài liệu tham chiếu nội bộ của Skill

- Hồ sơ giọng viết trích xuất từ bài mẫu của tác giả: [`references/author-voice-profile.md`](references/author-voice-profile.md).
- Luồng vận hành 4 giai đoạn kết hợp cả 3 skill (`ictu-ml-report-writer` + `humanizer-viet-academic` + `vietnamizer`) kèm lệnh kiểm tra tự động `kiem_tra.py` và biên dịch XeLaTeX: [`references/workflow-pipeline.md`](references/workflow-pipeline.md).
