import type { IndexedDataset } from './dataLoader';

interface ConceptEntry {
  id: string;
  keywords: RegExp;
  answer: (ds: IndexedDataset) => string;
}

const CONCEPTS: ConceptEntry[] = [
  {
    id: 'inverse_volatility',
    keywords: /\b(inverse[\s-]*vol(?:atility)?|inv[\s-]*vol|nghich dao bien dong)\b/,
    answer: (ds) => {
      const m = ds.raw.benchmarks.find((b) => b.strategy.toLowerCase().includes('inv-vol') && b.strategy.toLowerCase().includes('medoid'));
      const perf = m
        ? ` Trên tập Test ${ds.raw.label}, chiến lược **Medoid (Inv-Vol)** đạt **${m.cumulativeReturnPct > 0 ? '+' : ''}${m.cumulativeReturnPct}%** (biến động ${m.annualizedVolPct}%, Sharpe **${m.sharpeRatio}**, Max Drawdown **${m.maxDrawdownPct}%**).`
        : '';
      return [
        '**Inverse-Volatility (Inv-Vol)** là cách chia tỷ trọng vốn **tỷ lệ nghịch với độ biến động (rủi ro)** của từng cổ phiếu: `w_i ∝ 1 / σ_i`.',
        '- Mã **dao động êm hơn** (như nhóm phòng thủ/tiêu dùng) được phân bổ **nhiều vốn hơn**.',
        `- Mã **biến động mạnh** được giữ **tỷ trọng nhỏ hơn** để cả danh mục bớt giật mạnh khi thị trường xấu.${perf}`,
      ].join('\n');
    },
  },
  {
    id: 'mantegna_distance',
    keywords: /\b(mantegna|khoang cach tuong quan|correlation distance|metric)\b/,
    answer: (ds) => [
      '**Khoảng cách Mantegna** chuyển đổi hệ số tương quan Pearson `ρ` thành khoảng cách hình học chuẩn metric: **`d(i, j) = √(2 × (1 - ρ_{i,j}))`** (giá trị trong `[0, 2]`).',
      '- `ρ = 1` (biến động giống hệt) → **`d = 0`** (nằm sát nhau).',
      '- `ρ = 0` (độc lập) → **`d ≈ 1.41`**; `ρ = -1` (ngược pha) → **`d = 2`** (xa nhất).',
      `- Nhờ thỏa mãn bất đẳng thức tam giác (0 vi phạm khi kiểm chứng trên ${ds.raw.label}), Dendrogram không bị méo khi gom cụm.`,
    ].join('\n'),
  },
  {
    id: 'medoid_vs_maxsharpe',
    keywords: /\b(medoid|max[\s-]*sharpe|dai dien cum)\b/,
    answer: (ds) => {
      const med = ds.raw.benchmarks.find((b) => b.strategy.toLowerCase().includes('medoid') && b.strategy.toLowerCase().includes('inv-vol'));
      const ms = ds.raw.benchmarks.find((b) => b.strategy.toLowerCase().includes('maxsharpe') && b.strategy.toLowerCase().includes('inv-vol'));
      const comp =
        med && ms
          ? ` Trên tập Test ${ds.raw.label}, **Medoid (Inv-Vol)** đạt **${med.cumulativeReturnPct > 0 ? '+' : ''}${med.cumulativeReturnPct}%** (Sharpe **${med.sharpeRatio}**), vượt trội so với **MaxSharpe (Inv-Vol)** là **${ms.cumulativeReturnPct > 0 ? '+' : ''}${ms.cumulativeReturnPct}%** (Sharpe **${ms.sharpeRatio}**).`
          : '';
      return [
        '**Medoid** là mã cổ phiếu nằm **gần tâm nhất của cụm** (có tương quan trung bình nội cụm cao nhất), đại diện bền vững cho đặc tính biến động của cả nhóm.',
        '- **Vì sao ưu tiên Medoid thay vì MaxSharpe?** Mã `MaxSharpe` chọn theo hiệu suất quá khứ dễ bị **overfitting** (chạy theo mã tăng nóng ở giai đoạn Train rồi đảo chiều ở giai đoạn Test).',
        `- Ngược lại, Medoid đại diện đúng cấu trúc rủi ro của cụm nên ổn định hơn ngoài mẫu.${comp}`,
      ].join('\n');
    },
  },
  {
    id: 'sharpe_mdd',
    keywords: /\b(sharpe|max[\s-]*drawdown|drawdown|mdd|sut giam toi da)\b/,
    answer: (ds) => [
      '- **Sharpe Ratio** đo **lợi suất vượt trội trên mỗi đơn vị rủi ro**: `Sharpe = (R_p - R_f) / σ_p`. Chỉ số càng cao càng hiệu quả (dự án dùng `R_f = ' +
        `${(ds.raw.riskFreeRate * 100).toFixed(1)}%` +
        ` cho ${ds.raw.label}).`,
      '- **Max Drawdown (MDD)** là **mức sụt giảm sâu nhất từ đỉnh xuống đáy** của đường cong vốn trong giai đoạn kiểm thử (ví dụ `-19.29%` nghĩa là có lúc danh mục tạm giảm `19.29%` so với đỉnh trước đó).',
      '- Khi quản trị rủi ro, một danh mục tốt không chỉ có lợi suất cao mà cần **Sharpe cao và MDD nông**.',
    ].join('\n'),
  },
  {
    id: 'ward_hierarchical',
    keywords: /\b(ward|agglomerative|hierarchical|phan cum phan cap|dendrogram|linkage|single|complete|average|ccc|cophenetic)\b/,
    answer: (ds) => [
      `**Agglomerative Hierarchical Clustering (Ward Linkage)** là thuật toán gom cụm **từ dưới lên (Bottom-Up)**: ban đầu mỗi cổ phiếu là 1 cụm, sau đó liên tục gộp 2 cụm sao cho **tổng phương sai nội cụm tăng ít nhất**.`,
      `- Trên **${ds.raw.label}**, cấu hình tối ưu là **${ds.raw.modelMeta.linkage.toUpperCase()} | K* = ${ds.raw.modelMeta.kOptimal}** (Silhouette **${ds.raw.modelMeta.silhouette}**, chênh lệch tương quan nội-ngoại cụm **Δρ = +${ds.raw.modelMeta.deltaCorr}**, 0 cụm đơn lẻ).`,
      '- Ưu điểm lớn so với K-Means là kết quả **ổn định 100% (ARI = 1.0)** giữa các lần chạy vì không phụ thuộc khởi tạo ngẫu nhiên.',
    ].join('\n'),
  },
  {
    id: 'kmeans_pca',
    keywords: /\b(k[\s-]*means|pca|giam chieu|so sanh thuat toan)\b/,
    answer: () => [
      '- **PCA + K-Means** là phương pháp đối chứng trong đồ án: PCA nén chuỗi lợi suất sang không gian ít chiều hơn, rồi K-Means chia cụm dựa trên tâm ảo (centroid).',
      '- Điểm yếu của K-Means là **phụ thuộc khởi tạo ngẫu nhiên** và giả định cụm hình cầu trong không gian Euclid, dễ kém ổn định hơn khi số chiều lớn.',
      '- **Hierarchical Ward trên khoảng cách Mantegna** cho kết quả tất định (`ARI = 1.0`), không sinh cụm đơn lẻ và hiệu suất Out-of-Sample tốt hơn trên cả `VN100` lẫn `S&P 100`.',
    ].join('\n'),
  },
  {
    id: 'silhouette_ari_purity',
    keywords: /\b(silhouette|ari|adjusted rand|purity|tinh khiet|on dinh)\b/,
    answer: (ds) => [
      `- **Silhouette Score** đo mức độ gắn kết nội cụm so với tách biệt ngoại cụm (\`[-1, 1]\`); trên ${ds.raw.label} cấu hình tối ưu đạt **${ds.raw.modelMeta.silhouette}** (**Δρ = +${ds.raw.modelMeta.deltaCorr}**).`,
      `- **ARI (Adjusted Rand Index)** đo độ tương đồng giữa 2 cách phân cụm (ổn định theo thời gian 2022–2024 đạt trung bình **${ds.raw.modelMeta.meanInterPhaseAri}**).`,
      `- **Purity (Độ tinh khiết ngành)** kiểm tra các mã cùng cụm có trùng ngành thực tế không (tổng thể đạt **${(ds.raw.modelMeta.overallPurity * 100).toFixed(1)}%** trên ${ds.raw.label}).`,
    ].join('\n'),
  },
  {
    id: 'pearson_corr',
    keywords: /\b(pearson|tuong quan|correlation|rho)\b/,
    answer: () => [
      '**Hệ số tương quan Pearson (`ρ`)** đo mức độ 2 cổ phiếu **di chuyển cùng chiều** trong quá khứ (từ `-1` đến `+1`):',
      '- `ρ` gần **`+1`**: tăng/giảm cùng nhịp → **không giảm được rủi ro** nếu mua chung.',
      '- `ρ` gần **`0`**: di chuyển độc lập → **rất hữu ích để đa dạng hóa** danh mục.',
      '- `ρ` âm (gần **`-1`**): ngược chiều → giúp phòng thủ mạnh.',
    ].join('\n'),
  },
  {
    id: 'equal_weight',
    keywords: /\b(equal[\s-]*weight|chia deu|ty trong deu)\b/,
    answer: () => [
      '**Equal-Weight (EW)** là chiến lược **chia đều vốn** cho mọi cổ phiếu (`w_i = 1 / N`).',
      '- Ưu điểm: đơn giản, không cần ước lượng tham số rủi ro.',
      '- Hạn chế: cổ phiếu biến động mạnh vẫn chiếm tỷ trọng ngang cổ phiếu êm, nên độ rủi ro danh mục thường cao hơn **Inverse-Volatility (Inv-Vol)**.',
    ].join('\n'),
  },
  {
    id: 'diversification',
    keywords: /\b(da dang hoa|rui ro tap trung|diversif|tai sao.*k\s*=?\s*10|chon k)\b/,
    answer: (ds) => [
      '**Đa dạng hóa danh mục** là phân bổ vốn vào các cổ phiếu **ít tương quan với nhau** (đến từ các cụm biến động khác nhau), không đơn thuần là mua nhiều mã khác tên.',
      '- Nếu mua 3 mã khác tên nhưng cùng cụm (ví dụ `SSI`, `VCI`, `SHS`), khi thị trường xấu chúng vẫn rơi cùng lúc — gọi là **rủi ro tập trung**.',
      `- Mô hình chọn **K* = ${ds.raw.modelMeta.kOptimal} cụm** trên **${ds.raw.label}** vì quét thực nghiệm ` + '`K = 5..10`' + ` cho cấu trúc cân bằng, không cụm đơn lẻ và **Δρ = +${ds.raw.modelMeta.deltaCorr}**.`,
    ].join('\n'),
  },
];

export function isConceptQuestion(normText: string): boolean {
  return /\b(la gi|tai sao|vi sao|giai thich|khai niem|y nghia|hoat dong nhu the nao|khac gi|khac nhau|the nao la|duoc tinh nhu the nao|co nghia la)\b/.test(
    normText,
  );
}

export function answerConceptQuery(
  ds: IndexedDataset,
  normText: string,
): string | null {
  const matched: string[] = [];
  for (const entry of CONCEPTS) {
    if (entry.keywords.test(normText)) {
      matched.push(entry.answer(ds));
    }
  }
  if (matched.length === 0) return null;
  // Cap at 2 matched concepts so answers stay concise and readable
  return matched.slice(0, 2).join('\n\n');
}

export function answerPairExplanation(
  ds: IndexedDataset,
  symA: string,
  symB: string,
): string {
  const metaA = ds.symbolMetaMap.get(symA);
  const metaB = ds.symbolMetaMap.get(symB);
  const i = ds.symbolIndex.get(symA);
  const j = ds.symbolIndex.get(symB);
  if (!metaA || !metaB || i === undefined || j === undefined) return '';
  const corr = ds.raw.corrMatrix[i][j];
  const dist = ds.raw.distMatrix[i][j];
  const sameCluster = metaA.clusterId === metaB.clusterId;
  const sameSector = metaA.sector === metaB.sector;

  if (sameCluster) {
    return [
      `**${symA}** và **${symB}** hay biến động cùng chiều vì **đều nằm trong Cụm ${metaA.clusterId}** (${sameSector ? `cùng ngành **${metaA.sector}**` : `ngành ${metaA.sector} & ${metaB.sector} nhưng chịu chung dòng tiền`}).`,
      `- Tương quan lịch sử rất cao (**ρ = ${corr.toFixed(2)}**), khoảng cách Mantegna ngắn (**d = ${dist.toFixed(2)}**).`,
      '- Khi cùng ngành/dòng tiền nhạy cảm với cùng yếu tố (thanh khoản, lãi suất, tâm lý thị trường), cầm cả 2 mã làm tăng rủi ro tập trung thay vì đa dạng hóa.',
    ].join('\n');
  }

  return [
    `**${symA}** (Cụm ${metaA.clusterId} · ${metaA.sector}) và **${symB}** (Cụm ${metaB.clusterId} · ${metaB.sector}) nằm ở **2 cụm khác nhau**.`,
    `- Tương quan lịch sử **ρ = ${corr.toFixed(2)}**, khoảng cách Mantegna **d = ${dist.toFixed(2)}**.`,
    corr >= 0.5
      ? '- Dù khác cụm, hệ số tương quan vẫn ở mức khá nên vẫn có thể cùng giảm trong các nhịp bán tháo toàn thị trường.'
      : '- Hai mã biến động tương đối độc lập, có thể kết hợp để hỗ trợ phân tán rủi ro danh mục.',
  ].join('\n');
}

export function answerClusterLookup(
  ds: IndexedDataset,
  clusterId: number,
): string | null {
  const cl = ds.clusterMap.get(clusterId);
  if (!cl) return null;
  const shown = cl.symbols.slice(0, 12).join(', ');
  const more = cl.symbols.length > 12 ? ` và ${cl.symbols.length - 12} mã khác` : '';
  return [
    `**Cụm ${cl.clusterId}** (${ds.raw.label}) gồm **${cl.size} mã**, ngành chiếm ưu thế là **${cl.dominantSector}** (độ tinh khiết **${(cl.purity * 100).toFixed(1)}%**).`,
    `- Mã đại diện tâm cụm (**Medoid**): **${cl.medoid}**.`,
    `- Danh sách mã: ${shown}${more}.`,
  ].join('\n');
}
