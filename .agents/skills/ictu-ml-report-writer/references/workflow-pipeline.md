# Luồng Vận Hành Viết & Kiểm Định Báo Cáo (3-Skill Workflow)

Luồng này chuẩn hóa cách kết hợp đồng bộ **3 skill**:
1. **`ictu-ml-report-writer`** (chất giọng sinh viên CNTT của tác giả + chuẩn LaTeX/học thuật ICTU),
2. **`humanizer-viet-academic`** (kỷ luật câu văn học thuật, chống văn dịch và bộ kiểm tra cơ học `kiem_tra.py`),
3. **`vietnamizer`** (rà soát nghĩa hai chiều, lỗi `V1–V25`, dấu câu và thuật ngữ).

---

## Sơ đồ quy trình 4 giai đoạn

```text
[1. Khóa dữ kiện nguồn] ──► [2. Viết theo giọng tác giả] ──► [3. Kiểm định kép] ──► [4. Biên dịch & Duyệt trang]
  (JSON/CSV + LaTeX)        (Author Voice + Humanizer)      (kiem_tra.py + V1-V25)   (XeLaTeX + check_overfull)
```

### Giai đoạn 1: Khóa dữ kiện nguồn (`Fact-Lock`)
- Đọc trực tiếp số liệu từ các tệp đầu ra thực nghiệm (`nb07_summary.json`, `nb08_stability_summary.json`, `nb09_summary.json`, và các bảng `.csv` trong `data/processed/`).
- Liệt kê rõ các biểu đồ (`.png` trong `docs/report/images/`) và tài liệu tham khảo (`\bibitem`) sẽ dùng.
- Tuyệt đối không viết số liệu theo trí nhớ; mọi con số đưa vào văn bản hoặc bảng LaTeX phải có nguồn khớp chính xác.

### Giai đoạn 2: Soạn thảo & Biên tập văn phong (`Author Voice` + `Humanizer-VietAcademic`)
1. **Áp dụng đúng hồ sơ giọng (`references/author-voice-profile.md`):**
   - Xưng hô: dùng **“nhóm”** hoặc câu vô nhân xưng trong thân bài/kết luận; dùng **“nhóm em”** trong Lời cam đoan/Lời cảm ơn; không dùng *“chúng tôi”*, *“bạn”*.
   - Nhịp câu: giữ độ dài vừa phải (**20–28 từ**), nối nguyên nhân–kết quả trong cùng câu, giải thích ngắn gọn thuật ngữ ở lần đầu xuất hiện.
   - Triển khai theo khuôn mẫu thực tế của tác giả: dẫn ý bằng dấu hai chấm khi liệt kê quy trình; đọc số liệu thực nghiệm trước rồi mới rút nhận định và nguyên nhân (*“Kết quả cho thấy…”, “Tuy nhiên…”, “Nguyên nhân có thể do…”*).
2. **Áp dụng kỷ luật `Humanizer-VietAcademic`:**
   - Cấm dấu chấm phẩy (`;`) và gạch ngang tách vế (`—`, `–`, ` - `) trong văn xuôi; chỉ giữ `--` trong dải số (`2022--2024`), tên ghép (`Ledoit--Wolf`) và tiêu đề mục.
   - Bỏ từ sáo AI (*bước ngoặt, bứt phá, bức tranh toàn cảnh, giao thoa, tối ưu vượt trội, hoàn hảo, khẳng định vị thế*), bỏ động từ rỗng (*tiến hành thực hiện, đóng vai trò là*), bỏ *“một cách + tính từ”*, bỏ bị động *“được … bởi …”*.
   - Đảm bảo mọi hình/bảng đều có `\ref{...}` trước khi xuất hiện và có đoạn *Nhận xét* đi kèm bên dưới.

### Giai đoạn 3: Kiểm định kép (`kiem_tra.py` + `Vietnamizer`)
1. **Chạy bộ kiểm tra cơ học (trên từng chương hoặc tệp `.tex` vừa sửa trong `frontmatter/`, `chapters/`, `backmatter/`):**
   ```powershell
   Get-ChildItem docs\report\chapters\*.tex, docs\report\backmatter\*.tex | ForEach-Object { python C:\Users\doant\.agents\skills\humanizer-viet-academic\scripts\kiem_tra.py $_.FullName --che-do hoc-thuat }
   ```
   - Xử lý triệt để các lỗi nặng: `VA-L1-05` (dấu chấm phẩy `;`), `VA-L2-14` (gạch ngang chen câu), `VA-L1-02` (bị động *được ... bởi*), `VA-L1-03` (*một cách* thừa), `VA-L2-07` (sáo ngữ AI), `VA-L2-38` (nâng giọng bằng chữ văn vẻ như *song*), `VA-L1-14` (ngoặc kép thẳng).
   - Rà soát các cảnh báo `VA-L2-36` (diễn giải có động từ nhét trong ngoặc đơn → đưa ra ngoài thành mệnh đề nối bằng liên từ; giữ lại chú thích thuật ngữ/ví dụ ngắn hợp lệ).
2. **Rà soát thủ công theo `Vietnamizer` (`V1–V25`) & Kiểm tra LaTeX:**
   - Kiểm tra lỗi Markdown rò rỉ vào `.tex` (như `**...**`, `` `...` ``), lỗi tham chiếu `\ref`/`\cite` gãy, và lỗi đối chiếu số liệu hai chiều giữa văn bản với JSON/CSV.
   - Đảm bảo không còn từ ghép bị tách rời (`V20`) hay lặp từ nối đầu câu (`V12`).

### Giai đoạn 4: Biên dịch XeLaTeX & Kiểm định dàn trang
1. Biên dịch 2 lượt từ `main.tex` (tại thư mục `docs/report/`) để ghép toàn bộ `preamble.tex`, `frontmatter/`, `chapters/`, `backmatter/` và cập nhật đầy đủ Mục lục, Danh mục hình/bảng và tham chiếu chéo:
   ```powershell
   xelatex -interaction=nonstopmode main.tex
   xelatex -interaction=nonstopmode main.tex
   ```
2. Kiểm tra log và dàn trang:
   - Chạy `python scripts/check_overfull.py docs/report/main.log` bảo đảm `Overfull \hbox = 0` và kiểm tra `Overfull \vbox = 0`.
   - Kiểm tra các trang chuyển tiếp (trước Mục lục, Danh mục từ viết tắt, Tài liệu tham khảo, Phụ lục B) không có trang trắng thừa.
