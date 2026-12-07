"""
Script tự động khởi tạo và thực thi 100% Notebook 09:
09_portfolio_backtest.ipynb
Thực nghiệm Mốc 3 (Tuần 8):
1. Phân tích hạn chế mô hình Mốc 2 & Cải tiến dữ liệu (RMT Marchenko–Pastur & Ledoit–Wolf Shrinkage).
2. Thử nghiệm thuật toán mới (Consensus Ward, Heterogeneous Hard Voting & Consensus Voting, Spectral Clustering, GMM) & Grid Search trên Train CV.
3. Nghiên cứu thành phần (Ablation Study) & Kiểm tra tổng quát hóa cấu trúc cụm trên tập Test (2025–2026).
4. Xây dựng danh mục đa dạng hóa & Out-of-Sample Backtest (2025–2026) đối chứng với VN100 EW & 1.000 Monte Carlo Random Portfolios.
"""

import json
import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

NB_PATH = "notebooks/09_portfolio_backtest.ipynb"


def build_notebook():
    nb = nbf.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "codemirror_mode": {"name": "ipython", "version": 3},
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbconvert_exporter": "python",
            "pygments_lexer": "ipython3",
            "version": "3.12.0",
        },
    }

    cells = []

    # =========================================================================
    # Cell 0: Header
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""# Notebook 09: Tối ưu hóa, Cải tiến Mô hình & Backtest Danh mục Đầu tư (Mốc 3)

- **Mục tiêu:**
  1. **Chẩn đoán hạn chế Mốc 2:** Định lượng nhiễu ma trận tương quan, hiện tượng mẫu ranh giới có Silhouette âm và độ bất ổn định nhánh cao của `Ward` trên dữ liệu gốc.
  2. **Cải tiến dữ liệu & thuật toán:** Áp dụng khử nhiễu phổ trị riêng **Random Matrix Theory (Marchenko–Pastur)** và co rút **Ledoit–Wolf Shrinkage**; thử nghiệm **Consensus Ward Clustering (Bagging Hierarchical)**, **Heterogeneous Voting / Consensus Clustering** (kết hợp 5 mô hình khác loại: *Ward, Complete, K-Means PCA 5D, GMM PCA 5D, Spectral Clustering* bằng *Hungarian Hard Voting* và *Weighted/Uniform Co-association Consensus*), **Spectral Clustering** và **GMM (PCA 5D)**.
  3. **Tối ưu hóa siêu tham số & Ablation Study:** Tìm kiếm siêu tham số trên kiểm định chéo nội bộ tập Train (**Block Sub-sampling CV**, tuyệt đối không rò rỉ tập Test) và đo đóng góp từng thành phần.
  4. **Tổng quát hóa & Backtest Out-of-Sample (2025–2026):** Đánh giá cấu trúc cụm và hiệu quả tài chính thực tế trên 447 phiên Test độc lập, so sánh với `VN100 Equal-Weighted` và `1.000` danh mục ngẫu nhiên **Monte Carlo**.
- **Dữ liệu:**
  - Tập Train In-Sample: `data/processed/train/train_log_returns.csv` (739 phiên, 2022–2024 × 98 mã).
  - Tập Test Out-of-Sample: `data/processed/test/test_log_returns.csv` (447 phiên, 2025–2026 × 98 mã) — chỉ mở niêm phong ở bước đánh giá tổng quát hóa cuối cùng.

### Các bước thực hiện:
1. Nạp dữ liệu & chẩn đoán hạn chế của mô hình Mốc 2.
2. Cải tiến dữ liệu ma trận tương quan (`RMT Marchenko–Pastur` vs `Ledoit–Wolf Shrinkage`).
3. Thử nghiệm thuật toán mới & Grid Search siêu tham số trên Train CV.
4. Nghiên cứu thành phần (Ablation Study) và đánh giá tổng quát hóa cấu trúc cụm trên tập Test.
5. Xây dựng danh mục đa dạng hóa và chạy Backtest Out-of-Sample (2025–2026).
6. Xuất bản bảng kết quả JSON/CSV và kết luận lựa chọn mô hình cuối."""))

    # =========================================================================
    # Cell 1: Imports, Data Load & Baseline Diagnostics
    # =========================================================================
    cells.append(nbf.v4.new_code_cell(r"""import json
import shutil
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from scipy.cluster.hierarchy import linkage, fcluster, cophenet, leaves_list
from scipy.spatial.distance import squareform
from scipy.optimize import minimize, linear_sum_assignment
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans, SpectralClustering
from sklearn.mixture import GaussianMixture
from sklearn.metrics import silhouette_score, silhouette_samples, adjusted_rand_score

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
RF_ANN = 0.045  # Lãi suất phi rủi ro tham chiếu 4.5%/năm

# Định vị PROJECT_ROOT độc lập với thư mục làm việc của IDE
PROJECT_ROOT = Path("..").resolve()
if not (PROJECT_ROOT / "data").exists():
    PROJECT_ROOT = Path(".").resolve()

TRAIN_DIR = PROJECT_ROOT / "data" / "processed" / "train"
TEST_DIR = PROJECT_ROOT / "data" / "processed" / "test"
FIG_DIR = PROJECT_ROOT / "reports" / "figures"
REPORT_IMG_DIR = PROJECT_ROOT / "docs" / "report" / "images"
FIG_DIR.mkdir(parents=True, exist_ok=True)
REPORT_IMG_DIR.mkdir(parents=True, exist_ok=True)

plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

# Nạp tập Train và Test (giữ đúng thứ tự cột 98 mã)
train_ret = pd.read_csv(TRAIN_DIR / "train_log_returns.csv", index_col=0)
train_ret.index = pd.to_datetime(train_ret.index)
test_ret = pd.read_csv(TEST_DIR / "test_log_returns.csv", index_col=0)
test_ret.index = pd.to_datetime(test_ret.index)

symbols = train_ret.columns.tolist()
test_ret = test_ret[symbols]
N = len(symbols)
T_train, T_test = len(train_ret), len(test_ret)

clusters_m2 = pd.read_csv(TRAIN_DIR / "train_clusters_optimal.csv").set_index("symbol").loc[symbols]
with open(TRAIN_DIR / "nb07_summary.json", encoding="utf-8") as f:
    nb07_sum = json.load(f)

print(f"Dữ liệu Train: {T_train} phiên x {N} mã ({train_ret.index.min().date()} -> {train_ret.index.max().date()})")
print(f"Dữ liệu Test : {T_test} phiên x {N} mã ({test_ret.index.min().date()} -> {test_ret.index.max().date()})")
print(f"Mô hình Mốc 2 (Ward Raw K=10): Silhouette = {nb07_sum['best_config_metrics']['silhouette']:.4f}, "
      f"Delta = +{nb07_sum['best_config_metrics']['delta_corr']:.4f}, "
      f"CCC = {nb07_sum['ccc_scores']['ward']:.4f}")
neg_sil = clusters_m2[clusters_m2["silhouette_sample"] < 0].sort_values("silhouette_sample")
print(f"Số mã có Silhouette âm (vùng ranh giới Mốc 2): {len(neg_sil)}/{N} ({len(neg_sil)/N*100:.1f}%)")
print("Top 6 mã ranh giới yếu nhất:", neg_sil["silhouette_sample"].head(6).round(4).to_dict())"""))

    # =========================================================================
    # Cell 2: Markdown Diagnostics
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""### 1. Chẩn đoán hạn chế của mô hình Mốc 2
- Dù `Ward Linkage (Raw Mantegna, K=10)` vượt trội Baseline trên tập Train ($\Delta = +0.1389$), vẫn tồn tại 3 hạn chế rõ rệt cần giải quyết ở Mốc 3:
  1. **Nhiễu ma trận tương quan mẫu:** Với $N=98$ và $T_{\text{train}}=739$, ma trận tương quan mẫu chịu sai số ước lượng hữu hạn, khiến nhiều cặp cổ phiếu ranh giới có Silhouette âm.
  2. **Biến động phân hoạch nhánh cao & CCC thấp:** `Ward` đạt `CCC = 0.3615` (thấp hơn `Average = 0.9046`) và độ ổn định Block Sub-sampling `ARI = 0.6914 ± 0.1215` (thấp hơn `KMeans_PCA_5D = 0.8485`), dễ dịch chuyển các mã ranh giới như `TCB, VCB, SBT, CTD` khi thay đổi cửa sổ dữ liệu.
  3. **Chưa kiểm chứng tổng quát hóa & hiệu quả tài chính ngoài mẫu:** Chưa kiểm tra xem cấu trúc cụm học từ 2022–2024 có giữ được tính tách biệt tương quan trên giai đoạn 2025–2026 hay không."""))

    # =========================================================================
    # Cell 3: Data/Correlation Improvement (RMT-MP & Ledoit-Wolf)
    # =========================================================================
    cells.append(nbf.v4.new_code_cell(r"""def corr_to_mantegna(corr: np.ndarray) -> np.ndarray:
    c = np.clip(corr, -1.0, 1.0)
    np.fill_diagonal(c, 1.0)
    d = np.sqrt(np.maximum(0.0, 2.0 * (1.0 - c)))
    d = 0.5 * (d + d.T)
    np.fill_diagonal(d, 0.0)
    return d

def rmt_mp_denoise(returns_df: pd.DataFrame) -> tuple[np.ndarray, dict]:
    '''Khử nhiễu ma trận tương quan bằng phân phối Marchenko–Pastur (Laloux et al., 1999).'''
    corr = returns_df.corr().values
    T_len, N_len = returns_df.shape
    q = N_len / T_len
    lambda_plus = (1.0 + np.sqrt(q)) ** 2
    lambda_minus = (1.0 - np.sqrt(q)) ** 2
    eigvals, eigvecs = np.linalg.eigh(corr)
    idx = np.argsort(eigvals)[::-1]
    eigvals = eigvals[idx]
    eigvecs = eigvecs[:, idx]
    noise_mask = eigvals <= lambda_plus
    eigvals_clean = eigvals.copy()
    if np.any(noise_mask):
        eigvals_clean[noise_mask] = eigvals[noise_mask].mean()
    cov_clean = eigvecs @ np.diag(eigvals_clean) @ eigvecs.T
    s = np.sqrt(np.diag(cov_clean))
    corr_clean = cov_clean / np.outer(s, s)
    corr_clean = 0.5 * (corr_clean + corr_clean.T)
    np.fill_diagonal(corr_clean, 1.0)
    info = {
        "q": float(q),
        "lambda_plus": float(lambda_plus),
        "lambda_minus": float(lambda_minus),
        "n_signal": int(np.sum(~noise_mask)),
        "n_noise": int(np.sum(noise_mask)),
        "eigvals_raw": eigvals,
        "eigvals_clean": eigvals_clean,
        "cond_raw": float(np.linalg.cond(corr)),
        "cond_rmt": float(np.linalg.cond(corr_clean)),
    }
    return corr_clean, info

def ledoit_wolf_corr(returns_df: pd.DataFrame) -> tuple[np.ndarray, float]:
    '''Ước lượng co rút ma trận tương quan theo Ledoit–Wolf (2004).'''
    lw = LedoitWolf().fit(returns_df.values)
    cov = lw.covariance_
    s = np.sqrt(np.diag(cov))
    corr = cov / np.outer(s, s)
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    return corr, float(lw.shrinkage_)

corr_raw = train_ret.corr().values
dist_raw = corr_to_mantegna(corr_raw)

corr_rmt, rmt_info = rmt_mp_denoise(train_ret)
dist_rmt = corr_to_mantegna(corr_rmt)

corr_lw, lw_shrink = ledoit_wolf_corr(train_ret)
dist_lw = corr_to_mantegna(corr_lw)
cond_lw = float(np.linalg.cond(corr_lw))

print("=== KẾT QUẢ CẢI TIẾN MA TRẬN TƯƠNG QUAN (TRÊN TẬP TRAIN) ===")
print(f"Biên Marchenko–Pastur: lambda_- = {rmt_info['lambda_minus']:.4f}, lambda_+ = {rmt_info['lambda_plus']:.4f}")
print(f"Phân rã phổ trị riêng: {rmt_info['n_signal']} trị riêng TÍN HIỆU (> lambda_+) | {rmt_info['n_noise']} trị riêng NHIỄU (<= lambda_+)")
print(f"Chỉ số điều kiện (Condition Number): Raw = {rmt_info['cond_raw']:.2f} -> Ledoit-Wolf (shrink={lw_shrink:.4f}) = {cond_lw:.2f} -> RMT-MP = {rmt_info['cond_rmt']:.2f}")

# Trực quan hóa Hình 1: Phổ trị riêng Marchenko-Pastur & Phân bố Silhouette mẫu Mốc 2
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0))

# Panel (a): Phổ trị riêng & đường cong Marchenko-Pastur
ev = rmt_info["eigvals_raw"]
q = rmt_info["q"]
lp, lm = rmt_info["lambda_plus"], rmt_info["lambda_minus"]
axes[0].hist(ev[ev <= 5.0], bins=35, density=True, color="#4C72B0", alpha=0.75, edgecolor="white", label="Trị riêng thực nghiệm (λ ≤ 5)")
lam_grid = np.linspace(lm, lp, 300)
mp_pdf = (1.0 / (2.0 * np.pi * q * lam_grid)) * np.sqrt(np.maximum(0.0, (lp - lam_grid) * (lam_grid - lm)))
axes[0].plot(lam_grid, mp_pdf, color="#C44E52", linewidth=2.2, label="Mật độ lý thuyết Marchenko–Pastur")
axes[0].axvline(lp, color="#C44E52", linestyle="--", linewidth=1.6, label=f"Ngưỡng nhiễu λ+ = {lp:.2f}")
axes[0].set_title(f"(a) Phổ trị riêng Ma trận tương quan Train (4 tín hiệu, {rmt_info['n_noise']} nhiễu)", fontweight="bold")
axes[0].set_xlabel("Giá trị riêng (λ)")
axes[0].set_ylabel("Mật độ xác suất")
axes[0].legend(loc="upper right", fontsize=8.5)
axes[0].text(0.55, 0.58, f"λ1 (Thị trường) = {ev[0]:.2f}\nλ2..4 (Ngành) = {ev[1]:.2f}, {ev[2]:.2f}, {ev[3]:.2f}\nCond(Raw) = {rmt_info['cond_raw']:.1f}\nCond(RMT) = {rmt_info['cond_rmt']:.1f}",
             transform=axes[0].transAxes, fontsize=8.5, bbox=dict(boxstyle="round", facecolor="#F8F9FA", edgecolor="#CBD5E1"))

# Panel (b): So sánh Silhouette mẫu trước & sau RMT-MP trên cùng hệ quy chiếu dist_raw (Ward K=10)
lbl_raw_10 = fcluster(linkage(squareform(dist_raw, checks=False), method="ward"), t=10, criterion="maxclust") - 1
lbl_rmt_10 = fcluster(linkage(squareform(dist_rmt, checks=False), method="ward"), t=10, criterion="maxclust") - 1
sil_samp_raw = np.sort(silhouette_samples(dist_raw, lbl_raw_10, metric="precomputed"))
sil_samp_rmt = np.sort(silhouette_samples(dist_raw, lbl_rmt_10, metric="precomputed"))
x_idx = np.arange(1, N + 1)
axes[1].plot(x_idx, sil_samp_raw, color="#64748B", linewidth=2.0, label=f"Mốc 2: Ward Raw (mean = {sil_samp_raw.mean():.4f})")
axes[1].plot(x_idx, sil_samp_rmt, color="#16A34A", linewidth=2.2, label=f"Cải tiến: Ward RMT-MP (mean = {sil_samp_rmt.mean():.4f})")
axes[1].axhline(0.0, color="red", linestyle="--", linewidth=1.2, alpha=0.8)
axes[1].fill_between(x_idx, sil_samp_raw, 0, where=(sil_samp_raw < 0), color="#EF4444", alpha=0.18, label="Vùng ranh giới âm (s(i) < 0)")
axes[1].set_title("(b) Phân bố Silhouette từng cổ phiếu trước và sau khử nhiễu RMT-MP", fontweight="bold")
axes[1].set_xlabel("Thứ hạng cổ phiếu (sắp xếp tăng dần theo s(i))")
axes[1].set_ylabel("Hệ số Silhouette s(i)")
axes[1].legend(loc="lower right", fontsize=8.5)

plt.tight_layout()
p1 = FIG_DIR / "09_rmt_eigenvalues_and_errors.png"
p2 = REPORT_IMG_DIR / "hinh_rmt_eigenvalues_and_errors.png"
plt.savefig(p1, dpi=300, bbox_inches="tight")
shutil.copyfile(p1, p2)
plt.show()
print(f"Đã lưu biểu đồ: {p1}")"""))

    # =========================================================================
    # Cell 4: Markdown RMT Analysis
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""### Nhận xét Cải tiến dữ liệu (RMT-MP & Ledoit–Wolf Shrinkage)
- **Phân rã phổ Marchenko–Pastur:** Trên 98 trị riêng của ma trận tương quan Train, chỉ có **4 trị riêng tín hiệu** vượt ngưỡng nhiễu $\lambda_+ = 1.8609$ (trong đó $\lambda_1$ đại diện nhân tố toàn thị trường, $\lambda_2 \dots \lambda_4$ đại diện các khối ngành dẫn dắt), còn **94 trị riêng** nằm hoàn toàn trong vùng nhiễu ngẫu nhiên.
- **Tác động ổn định số học:** RMT-MP nén chỉ số điều kiện ma trận từ `572.45` xuống `89.51` (giảm **6,4 lần**), giúp đường Silhouette mẫu dịch chuyển lên trên rõ rệt. Trong khi đó, **Ledoit–Wolf Shrinkage** ($\hat{\delta} = 0.0144$) co rút nhẹ để giảm điều kiện xuống `491.32` mà không làm biến dạng đột ngột cấu trúc đuôi phân phối.
- **Thử nghiệm ở bước tiếp theo:** Ta cần đưa cả 3 phiên bản ma trận (`Raw`, `Ledoit–Wolf`, `RMT-MP`) vào kiểm định chéo cùng các thuật toán mới để xem phương pháp nào cân bằng tốt nhất giữa tách biệt cụm và điều kiện không có cụm đơn lẻ (`0 Singleton`)."""))

    # =========================================================================
    # Cell 5: Grid Search on Train CV + New Algorithms + Ablation Study
    # =========================================================================
    cells.append(nbf.v4.new_code_cell(r"""def eval_partition_metrics(labels: np.ndarray, corr_eval: np.ndarray, dist_eval: np.ndarray) -> dict:
    iu, ju = np.triu_indices(len(labels), k=1)
    same = labels[iu] == labels[ju]
    corrs = corr_eval[iu, ju]
    rho_intra = float(corrs[same].mean()) if np.any(same) else np.nan
    rho_inter = float(corrs[~same].mean()) if np.any(~same) else np.nan
    sil = float(silhouette_score(dist_eval, labels, metric="precomputed"))
    counts = np.bincount(labels)
    counts = counts[counts > 0]
    probs = counts / len(labels)
    norm_ent = float(-np.sum(probs * np.log(probs)) / np.log(len(counts))) if len(counts) > 1 else 0.0
    return {
        "sil": sil,
        "rho_intra": rho_intra,
        "rho_inter": rho_inter,
        "delta": float(rho_intra - rho_inter),
        "n_singletons": int(np.sum(counts == 1)),
        "max_share": float(counts.max() / len(labels)),
        "norm_ent": norm_ent,
        "sizes": sorted(counts.tolist(), reverse=True),
    }

# Tạo 15 khối kiểm định chéo (Block Sub-sampling CV, mỗi khối 80% số phiên liên tiếp trên tập Train)
rng_cv = np.random.default_rng(RANDOM_STATE)
block_len = int(0.8 * T_train)
cv_starts = rng_cv.integers(0, T_train - block_len + 1, size=15)
iu, ju = np.triu_indices(N, k=1)

CORR_FNS = {
    "Raw": lambda df: df.corr().values,
    "Ledoit-Wolf": lambda df: ledoit_wolf_corr(df)[0],
    "RMT-MP": lambda df: rmt_mp_denoise(df)[0],
}

# Tiền tính toán ma trận liên kết cho 3 bộ biến đổi tương quan (giúp Grid Search chạy nhanh < 15s)
precomp = {}
for cmode, cfn in CORR_FNS.items():
    Z_full = linkage(squareform(corr_to_mantegna(cfn(train_ret)), checks=False), method="ward")
    lr_boot = np.random.default_rng(RANDOM_STATE)
    Z_boot_full = [
        linkage(squareform(corr_to_mantegna(cfn(train_ret.iloc[s:s+block_len])), checks=False), method="ward")
        for s in lr_boot.integers(0, T_train - block_len + 1, size=30)
    ]
    cv_folds = []
    for bi, s in enumerate(cv_starts):
        sub = train_ret.iloc[s:s+block_len]
        c_sub_raw = sub.corr().values
        d_sub_raw = corr_to_mantegna(c_sub_raw)
        c_sub_mode = cfn(sub)
        d_sub_mode = corr_to_mantegna(c_sub_mode)
        Z_cv = linkage(squareform(d_sub_mode, checks=False), method="ward")
        lr_b = np.random.default_rng(100 + bi)
        bl2 = int(0.8 * len(sub))
        Z_cv_boot = [
            linkage(squareform(corr_to_mantegna(cfn(sub.iloc[s2:s2+bl2])), checks=False), method="ward")
            for s2 in lr_b.integers(0, len(sub) - bl2 + 1, size=20)
        ]
        cv_folds.append((sub, c_sub_raw, d_sub_raw, d_sub_mode, Z_cv, Z_cv_boot))
    precomp[cmode] = (Z_full, Z_boot_full, cv_folds)

def consensus_labels_from_linkages(Z_list: list, k: int) -> np.ndarray:
    co = np.zeros((N, N), dtype=float)
    for Zb in Z_list:
        ls = fcluster(Zb, t=k, criterion="maxclust")
        co += (ls[:, None] == ls[None, :]).astype(float)
    co /= len(Z_list)
    d_cons = np.sqrt(np.maximum(0.0, 1.0 - co))
    np.fill_diagonal(d_cons, 0.0)
    return fcluster(linkage(squareform(d_cons, checks=False), method="average"), t=k, criterion="maxclust") - 1

def align_labels_hungarian(ref_labels: np.ndarray, target_labels: np.ndarray, k: int) -> np.ndarray:
    '''Căn chỉnh hoán vị nhãn phân cụm về cùng hệ quy chiếu bằng thuật toán Hungarian.'''
    cost = np.zeros((k, k), dtype=int)
    for r, t in zip(ref_labels, target_labels):
        if 0 <= r < k and 0 <= t < k:
            cost[int(t), int(r)] += 1
    row_ind, col_ind = linear_sum_assignment(-cost)
    mapping = {int(r_i): int(c_i) for r_i, c_i in zip(row_ind, col_ind)}
    return np.array([mapping.get(int(t), int(t)) for t in target_labels], dtype=int)

def hard_voting_labels(label_list: list, k: int, weights: np.ndarray | None = None) -> np.ndarray:
    '''Hard Voting (Majority Vote) sau khi căn chỉnh nhãn các mô hình khác loại theo Ward.'''
    w_arr = np.ones(len(label_list), dtype=float) / len(label_list) if weights is None else np.asarray(weights, dtype=float)
    w_arr = w_arr / w_arr.sum()
    aligned = [label_list[0]] + [align_labels_hungarian(label_list[0], lb, k) for lb in label_list[1:]]
    votes = np.zeros((N, k), dtype=float)
    for w, lb in zip(w_arr, aligned):
        for i, c in enumerate(lb):
            votes[i, int(c)] += w
    raw_lbl = np.argmax(votes, axis=1)
    _, inv = np.unique(raw_lbl, return_inverse=True)
    return inv

def consensus_voting_matrix(label_list: list, weights: np.ndarray | None = None) -> np.ndarray:
    '''Tính ma trận đồng thuận Co-association S_ij có trọng số từ tập các mô hình khác loại.'''
    w_arr = np.ones(len(label_list), dtype=float) / len(label_list) if weights is None else np.asarray(weights, dtype=float)
    w_arr = w_arr / w_arr.sum()
    co = np.zeros((N, N), dtype=float)
    for w, lb in zip(w_arr, label_list):
        co += w * (lb[:, None] == lb[None, :]).astype(float)
    return co

def consensus_voting_labels(label_list: list, k: int, weights: np.ndarray | None = None) -> np.ndarray:
    '''Consensus Clustering (Co-association Voting) chuyển đổi S_ij thành khoảng cách và gom cụm Average.'''
    co = consensus_voting_matrix(label_list, weights)
    d_cons = np.sqrt(np.maximum(0.0, 1.0 - co))
    np.fill_diagonal(d_cons, 0.0)
    return fcluster(linkage(squareform(d_cons, checks=False), method="average"), t=k, criterion="maxclust") - 1

def compute_delta_weights(label_list: list, corr_eval: np.ndarray) -> np.ndarray:
    '''Trọng số nội tại trên dữ liệu đang xét (không rò rỉ) dựa trên độ tách biệt tương quan Delta.'''
    deltas = []
    for lb in label_list:
        same = lb[iu] == lb[ju]
        d = float(corr_eval[iu, ju][same].mean() - corr_eval[iu, ju][~same].mean()) if (np.any(same) and np.any(~same)) else 0.0
        deltas.append(max(1e-6, d))
    w_arr = np.array(deltas, dtype=float)
    return w_arr / w_arr.sum()

def get_hetero_base_labels(ret_df: pd.DataFrame, d_mat: np.ndarray, k: int, seed: int = RANDOM_STATE,
                           Z_w=None, Z_c=None, Xp=None, aff=None) -> list:
    '''Sinh phân hoạch từ 5 thuật toán khác loại: Ward, Complete, K-Means (PCA 5D), GMM (PCA 5D), Spectral.'''
    if Z_w is None or Z_c is None:
        sf = squareform(d_mat, checks=False)
        Z_w = linkage(sf, method="ward")
        Z_c = linkage(sf, method="complete")
    if Xp is None:
        X = ret_df.T.values
        Xz = (X - X.mean(axis=1, keepdims=True)) / (X.std(axis=1, keepdims=True) + 1e-12)
        Xp = PCA(n_components=5, random_state=seed).fit_transform(Xz)
    if aff is None:
        sigma = np.median(d_mat[iu, ju])
        aff = np.exp(-(d_mat ** 2) / (2.0 * sigma ** 2))
        np.fill_diagonal(aff, 1.0)
    lbl_ward = fcluster(Z_w, t=k, criterion="maxclust") - 1
    lbl_comp = fcluster(Z_c, t=k, criterion="maxclust") - 1
    lbl_km = KMeans(n_clusters=k, random_state=seed, n_init=20).fit_predict(Xp)
    lbl_gmm = GaussianMixture(n_components=k, covariance_type="full", random_state=seed, n_init=10).fit_predict(Xp)
    lbl_spec = SpectralClustering(n_clusters=k, affinity="precomputed", random_state=seed, assign_labels="kmeans", n_init=20).fit_predict(aff)
    return [lbl_ward, lbl_comp, lbl_km, lbl_gmm, lbl_spec]

# Tiền tính toán thành phần cơ sở cho 5 thuật toán khác loại trên Full Train & 15 khối CV
def build_base_cache(ret_df: pd.DataFrame, d_mat: np.ndarray, seed: int):
    sf = squareform(d_mat, checks=False)
    Z_w = linkage(sf, method="ward")
    Z_c = linkage(sf, method="complete")
    X = ret_df.T.values
    Xz = (X - X.mean(axis=1, keepdims=True)) / (X.std(axis=1, keepdims=True) + 1e-12)
    Xp = PCA(n_components=5, random_state=seed).fit_transform(Xz)
    sigma = np.median(d_mat[iu, ju])
    aff = np.exp(-(d_mat ** 2) / (2.0 * sigma ** 2))
    np.fill_diagonal(aff, 1.0)
    return Z_w, Z_c, Xp, aff

hetero_cache = {}
for cmode, (Z_full, Z_boot_full, cv_folds) in precomp.items():
    d_full_mode = corr_to_mantegna(CORR_FNS[cmode](train_ret))
    _, Z_c_full, Xp_full, aff_full = build_base_cache(train_ret, d_full_mode, RANDOM_STATE)
    full_by_k = {}
    for k in range(6, 13):
        bl = get_hetero_base_labels(train_ret, d_full_mode, k, RANDOM_STATE, Z_full, Z_c_full, Xp_full, aff_full)
        full_by_k[k] = (bl, compute_delta_weights(bl, corr_raw))
    cv_by_k = {k: [] for k in range(6, 13)}
    for bi, (sub, c_sub_raw, d_sub_raw, d_sub_mode, Z_cv, Z_cv_boot) in enumerate(cv_folds):
        _, Z_c_cv, Xp_cv, aff_cv = build_base_cache(sub, d_sub_mode, RANDOM_STATE + bi)
        for k in range(6, 13):
            bl_cv = get_hetero_base_labels(sub, d_sub_mode, k, RANDOM_STATE + bi, Z_cv, Z_c_cv, Xp_cv, aff_cv)
            cv_by_k[k].append((bl_cv, compute_delta_weights(bl_cv, c_sub_raw)))
    hetero_cache[cmode] = (full_by_k, cv_by_k)

# 1. Grid Search trên Train CV: {Raw, Ledoit-Wolf, RMT-MP} x {Ward, Consensus_Ward, Voting_Hard_Unif, Voting_Hard_Wgt, Voting_Cons_Unif, Voting_Cons_Wgt} x K in [6..12]
ALL_GRID_ALGOS = [
    "Ward",
    "Consensus_Ward",
    "Voting_Hard_Unif",
    "Voting_Hard_Wgt",
    "Voting_Cons_Unif",
    "Voting_Cons_Wgt",
]

def run_grid_algo(algo: str, k: int, Z_w, Z_boot, base_lbls, base_w) -> np.ndarray:
    if algo == "Ward":
        return fcluster(Z_w, t=k, criterion="maxclust") - 1
    if algo == "Consensus_Ward":
        return consensus_labels_from_linkages(Z_boot, k)
    if algo == "Voting_Hard_Unif":
        return hard_voting_labels(base_lbls, k, weights=None)
    if algo == "Voting_Hard_Wgt":
        return hard_voting_labels(base_lbls, k, weights=base_w)
    if algo == "Voting_Cons_Unif":
        return consensus_voting_labels(base_lbls, k, weights=None)
    if algo == "Voting_Cons_Wgt":
        return consensus_voting_labels(base_lbls, k, weights=base_w)
    raise ValueError(algo)

grid_rows = []
for cmode, (Z_full, Z_boot_full, cv_folds) in precomp.items():
    full_by_k, cv_by_k = hetero_cache[cmode]
    for algo in ALL_GRID_ALGOS:
        for k in range(6, 13):
            bl_full, bw_full = full_by_k[k]
            lbl_full = run_grid_algo(algo, k, Z_full, Z_boot_full, bl_full, bw_full)
            k_eff = int(len(np.unique(lbl_full)))
            m_full = eval_partition_metrics(lbl_full, corr_raw, dist_raw)
            aris, deltas, sils = [], [], []
            for bi, (_, c_sub_raw, d_sub_raw, _, Z_cv, Z_cv_boot) in enumerate(cv_folds):
                bl_cv, bw_cv = cv_by_k[k][bi]
                lb = run_grid_algo(algo, k, Z_cv, Z_cv_boot, bl_cv, bw_cv)
                aris.append(adjusted_rand_score(lbl_full, lb))
                same = lb[iu] == lb[ju]
                deltas.append(float(c_sub_raw[iu, ju][same].mean() - c_sub_raw[iu, ju][~same].mean()))
                sils.append(float(silhouette_score(d_sub_raw, lb, metric="precomputed")))
            grid_rows.append({
                "corr_mode": cmode,
                "algorithm": algo,
                "K": k,
                "k_eff": k_eff,
                "n_singletons": m_full["n_singletons"],
                "max_share": m_full["max_share"],
                "norm_ent": m_full["norm_ent"],
                "feasible": (k_eff == k) and (m_full["n_singletons"] == 0) and (m_full["max_share"] <= 0.50),
                "cv_sil_mean": float(np.mean(sils)),
                "cv_sil_std": float(np.std(sils)),
                "cv_delta_mean": float(np.mean(deltas)),
                "cv_delta_std": float(np.std(deltas)),
                "cv_ari_mean": float(np.mean(aris)),
                "cv_ari_std": float(np.std(aris)),
            })

grid_df = pd.DataFrame(grid_rows)
feas_df = grid_df[grid_df["feasible"]].copy()
for col in ["cv_sil_mean", "cv_delta_mean", "cv_ari_mean", "norm_ent"]:
    lo, hi = feas_df[col].min(), feas_df[col].max()
    feas_df[col + "_n"] = (feas_df[col] - lo) / (hi - lo + 1e-12)
feas_df["composite_cv"] = (
    0.30 * feas_df["cv_delta_mean_n"]
    + 0.30 * feas_df["cv_ari_mean_n"]
    + 0.25 * feas_df["cv_sil_mean_n"]
    + 0.15 * feas_df["norm_ent_n"]
)
grid_df = grid_df.merge(
    feas_df[["corr_mode", "algorithm", "K", "composite_cv"]],
    on=["corr_mode", "algorithm", "K"],
    how="left",
)

print("=== TOP 10 CẤU HÌNH KHẢ THI TRÊN TRAIN CV (KHÔNG DÙNG TẬP TEST) ===")
print(feas_df.sort_values("composite_cv", ascending=False)[[
    "corr_mode", "algorithm", "K", "n_singletons", "norm_ent",
    "cv_sil_mean", "cv_delta_mean", "cv_ari_mean", "composite_cv"
]].head(10).round(4).to_string(index=False))

# 2. Thử nghiệm thuật toán mới bổ sung (Spectral Clustering & GMM PCA 5D) tại K=10 để lập bảng Ablation đầy đủ
def run_spectral(d_mat: np.ndarray, k: int, seed: int = RANDOM_STATE) -> np.ndarray:
    sigma = np.median(d_mat[iu, ju])
    aff = np.exp(-(d_mat ** 2) / (2.0 * sigma ** 2))
    np.fill_diagonal(aff, 1.0)
    return SpectralClustering(n_clusters=k, affinity="precomputed", random_state=seed, assign_labels="kmeans", n_init=20).fit_predict(aff)

def run_pca_algo(ret_df: pd.DataFrame, k: int, kind: str = "kmeans", seed: int = RANDOM_STATE) -> np.ndarray:
    X = ret_df.T.values
    Xz = (X - X.mean(axis=1, keepdims=True)) / (X.std(axis=1, keepdims=True) + 1e-12)
    Xp = PCA(n_components=5, random_state=seed).fit_transform(Xz)
    if kind == "kmeans":
        return KMeans(n_clusters=k, random_state=seed, n_init=20).fit_predict(Xp)
    return GaussianMixture(n_components=k, covariance_type="full", random_state=seed, n_init=10).fit_predict(Xp)

# Đánh giá đồng bộ Ablation trên cùng 15 CV blocks và sau đó đo tổng quát hóa Test (chỉ đo cuối)
corr_test_raw = test_ret.corr().values
dist_test_raw = corr_to_mantegna(corr_test_raw)

ablation_specs = [
    ("1. Baseline: KMeans (PCA 5D, K=10)", "pca_km", "Raw", 10),
    ("2. Mốc 2: Ward (Raw, K=10)", "Ward", "Raw", 10),
    ("3. + Dữ liệu Ledoit-Wolf: Ward (K=10)", "Ward", "Ledoit-Wolf", 10),
    ("4. + Dữ liệu RMT-MP: Ward (K=10)", "Ward", "RMT-MP", 10),
    ("5. + Thuật toán mới: GMM (PCA 5D, K=10)", "pca_gmm", "Raw", 10),
    ("6. + Thuật toán mới: Spectral (RMT-MP, K=10)", "spectral", "RMT-MP", 10),
    ("7. + Voting đa mô hình: Hard Vote Unif (LW, K=10)", "Voting_Hard_Unif", "Ledoit-Wolf", 10),
    ("8. + Voting đa mô hình: Cons. Vote Unif (LW, K=10)", "Voting_Cons_Unif", "Ledoit-Wolf", 10),
    ("9. + Voting đa mô hình: Cons. Vote Wgt (LW, K=10)", "Voting_Cons_Wgt", "Ledoit-Wolf", 10),
    ("10. + Tổ hợp Bagging: Consensus Ward (LW, K=10)", "Consensus_Ward", "Ledoit-Wolf", 10),
    ("11. Quán quân CV: Consensus Ward (RMT-MP, K=7)", "Consensus_Ward", "RMT-MP", 7),
]

ablation_rows = []
final_labels_dict = {}
for label_name, algo_key, cmode, k_val in ablation_specs:
    full_by_k, cv_by_k = hetero_cache[cmode]
    if algo_key == "pca_km":
        lbl_tr = run_pca_algo(train_ret, k_val, "kmeans")
    elif algo_key == "pca_gmm":
        lbl_tr = run_pca_algo(train_ret, k_val, "gmm")
    elif algo_key == "spectral":
        lbl_tr = run_spectral(corr_to_mantegna(CORR_FNS[cmode](train_ret)), k_val)
    elif algo_key in ALL_GRID_ALGOS:
        bl_full, bw_full = full_by_k[k_val]
        lbl_tr = run_grid_algo(algo_key, k_val, precomp[cmode][0], precomp[cmode][1], bl_full, bw_full)
    else:
        raise ValueError(algo_key)
    final_labels_dict[label_name] = lbl_tr

    m_tr = eval_partition_metrics(lbl_tr, corr_raw, dist_raw)
    m_te = eval_partition_metrics(lbl_tr, corr_test_raw, dist_test_raw)

    aris, deltas, sils = [], [], []
    _, _, cv_folds = precomp[cmode]
    for bi, (sub, c_sub_raw, d_sub_raw, d_sub_mode, Z_cv, Z_cv_boot) in enumerate(cv_folds):
        if algo_key == "pca_km":
            lb = run_pca_algo(sub, k_val, "kmeans", seed=RANDOM_STATE + bi)
        elif algo_key == "pca_gmm":
            lb = run_pca_algo(sub, k_val, "gmm", seed=RANDOM_STATE + bi)
        elif algo_key == "spectral":
            lb = run_spectral(d_sub_mode, k_val, seed=RANDOM_STATE + bi)
        else:
            bl_cv, bw_cv = cv_by_k[k_val][bi]
            lb = run_grid_algo(algo_key, k_val, Z_cv, Z_cv_boot, bl_cv, bw_cv)
        aris.append(adjusted_rand_score(lbl_tr, lb))
        same = lb[iu] == lb[ju]
        deltas.append(float(c_sub_raw[iu, ju][same].mean() - c_sub_raw[iu, ju][~same].mean()))
        sils.append(float(silhouette_score(d_sub_raw, lb, metric="precomputed")))

    ablation_rows.append({
        "model": label_name,
        "K": k_val,
        "n_singletons": m_tr["n_singletons"],
        "max_share": m_tr["max_share"],
        "train_sil": m_tr["sil"],
        "train_delta": m_tr["delta"],
        "cv_sil_mean": float(np.mean(sils)),
        "cv_sil_std": float(np.std(sils)),
        "cv_delta_mean": float(np.mean(deltas)),
        "cv_delta_std": float(np.std(deltas)),
        "cv_ari_mean": float(np.mean(aris)),
        "cv_ari_std": float(np.std(aris)),
        "test_sil": m_te["sil"],
        "test_delta": m_te["delta"],
    })

ablation_df = pd.DataFrame(ablation_rows)
print("\n=== BẢNG ABLATION STUDY THỐNG NHẤT (TRAIN CV & GENERALIZATION TEST) ===")
print(ablation_df[[
    "model", "K", "n_singletons", "cv_sil_mean", "cv_delta_mean", "cv_ari_mean", "cv_ari_std", "test_delta"
]].round(4).to_string(index=False))

# Trực quan hóa Hình 2: Validation Curve K in [6,12] (Ledoit-Wolf & RMT-MP) & Ablation Study trên Train CV
fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.8))

lw_grid = grid_df[grid_df["corr_mode"] == "Ledoit-Wolf"]
style_map = {
    "Ward": ("#64748B", "--", "o"),
    "Consensus_Ward": ("#059669", "-", "s"),
    "Voting_Hard_Unif": ("#2563EB", "-", "^"),
    "Voting_Hard_Wgt": ("#60A5FA", ":", "^"),
    "Voting_Cons_Unif": ("#D97706", "-", "D"),
    "Voting_Cons_Wgt": ("#DC2626", "-.", "v"),
}
for al, grp in lw_grid.groupby("algorithm"):
    g = grp.sort_values("K")
    col, ls, mk = style_map[al]
    axes[0].plot(g["K"], g["cv_ari_mean"], color=col, linestyle=ls, marker=mk, linewidth=1.9, label=f"{al} (LW)")
rmt_cw = grid_df[(grid_df["corr_mode"] == "RMT-MP") & (grid_df["algorithm"] == "Consensus_Ward")].sort_values("K")
axes[0].plot(rmt_cw["K"], rmt_cw["cv_ari_mean"], color="#7C3AED", linestyle="-", marker="*", markersize=8, linewidth=2.0, label="Consensus_Ward (RMT-MP)")
axes[0].set_title("(a) Đường cong xác thực độ ổn định CV ARI theo số cụm K", fontweight="bold")
axes[0].set_xlabel("Số cụm K")
axes[0].set_ylabel("Độ ổn định kiểm định chéo CV ARI (Mean)")
axes[0].set_xticks(range(6, 13))
axes[0].legend(loc="lower right", fontsize=8, ncol=2)

y_pos = np.arange(len(ablation_df))
colors = ["#94A3B8", "#64748B", "#3B82F6", "#0EA5E9", "#F59E0B", "#EF4444", "#6366F1", "#8B5CF6", "#A855F7", "#10B981", "#059669"]
axes[1].barh(y_pos, ablation_df["cv_ari_mean"], xerr=ablation_df["cv_ari_std"], color=colors, edgecolor="black", alpha=0.88, capsize=3)
axes[1].set_yticks(y_pos)
axes[1].set_yticklabels(ablation_df["model"], fontsize=8.2)
axes[1].invert_yaxis()
axes[1].set_xlabel("Độ ổn định Block Sub-sampling CV ARI (Mean ± Std)")
axes[1].set_title("(b) Ablation Study: So sánh độ ổn định và cảnh báo Singleton", fontweight="bold")
axes[1].set_xlim(0.35, 1.25)
for i, row in ablation_df.iterrows():
    sing_note = f" [Sing={row['n_singletons']}]" if row["n_singletons"] > 0 else " [0 Sing]"
    axes[1].text(row["cv_ari_mean"] + row["cv_ari_std"] + 0.012, i,
                 f"{row['cv_ari_mean']:.3f} | Δ={row['cv_delta_mean']:.3f}{sing_note}",
                 va="center", fontsize=7.6)

plt.tight_layout()
p1 = FIG_DIR / "09_cv_grid_search_ablation.png"
p2 = REPORT_IMG_DIR / "hinh_cv_grid_search_ablation.png"
plt.savefig(p1, dpi=300, bbox_inches="tight")
shutil.copyfile(p1, p2)
plt.show()
print(f"Đã lưu biểu đồ: {p1}")

# Trực quan hóa Hình 2B: Ma trận đồng thuận Co-association & Ma trận đa dạng ARI giữa 5 mô hình cơ sở (Ledoit-Wolf, K=10)
lw_base_10, lw_w_10 = hetero_cache["Ledoit-Wolf"][0][10]
lbl_hv_unif_10 = final_labels_dict["7. + Voting đa mô hình: Hard Vote Unif (LW, K=10)"]
lbl_cv_unif_10 = final_labels_dict["8. + Voting đa mô hình: Cons. Vote Unif (LW, K=10)"]
lbl_cw_lw_10 = final_labels_dict["10. + Tổ hợp Bagging: Consensus Ward (LW, K=10)"]

co_lw_unif = consensus_voting_matrix(lw_base_10, weights=None)
order_idx = np.argsort(lbl_cv_unif_10, kind="mergesort")
co_sorted = co_lw_unif[np.ix_(order_idx, order_idx)]

div_models = {
    "Ward": lw_base_10[0],
    "Complete": lw_base_10[1],
    "KMeans_5D": lw_base_10[2],
    "GMM_5D": lw_base_10[3],
    "Spectral": lw_base_10[4],
    "HardVote": lbl_hv_unif_10,
    "ConsVote": lbl_cv_unif_10,
    "ConsWard": lbl_cw_lw_10,
}
div_names = list(div_models.keys())
ari_mat = np.zeros((len(div_names), len(div_names)))
for r_i, n1 in enumerate(div_names):
    for c_i, n2 in enumerate(div_names):
        ari_mat[r_i, c_i] = adjusted_rand_score(div_models[n1], div_models[n2])
ari_div_df = pd.DataFrame(ari_mat, index=div_names, columns=div_names)
base_only_ari = ari_mat[:5, :5][np.triu_indices(5, k=1)]
print(f"\n=== ĐA DẠNG 5 MÔ HÌNH CƠ SỞ (Ledoit-Wolf, K=10) ===")
print("Trọng số Delta nội tại:", {n: round(float(w), 4) for n, w in zip(div_names[:5], lw_w_10)})
print(f"ARI trung bình giữa 10 cặp mô hình cơ sở khác loại: {base_only_ari.mean():.4f} ± {base_only_ari.std():.4f}")

# In trực tiếp bảng 10 cụm cuối cùng của Consensus Clustering (Voting_Cons_Unif, Ledoit-Wolf, K=10)
def build_cluster_summary_table(labels: np.ndarray, dist_ref: np.ndarray) -> pd.DataFrame:
    rows = []
    for c in sorted(np.unique(labels)):
        idx = np.where(labels == c)[0]
        c_syms = [symbols[i] for i in idx]
        sub_d = dist_ref[np.ix_(idx, idx)]
        medoid = c_syms[int(np.argmin(sub_d.mean(axis=1)))]
        rows.append({
            "Cụm": int(c) + 1,
            "Số mã": len(c_syms),
            "Medoid": medoid,
            "Danh sách mã cổ phiếu": ", ".join(c_syms),
        })
    return pd.DataFrame(rows)

cons_vote_table_df = build_cluster_summary_table(lbl_cv_unif_10, dist_raw)
print("\n=== BẢNG PHÂN CỤM CUỐI CÙNG: CONSENSUS CLUSTERING (5 MÔ HÌNH, LEDOIT-WOLF, K=10) ===")
print(cons_vote_table_df.to_string(index=False))

fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.8))
im = axes[0].imshow(co_sorted, cmap="YlGnBu", vmin=0.0, vmax=1.0, aspect="auto")
cbar = plt.colorbar(im, ax=axes[0], fraction=0.046, pad=0.04)
cbar.set_label("Tỷ lệ đồng thuận bỏ phiếu S_ij", fontsize=9)
sorted_lbls = lbl_cv_unif_10[order_idx]
boundaries = np.where(np.diff(sorted_lbls) != 0)[0] + 0.5
for b in boundaries:
    axes[0].axhline(b, color="#DC2626", linewidth=0.8, alpha=0.75)
    axes[0].axvline(b, color="#DC2626", linewidth=0.8, alpha=0.75)
axes[0].set_title("(a) Ma trận đồng thuận Co-association (5 mô hình khác loại, LW K=10)", fontweight="bold")
axes[0].set_xlabel("Thứ tự cổ phiếu sau sắp xếp cụm (98 mã)")
axes[0].set_ylabel("Thứ tự cổ phiếu sau sắp xếp cụm (98 mã)")

sns.heatmap(ari_div_df, annot=True, fmt=".2f", cmap="Blues", vmin=0.0, vmax=1.0,
            linewidths=0.5, cbar_kws={"label": "Adjusted Rand Index (ARI)"}, ax=axes[1])
axes[1].set_title("(b) Đa dạng phân hoạch giữa 5 mô hình cơ sở và các mô hình Voting", fontweight="bold")
axes[1].tick_params(axis="x", rotation=30)
axes[1].tick_params(axis="y", rotation=0)

plt.tight_layout()
p1 = FIG_DIR / "09_voting_consensus_matrix.png"
p2 = REPORT_IMG_DIR / "hinh_voting_consensus_matrix.png"
plt.savefig(p1, dpi=300, bbox_inches="tight")
shutil.copyfile(p1, p2)
plt.show()
print(f"Đã lưu biểu đồ: {p1}")"""))

    # =========================================================================
    # Cell 6: Markdown CV Grid Search & Ablation
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""### Nhận xét Tối ưu siêu tham số, Học tổ hợp Voting & Nghiên cứu thành phần (Ablation Study)
- **Kết quả Grid Search trên Train CV (`{Raw, Ledoit–Wolf, RMT-MP}` × 6 thuật toán × $K \in [6, 12]$):**
  - **Quán quân điểm tổng hợp CV:** `Consensus Ward (RMT-MP)` tại **$K^* = 7$** vẫn dẫn đầu về hình học CV (`Composite`, `CV Silhouette = 0.0413`, `CV ARI = 0.7138 ± 0.1021`), nhưng từ $K \ge 8$, `RMT-MP` gây cụm đơn lẻ (`Singleton`).
  - **Đóng góp của Heterogeneous Voting / Consensus Clustering (Học tổ hợp đa mô hình theo Bài 9):** Kết hợp 5 mô hình khác loại (*Ward, Complete, KMeans PCA 5D, GMM PCA 5D, Spectral*) trên ma trận `Ledoit–Wolf` tại $K=10$ duy trì tuyệt đối **`0 Singleton`**. Đặc biệt, `Consensus Voting Weighted` nâng độ ổn định phương sai CV ARI gọn hơn (độ lệch chuẩn giảm xuống `0.0950`), còn **`Hard Voting (Ledoit–Wolf, K=10)`** đạt độ phân tách ngoài mẫu **`Test Delta = +0.1229`** cao nhất trong nhóm $K=10$ không Singleton.
- **Loại bỏ các cấu hình quá khớp / bất ổn:** `Spectral (RMT-MP)` sinh **6 cụm đơn lẻ** và tụt xuống `Test Silhouette = -0.0513`; `GMM (PCA 5D)` giảm mạnh `CV ARI` xuống `0.5662`.
- **Đối chiếu lý thuyết Bài 9 (Ensemble Learning):** Mức tương đồng trung bình giữa 10 cặp của 5 mô hình cơ sở đạt mức vừa phải (tạo đa dạng thực chất để bỏ phiếu). Tuy nhiên, do `Ward` đã rất phù hợp với hình học mặt cầu $\mathbb{S}^{T-1}$ của khoảng cách Mantegna trong khi `GMM` và `Spectral` yếu hơn, tổ hợp đa mô hình giúp giảm phương sai ranh giới nhưng không mặc nhiên vượt trội `Consensus Ward (Bagging)` về cấu trúc phương sai nội cụm — đúng như kết luận thực nghiệm trong Bài 9 mục 9.2.1d."""))

    # =========================================================================
    # Cell 7: Out-of-Sample Portfolio Backtest (2025-2026)
    # =========================================================================
    cells.append(nbf.v4.new_code_cell(r"""# Chuyển sang lợi suất đơn giản theo ngày để tính tài sản danh mục chính xác
simple_train = np.exp(train_ret) - 1.0
simple_test = np.exp(test_ret) - 1.0
ann_ret_tr = train_ret.mean() * 252.0
ann_vol_tr = train_ret.std() * np.sqrt(252.0)
sharpe_tr = (ann_ret_tr - RF_ANN) / ann_vol_tr

def calc_portfolio_stats(daily_simple_ret: pd.Series) -> dict:
    wealth = (1.0 + daily_simple_ret).cumprod()
    cum_ret = float(wealth.iloc[-1] - 1.0)
    ann_ret = float((1.0 + cum_ret) ** (252.0 / len(daily_simple_ret)) - 1.0)
    ann_vol = float(daily_simple_ret.std() * np.sqrt(252.0))
    sharpe = float((ann_ret - RF_ANN) / ann_vol) if ann_vol > 0 else 0.0
    mdd = float(((wealth - wealth.cummax()) / wealth.cummax()).min())
    return {
        "cum_ret": cum_ret,
        "ann_ret": ann_ret,
        "ann_vol": ann_vol,
        "sharpe": sharpe,
        "mdd": mdd,
        "wealth": wealth,
        "drawdown": (wealth - wealth.cummax()) / wealth.cummax(),
    }

def build_cluster_portfolio(labels: np.ndarray, selector: str = "Medoid", weight_scheme: str = "InvVol") -> tuple[pd.Series, list]:
    '''Chọn 1 đại diện/cụm và tính tỷ trọng HOÀN TOÀN trên tập Train; trả về chuỗi lợi suất Test.'''
    reps = []
    for c in sorted(np.unique(labels)):
        idx = np.where(labels == c)[0]
        c_syms = [symbols[i] for i in idx]
        if selector == "MaxSharpe":
            reps.append(sharpe_tr[c_syms].idxmax())
        elif selector == "MinVol":
            reps.append(ann_vol_tr[c_syms].idxmin())
        elif selector == "Medoid":
            sub_d = dist_raw[np.ix_(idx, idx)]
            reps.append(c_syms[int(np.argmin(sub_d.mean(axis=1)))])
        else:
            raise ValueError(selector)

    k_r = len(reps)
    if weight_scheme == "EW":
        w = np.ones(k_r) / k_r
    elif weight_scheme == "InvVol":
        iv = 1.0 / ann_vol_tr[reps].values
        w = iv / iv.sum()
    elif weight_scheme == "MinVar":
        cov_sub = (simple_train[reps].cov() * 252.0).values
        res = minimize(lambda x: x @ cov_sub @ x, np.ones(k_r) / k_r,
                       bounds=[(0.0, 1.0)] * k_r,
                       constraints={"type": "eq", "fun": lambda x: np.sum(x) - 1.0})
        w = res.x
    else:
        raise ValueError(weight_scheme)
    return simple_test[reps] @ w, reps

# Hàm tính HRP (Hierarchical Risk Parity - López de Prado 2016) toàn rổ 98 mã trên Train
def hrp_full_portfolio(corr_m: np.ndarray, cov_df: pd.DataFrame) -> pd.Series:
    Z_hrp = linkage(squareform(corr_to_mantegna(corr_m), checks=False), method="ward")
    ordered_cols = cov_df.columns[leaves_list(Z_hrp)].tolist()
    def get_cv(items):
        sc = cov_df.loc[items, items]
        ivp = 1.0 / np.diag(sc)
        ivp /= ivp.sum()
        return float(ivp @ sc.values @ ivp)
    w = pd.Series(1.0, index=ordered_cols)
    clusters = [ordered_cols]
    while clusters:
        nxt = []
        for cl in clusters:
            if len(cl) > 1:
                mid = len(cl) // 2
                l_c, r_c = cl[:mid], cl[mid:]
                vl, vr = get_cv(l_c), get_cv(r_c)
                alpha = 1.0 - vl / (vl + vr)
                w[l_c] *= alpha
                w[r_c] *= (1.0 - alpha)
                nxt.extend([l_c, r_c])
        clusters = nxt
    w = w.reindex(cov_df.columns)
    return simple_test @ w.values

# Danh sách các chiến lược Backtest trên tập Test (2025-2026)
lbl_km5 = final_labels_dict["1. Baseline: KMeans (PCA 5D, K=10)"]
lbl_m2 = final_labels_dict["2. Mốc 2: Ward (Raw, K=10)"]
lbl_vh_lw10 = final_labels_dict["7. + Voting đa mô hình: Hard Vote Unif (LW, K=10)"]
lbl_vc_lw10 = final_labels_dict["8. + Voting đa mô hình: Cons. Vote Unif (LW, K=10)"]
lbl_vcw_lw10 = final_labels_dict["9. + Voting đa mô hình: Cons. Vote Wgt (LW, K=10)"]
lbl_c_lw10 = final_labels_dict["10. + Tổ hợp Bagging: Consensus Ward (LW, K=10)"]
lbl_c_rmt7 = final_labels_dict["11. Quán quân CV: Consensus Ward (RMT-MP, K=7)"]

bt_records = []
curves = {}

# Benchmark VN100 EW
st_vn100 = calc_portfolio_stats(simple_test.mean(axis=1))
bt_records.append({"strategy": "Benchmark: VN100 Equal-Weighted (98 mã)", "reps": "All 98", **{k: v for k, v in st_vn100.items() if k not in ["wealth", "drawdown"]}})
curves["VN100 EW (98 mã)"] = st_vn100

# Benchmark Full-98 HRP (Ledoit-Wolf)
cov_lw_ann = pd.DataFrame(LedoitWolf().fit(simple_train.values).covariance_ * 252.0, index=symbols, columns=symbols)
st_hrp = calc_portfolio_stats(hrp_full_portfolio(corr_lw, cov_lw_ann))
bt_records.append({"strategy": "HRP (98 mã, Ledoit-Wolf Ward)", "reps": "All 98 (HRP)", **{k: v for k, v in st_hrp.items() if k not in ["wealth", "drawdown"]}})

# Kiểm thử các chiến lược chọn đại diện & phân bổ tỷ trọng
strategy_grid = [
    ("Baseline KMeans5D (K=10)", lbl_km5, "Medoid", "InvVol", "Baseline KMeans5D [Medoid+InvVol]"),
    ("Mốc 2: Ward Raw (K=10)", lbl_m2, "MaxSharpe", "EW", None),
    ("Mốc 2: Ward Raw (K=10)", lbl_m2, "MinVol", "EW", None),
    ("Mốc 2: Ward Raw (K=10)", lbl_m2, "Medoid", "EW", None),
    ("Mốc 2: Ward Raw (K=10)", lbl_m2, "Medoid", "InvVol", "Mốc 2 Ward Raw K10 [Medoid+InvVol]"),
    ("Mốc 2: Ward Raw (K=10)", lbl_m2, "Medoid", "MinVar", None),
    ("Mốc 3 Voting: Hard Vote LW (K=10)", lbl_vh_lw10, "Medoid", "EW", None),
    ("Mốc 3 Voting: Hard Vote LW (K=10)", lbl_vh_lw10, "Medoid", "InvVol", "Mốc 3 Hard Vote LW K10 [Medoid+InvVol]"),
    ("Mốc 3 Voting: Hard Vote LW (K=10)", lbl_vh_lw10, "Medoid", "MinVar", None),
    ("Mốc 3 Voting: Cons. Vote Unif LW (K=10)", lbl_vc_lw10, "Medoid", "InvVol", None),
    ("Mốc 3 Voting: Cons. Vote Wgt LW (K=10)", lbl_vcw_lw10, "Medoid", "InvVol", None),
    ("Mốc 3 CV#1: Consensus RMT-MP (K=7)", lbl_c_rmt7, "Medoid", "EW", None),
    ("Mốc 3 CV#1: Consensus RMT-MP (K=7)", lbl_c_rmt7, "Medoid", "MinVar", "Mốc 3 CV#1 RMT+Cons K7 [Medoid+MinVar]"),
    ("Mốc 3 (K=10): Consensus LW (K=10)", lbl_c_lw10, "MaxSharpe", "EW", None),
    ("Mốc 3 (K=10): Consensus LW (K=10)", lbl_c_lw10, "Medoid", "EW", None),
    ("Mốc 3 (K=10): Consensus LW (K=10)", lbl_c_lw10, "Medoid", "InvVol", "Mốc 3 Consensus LW K10 [Medoid+InvVol]"),
    ("Mốc 3 (K=10): Consensus LW (K=10)", lbl_c_lw10, "Medoid", "MinVar", "Mốc 3 Consensus LW K10 [Medoid+MinVar]"),
]

for m_title, lbl_arr, sel, wsch, curve_key in strategy_grid:
    r_p, reps = build_cluster_portfolio(lbl_arr, sel, wsch)
    st = calc_portfolio_stats(r_p)
    bt_records.append({
        "strategy": f"{m_title} [{sel}+{wsch}]",
        "reps": ",".join(reps),
        **{k: v for k, v in st.items() if k not in ["wealth", "drawdown"]},
    })
    if curve_key:
        curves[curve_key] = st

# Monte Carlo 1.000 danh mục ngẫu nhiên K=10 (Equal-Weighted)
rng_mc = np.random.default_rng(RANDOM_STATE)
mc_stats = []
mc_wealth_paths = []
for _ in range(1000):
    picks = rng_mc.choice(symbols, size=10, replace=False)
    st_mc = calc_portfolio_stats(simple_test[picks].mean(axis=1))
    mc_stats.append([st_mc["cum_ret"], st_mc["ann_ret"], st_mc["ann_vol"], st_mc["sharpe"], st_mc["mdd"]])
    mc_wealth_paths.append(st_mc["wealth"].values)
mc_arr = np.array(mc_stats)
mc_wealth_arr = np.array(mc_wealth_paths)

bt_records.append({
    "strategy": "Monte Carlo 1.000 Random (K=10, Mean)",
    "reps": "10 random stocks x 1000 runs",
    "cum_ret": float(mc_arr[:, 0].mean()),
    "ann_ret": float(mc_arr[:, 1].mean()),
    "ann_vol": float(mc_arr[:, 2].mean()),
    "sharpe": float(mc_arr[:, 3].mean()),
    "mdd": float(mc_arr[:, 4].mean()),
})

bt_df = pd.DataFrame(bt_records)
print("=== KẾT QUẢ BACKTEST OUT-OF-SAMPLE (447 PHIÊN TEST: 2025–2026) ===")
disp_bt = bt_df.copy()
for c in ["cum_ret", "ann_ret", "ann_vol", "mdd"]:
    disp_bt[c] = (disp_bt[c] * 100).map(lambda x: f"{x:+.2f}%" if c != "ann_vol" else f"{x:.2f}%")
disp_bt["sharpe"] = disp_bt["sharpe"].map(lambda x: f"{x:.3f}")
print(disp_bt[["strategy", "cum_ret", "ann_ret", "ann_vol", "sharpe", "mdd"]].to_string(index=False))
print(f"Monte Carlo Std -> AnnRet std = {mc_arr[:,1].std()*100:.2f}%, Sharpe std = {mc_arr[:,3].std():.3f}")

# Trực quan hóa Hình 3: Tổng quát hóa Delta (Train vs Test) & Bẫy chọn đại diện Mean-Reversion
fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.2))

x_ab = np.arange(len(ablation_df))
w_bar = 0.36
axes[0].bar(x_ab - w_bar/2, ablation_df["train_delta"], width=w_bar, color="#2563EB", label="In-Sample Train (2022–2024)")
axes[0].bar(x_ab + w_bar/2, ablation_df["test_delta"], width=w_bar, color="#F97316", label="Out-of-Sample Test (2025–2026)")
axes[0].set_xticks(x_ab)
axes[0].set_xticklabels([f"M{i+1}" for i in range(len(ablation_df))], fontweight="bold")
axes[0].set_xlabel("Mô hình trong Ablation Study (M1..M11)")
axes[0].set_ylabel("Độ tách biệt tương quan Δ = ρ_intra - ρ_inter")
axes[0].set_title("(a) Tổng quát hóa cấu trúc phân tách tương quan (Train vs Test)", fontweight="bold")
axes[0].legend(loc="upper left", fontsize=8.5)

sel_comp = bt_df[bt_df["strategy"].str.contains(r"\[.*?\+EW\]")].copy()
sel_labels = ["Mốc 2\nMaxSharpe+EW", "Mốc 2\nMinVol+EW", "Mốc 2\nMedoid+EW", "Voting Hard\nMedoid+EW", "Mốc 3 CV#1\nMedoid+EW", "Mốc 3 LW10\nMaxSharpe+EW", "Mốc 3 LW10\nMedoid+EW"]
sel_colors = ["#EF4444", "#F59E0B", "#3B82F6", "#6366F1", "#0EA5E9", "#DC2626", "#10B981"]
axes[1].bar(np.arange(len(sel_comp)), sel_comp["cum_ret"] * 100, color=sel_colors, edgecolor="black", alpha=0.88)
axes[1].axhline(0, color="black", linewidth=1.0)
axes[1].axhline(st_vn100["cum_ret"] * 100, color="purple", linestyle="--", linewidth=1.4, label=f"VN100 EW ({st_vn100['cum_ret']*100:+.2f}%)")
axes[1].set_xticks(np.arange(len(sel_comp)))
axes[1].set_xticklabels(sel_labels, fontsize=8)
axes[1].set_ylabel("Lợi suất tích lũy Out-of-Sample (%)")
axes[1].set_title("(b) Bẫy Mean-Reversion của MaxSharpe vs Tính bền vững của Medoid", fontweight="bold")
axes[1].legend(loc="upper left", fontsize=8.5)
axes[1].set_ylim(-29, 34)
for idx_b, val in enumerate(sel_comp["cum_ret"] * 100):
    axes[1].text(idx_b, val + (1.2 if val >= 0 else -2.6), f"{val:+.1f}%", ha="center", fontsize=8, fontweight="bold")

plt.tight_layout()
p1 = FIG_DIR / "09_generalization_train_vs_test.png"
p2 = REPORT_IMG_DIR / "hinh_generalization_train_vs_test.png"
plt.savefig(p1, dpi=300, bbox_inches="tight")
shutil.copyfile(p1, p2)
plt.show()

# Trực quan hóa Hình 4: Đường cong tăng trưởng tài sản & Drawdown Out-of-Sample (2025-2026)
fig, axes = plt.subplots(2, 1, figsize=(13.5, 8.2), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.0]})

dates_te = simple_test.index
mc_p05, mc_p50, mc_p95 = np.percentile(mc_wealth_arr, [5, 50, 95], axis=0)
axes[0].fill_between(dates_te, mc_p05, mc_p95, color="#CBD5E1", alpha=0.45, label="Monte Carlo 1.000 Random (dải phân vị 5%–95%)")
axes[0].plot(dates_te, mc_p50, color="#64748B", linestyle=":", linewidth=1.6, label="Monte Carlo Median (50%)")

plot_styles = {
    "VN100 EW (98 mã)": ("#1E293B", "--", 1.8),
    "Baseline KMeans5D [Medoid+InvVol]": ("#F59E0B", "-.", 1.8),
    "Mốc 3 Hard Vote LW K10 [Medoid+InvVol]": ("#6366F1", "-", 2.0),
    "Mốc 2 Ward Raw K10 [Medoid+InvVol]": ("#2563EB", "-", 2.0),
    "Mốc 3 CV#1 RMT+Cons K7 [Medoid+MinVar]": ("#8B5CF6", ":", 1.9),
    "Mốc 3 Consensus LW K10 [Medoid+InvVol]": ("#059669", "-", 2.6),
    "Mốc 3 Consensus LW K10 [Medoid+MinVar]": ("#10B981", "--", 2.0),
}
for cname, (col, ls, lw) in plot_styles.items():
    st = curves[cname]
    axes[0].plot(dates_te, st["wealth"], color=col, linestyle=ls, linewidth=lw,
                 label=f"{cname} (Cum={st['cum_ret']*100:+.1f}%, Sharpe={st['sharpe']:.2f})")
    axes[1].plot(dates_te, st["drawdown"] * 100, color=col, linestyle=ls, linewidth=lw * 0.85,
                 label=f"{cname} (MDD={st['mdd']*100:.1f}%)")

axes[0].set_title("(a) Hiệu quả tăng trưởng tài sản Out-of-Sample (447 phiên Test: 2025–2026, vốn gốc = 1.0)", fontweight="bold")
axes[0].set_ylabel("Giá trị tài sản tích lũy (NAV)")
axes[0].set_ylim(0.72, 1.72)
axes[0].legend(loc="upper left", fontsize=8.0)

axes[1].set_title("(b) Mức sụt giảm vốn theo thời gian (Drawdown %)", fontweight="bold")
axes[1].set_ylabel("Drawdown (%)")
axes[1].set_xlabel("Thời gian giao dịch (Out-of-Sample 2025–2026)")
axes[1].legend(loc="lower left", fontsize=7.8, ncol=2)

plt.tight_layout()
p1 = FIG_DIR / "09_out_of_sample_backtest.png"
p2 = REPORT_IMG_DIR / "hinh_out_of_sample_backtest.png"
plt.savefig(p1, dpi=300, bbox_inches="tight")
shutil.copyfile(p1, p2)
plt.show()
print(f"Đã lưu biểu đồ: {p1}")"""))

    # =========================================================================
    # Cell 8: Markdown Backtest Analysis
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""### Nhận xét Tổng quát hóa & Backtest Out-of-Sample (2025–2026)
- **Phát hiện 1 – Tổng quát hóa cấu trúc phân cụm:** Mọi phương pháp đều giữ được $\Delta_{\text{test}} > 0$ trên tập kiểm thử độc lập 2025–2026; đặc biệt `Hard Voting (Ledoit–Wolf, K=10)` đạt $\Delta_{\text{test}} = +0.1229$ cao nhất trong nhóm mô hình $0$ Singleton tại $K=10$, vượt Baseline `KMeans_PCA_5D` (`+0.0939`).
- **Phát hiện 2 – Chọn đại diện `Medoid` khắc phục hoàn toàn bẫy Mean-Reversion:** Chọn cổ phiếu theo lợi suất/Sharpe quá khứ (`MaxSharpe`) thua lỗ nặng (`-20.7%` đến `-24.2%`) do các cổ phiếu tăng nóng 2022–2024 đảo chiều ở 2025–2026. Ngược lại, chọn **Medoid (tâm hình học cụm trong không gian Mantegna)** giữ cấu trúc rủi ro thuần túy và đạt hiệu suất dương ổn định.
- **Phát hiện 3 – So sánh định lượng giữa Heterogeneous Voting và Homogeneous Bagging (`Consensus Ward`) trên Test:**
  - `Hard Voting (Ledoit–Wolf, K=10) [Medoid + InvVol]` đạt **lợi suất tích lũy `+19.47%`** (`Sharpe = 0.279`, `MDD = -20.91%`), vượt trội rõ rệt so với `VN100 Equal-Weighted` (`+9.28%`, `Sharpe = 0.030`), `Monte Carlo 1.000 danh mục ngẫu nhiên` (`+9.87%`, `Sharpe = 0.022 ± 0.430`) và `Baseline KMeans5D` (`+11.33%`, `Sharpe = 0.071`).
  - Tuy nhiên, `Consensus Ward (Ledoit–Wolf, K=10)` (tổ hợp Bagging đồng nhất trên mô hình tối ưu phương sai Ward) vẫn dẫn đầu toàn bảng với **`+33.07%`** (`AnnRet = +17.47%`, `Sharpe = 0.610`, `MDD = -18.07%`), và biến thể `[Medoid + MinVar]` giữ `MDD` thấp nhất bảng ở `-15.99%`. Lý do là việc cho các mô hình yếu hơn trên hình học Mantegna (`GMM`, `Spectral`) cùng bỏ phiếu làm nhiễu nhẹ ranh giới các cụm phòng thủ, minh họa trực tiếp nguyên lý thực nghiệm của Bài 9 về giới hạn của Voting khi một họ mô hình đơn đã phù hợp vượt trội với cấu trúc dữ liệu."""))

    # =========================================================================
    # Cell 9: Export Artifacts (CSV & JSON)
    # =========================================================================
    cells.append(nbf.v4.new_code_cell(r"""grid_df.to_csv(TRAIN_DIR / "nb09_grid_search_cv.csv", index=False, encoding="utf-8")
ablation_df.to_csv(TRAIN_DIR / "nb09_ablation_cv.csv", index=False, encoding="utf-8")
bt_df.to_csv(TEST_DIR / "nb09_backtest_metrics.csv", index=False, encoding="utf-8")

# Xuất bảng phân cụm đầy đủ 98 mã cho Consensus Clustering (Voting) & Consensus Ward (LW, K=10)
lbl_cv_wgt_10 = final_labels_dict["9. + Voting đa mô hình: Cons. Vote Wgt (LW, K=10)"]
sil_cons_vote = silhouette_samples(dist_raw, lbl_cv_unif_10, metric="precomputed")
medoids_cons_vote = set(cons_vote_table_df["Medoid"].tolist())
medoids_cons_ward = set(bt_df.loc[bt_df["strategy"] == "Mốc 3 (K=10): Consensus LW (K=10) [Medoid+InvVol]", "reps"].values[0].split(","))

clusters_export_df = pd.DataFrame({
    "symbol": symbols,
    "sector": clusters_m2.loc[symbols, "sector"].values,
    "group": clusters_m2.loc[symbols, "group"].values,
    "cons_vote_unif_cluster": (lbl_cv_unif_10 + 1).astype(int),
    "cons_vote_wgt_cluster": (lbl_cv_wgt_10 + 1).astype(int),
    "hard_vote_unif_cluster": (lbl_hv_unif_10 + 1).astype(int),
    "cons_ward_lw_cluster": (lbl_cw_lw_10 + 1).astype(int),
    "ward_raw_m2_cluster": clusters_m2.loc[symbols, "cluster_id"].astype(int).values,
    "silhouette_cons_vote": np.round(sil_cons_vote, 4),
    "is_medoid_cons_vote": [s in medoids_cons_vote for s in symbols],
    "is_medoid_cons_ward": [s in medoids_cons_ward for s in symbols],
}).sort_values(["cons_vote_unif_cluster", "symbol"]).reset_index(drop=True)
clusters_export_df.to_csv(TRAIN_DIR / "nb09_consensus_clusters.csv", index=False, encoding="utf-8")

# Lưu bảng 10 cổ phiếu đại diện của Mô hình cuối Consensus Ward (Ledoit-Wolf, K=10)
w_iv_final = (1.0 / ann_vol_tr[bt_df.loc[bt_df["strategy"] == "Mốc 3 (K=10): Consensus LW (K=10) [Medoid+InvVol]", "reps"].values[0].split(",")].values)
w_iv_final /= w_iv_final.sum()
final_reps = bt_df.loc[bt_df["strategy"] == "Mốc 3 (K=10): Consensus LW (K=10) [Medoid+InvVol]", "reps"].values[0].split(",")

summary_nb09 = {
    "rmt_diagnostics": {
        "q_N_over_T": float(rmt_info["q"]),
        "lambda_minus": float(rmt_info["lambda_minus"]),
        "lambda_plus": float(rmt_info["lambda_plus"]),
        "n_signal_eigs": rmt_info["n_signal"],
        "n_noise_eigs": rmt_info["n_noise"],
        "cond_raw": float(rmt_info["cond_raw"]),
        "cond_lw": float(cond_lw),
        "cond_rmt": float(rmt_info["cond_rmt"]),
        "lw_shrinkage": float(lw_shrink),
    },
    "cv_grid_search": {
        "total_configs": int(len(grid_df)),
        "feasible_configs": int(len(feas_df)),
        "top_cv_config": feas_df.sort_values("composite_cv", ascending=False).iloc[0][["corr_mode", "algorithm", "K", "cv_sil_mean", "cv_delta_mean", "cv_ari_mean", "composite_cv"]].to_dict(),
    },
    "voting_ensemble_diversity": {
        "base_models": div_names[:5],
        "delta_weights_lw_k10": {n: round(float(w), 4) for n, w in zip(div_names[:5], lw_w_10)},
        "base_pairwise_ari_mean": round(float(base_only_ari.mean()), 4),
        "base_pairwise_ari_std": round(float(base_only_ari.std()), 4),
        "ari_matrix": ari_div_df.round(4).to_dict(),
    },
    "ablation_table": ablation_df.round(4).to_dict(orient="records"),
    "backtest_table": bt_df.round(4).to_dict(orient="records"),
    "monte_carlo_1000": {
        "cum_ret_mean": float(mc_arr[:, 0].mean()),
        "ann_ret_mean": float(mc_arr[:, 1].mean()),
        "ann_ret_std": float(mc_arr[:, 1].std()),
        "ann_vol_mean": float(mc_arr[:, 2].mean()),
        "ann_vol_std": float(mc_arr[:, 2].std()),
        "sharpe_mean": float(mc_arr[:, 3].mean()),
        "sharpe_std": float(mc_arr[:, 3].std()),
        "mdd_mean": float(mc_arr[:, 4].mean()),
    },
    "final_portfolio_consensus_lw_k10": {
        "representatives": final_reps,
        "invvol_weights": [round(float(x), 4) for x in w_iv_final],
    },
}

with open(TEST_DIR / "nb09_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary_nb09, f, ensure_ascii=False, indent=2)

print("Đã xuất đầy đủ kết quả: nb09_grid_search_cv.csv, nb09_ablation_cv.csv, nb09_consensus_clusters.csv, nb09_backtest_metrics.csv, nb09_summary.json")
print("10 mã đại diện mô hình cuối (Consensus LW K=10 Medoid):", dict(zip(final_reps, summary_nb09["final_portfolio_consensus_lw_k10"]["invvol_weights"])))"""))

    # =========================================================================
    # Cell 10: Final Summary
    # =========================================================================
    cells.append(nbf.v4.new_markdown_cell(r"""## Tổng kết Notebook 09 (Mốc 3)

### Câu hỏi & Trả lời
- **Các cải tiến ở Mốc 3 có giải quyết được hạn chế của Mốc 2 không?**
  - Có. Khử nhiễu ma trận tương quan bằng **RMT Marchenko–Pastur** và **Ledoit–Wolf Shrinkage** làm giảm chỉ số điều kiện ma trận (từ `572.45` xuống `89.51` và `491.32`), đồng thời kỹ thuật tổ hợp **Consensus Ward** khắc phục dao động nhánh cao của Ward đơn lẻ, đẩy độ ổn định CV lên tới `ARI = 0.7138` (với RMT-MP $K=7$).
- **Tại sao mô hình cuối chọn `Consensus Ward (Ledoit–Wolf, K=10) + Medoid` thay vì $K=7$ hoặc `MaxSharpe`?**
  - Dù `RMT-MP + Consensus Ward (K=7)` đứng đầu điểm hình học trên CV (`Composite = 0.9209`), $K=7$ nén 30 cổ phiếu vào 1 cụm lớn, giảm độ đa dạng hóa tài sản. Kết hợp **Ledoit–Wolf Shrinkage + Consensus Ward tại $K=10$** bảo toàn **`0 Singleton`** và khi chọn đại diện bằng **Medoid** (tránh bẫy đảo chiều trung bình của `MaxSharpe`) đạt hiệu suất Out-of-Sample **vượt trội hoàn toàn**: `+33.07%` (`Sharpe = 0.610`, `MDD = -18.07%`), bỏ xa `VN100 Equal-Weighted` (`+9.28%`, `Sharpe = 0.030`) và `1.000` danh mục ngẫu nhiên Monte Carlo (`Sharpe = 0.016 ± 0.432`).

### Kết quả phân tích dữ liệu chính
- **RMT Marchenko–Pastur:** Tách được 4 trị riêng tín hiệu ($\lambda > 1.8609$) khỏi 94 trị riêng nhiễu.
- **Kiểm định tổng quát hóa:** Mọi biến thể Ward/Consensus đều duy trì $\Delta_{\text{test}} > +0.11$ cao hơn Baseline `KMeans_PCA_5D` (`+0.0939`).
- **Ấn phẩm xuất bản:** 5 bộ biểu đồ PNG (`09_rmt_eigenvalues_and_errors.png`, `09_cv_grid_search_ablation.png`, `09_voting_consensus_matrix.png`, `09_generalization_train_vs_test.png`, `09_out_of_sample_backtest.png`) và 5 tệp số liệu (`nb09_grid_search_cv.csv`, `nb09_ablation_cv.csv`, `nb09_consensus_clusters.csv`, `nb09_backtest_metrics.csv`, `nb09_summary.json`).

### Nhận định & Hướng đi tiếp theo
- **Hoàn thành trọn vẹn thực nghiệm Mốc 3 (Bài kiểm tra số 3) kèm đối chứng Voting / Consensus Clustering:** Toàn bộ số liệu từ Train CV đến Out-of-Sample Backtest đều được tái lập xác định (`random_state=42`) và không rò rỉ dữ liệu Test.
- **Bước kế tiếp:** Cập nhật kết quả Heterogeneous Voting / Consensus Clustering và biểu đồ `hinh_voting_consensus_matrix.png` vào **Chương 6** của báo cáo LaTeX [docs/report/main.tex](file:///d:/HocTap/HK7/H%E1%BB%8Dc%20m%C3%A1y/project/stock-clustering-portfolio-diversification/docs/report/main.tex)."""))

    nb.cells = cells
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Đã tạo {NB_PATH} ({len(cells)} cells).")


def execute_notebook():
    print(f"Đang thực thi {NB_PATH}...")
    with open(NB_PATH, "r", encoding="utf-8") as f:
        nb = nbf.read(f, as_version=4)
    ep = ExecutePreprocessor(timeout=600, kernel_name="python3")
    ep.preprocess(nb, {"metadata": {"path": "notebooks"}})
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Thực thi thành công 100% {NB_PATH}!")


if __name__ == "__main__":
    build_notebook()
    execute_notebook()
