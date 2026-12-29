import type {
  BacktestResult,
  CheckPortfolioResult,
  CurveMetrics,
  DuplicateClusterWarning,
  HoldingInput,
  MarketKey,
  NormalizedHolding,
  PortfolioStrategy,
  RelatedStockItem,
  RelatedStocksResult,
  SuggestPortfolioResult,
} from '../types';
import { getDataset, type IndexedDataset } from './dataLoader';

function round(value: number, digits = 4): number {
  if (!Number.isFinite(value)) return 0;
  const factor = 10 ** digits;
  return Math.round(value * factor) / factor;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function getCorr(ds: IndexedDataset, symA: string, symB: string): number {
  const i = ds.symbolIndex.get(symA);
  const j = ds.symbolIndex.get(symB);
  if (i === undefined || j === undefined) return 0;
  return ds.raw.corrMatrix[i][j];
}

function getDist(ds: IndexedDataset, symA: string, symB: string): number {
  const i = ds.symbolIndex.get(symA);
  const j = ds.symbolIndex.get(symB);
  if (i === undefined || j === undefined) return 2;
  return ds.raw.distMatrix[i][j];
}

export function normalizeHoldings(
  ds: IndexedDataset,
  input: HoldingInput[],
): { holdings: NormalizedHolding[]; unknownSymbols: string[] } {
  const aggWeight = new Map<string, number>();
  const hasAnyPositiveWeight = input.some(
    (item) => typeof item.weight === 'number' && Number.isFinite(item.weight) && item.weight > 0,
  );
  const unknownSet = new Set<string>();

  for (const item of input) {
    const sym = String(item.symbol ?? '').trim().toUpperCase();
    if (!sym) continue;
    if (!ds.symbolMetaMap.has(sym)) {
      unknownSet.add(sym);
      continue;
    }
    const rawWeight = hasAnyPositiveWeight
      ? Math.max(0, Number(item.weight ?? 0))
      : 1;
    aggWeight.set(sym, (aggWeight.get(sym) ?? 0) + rawWeight);
  }

  let totalWeight = 0;
  for (const w of aggWeight.values()) totalWeight += w;

  if (aggWeight.size === 0) {
    return { holdings: [], unknownSymbols: Array.from(unknownSet) };
  }

  if (totalWeight <= 0) {
    for (const sym of aggWeight.keys()) aggWeight.set(sym, 1);
    totalWeight = aggWeight.size;
  }

  const holdings: NormalizedHolding[] = [];
  for (const [sym, w] of aggWeight.entries()) {
    const meta = ds.symbolMetaMap.get(sym)!;
    holdings.push({
      symbol: sym,
      weight: round(w / totalWeight, 4),
      clusterId: meta.clusterId,
      sector: meta.sector,
      isMedoid: meta.isMedoid,
      annVolTrain: meta.annVolTrain,
    });
  }

  holdings.sort((a, b) => b.weight - a.weight);
  return { holdings, unknownSymbols: Array.from(unknownSet) };
}

function calcWeightedAvgCorr(
  ds: IndexedDataset,
  holdings: Array<{ symbol: string; weight: number }>,
): { avgCorr: number | null; maxPair: { pair: [string, string]; corr: number } | null } {
  if (holdings.length < 2) {
    return { avgCorr: null, maxPair: null };
  }

  let weightedSum = 0;
  let weightPairSum = 0;
  let maxPair: { pair: [string, string]; corr: number } | null = null;

  for (let i = 0; i < holdings.length; i++) {
    for (let j = i + 1; j < holdings.length; j++) {
      const a = holdings[i];
      const b = holdings[j];
      const corr = getCorr(ds, a.symbol, b.symbol);
      const pw = a.weight * b.weight;
      weightedSum += pw * corr;
      weightPairSum += pw;

      if (!maxPair || corr > maxPair.corr) {
        maxPair = { pair: [a.symbol, b.symbol], corr: round(corr, 4) };
      }
    }
  }

  const avgCorr = weightPairSum > 0 ? round(weightedSum / weightPairSum, 4) : null;
  return { avgCorr, maxPair };
}

export function checkPortfolio(
  market: MarketKey,
  inputHoldings: HoldingInput[],
): CheckPortfolioResult {
  const ds = getDataset(market);
  const { holdings, unknownSymbols } = normalizeHoldings(ds, inputHoldings);

  if (holdings.length === 0) {
    throw new Error('Không tìm thấy mã cổ phiếu hợp lệ nào trong danh mục đầu vào.');
  }

  const totalClusters = ds.raw.clusters.length;
  const clusterGroups = new Map<number, { symbols: string[]; totalWeight: number }>();
  for (const h of holdings) {
    const entry = clusterGroups.get(h.clusterId) ?? { symbols: [], totalWeight: 0 };
    entry.symbols.push(h.symbol);
    entry.totalWeight += h.weight;
    clusterGroups.set(h.clusterId, entry);
  }

  const distinctClusterCount = clusterGroups.size;
  const duplicateClusters: DuplicateClusterWarning[] = [];
  for (const [clusterId, info] of clusterGroups.entries()) {
    if (info.symbols.length >= 2) {
      const clusterMeta = ds.clusterMap.get(clusterId);
      duplicateClusters.push({
        clusterId,
        dominantSector: clusterMeta?.dominantSector ?? 'Khác',
        symbols: info.symbols,
        totalWeight: round(info.totalWeight, 4),
      });
    }
  }
  duplicateClusters.sort((a, b) => b.totalWeight - a.totalWeight);

  const { avgCorr, maxPair } = calcWeightedAvgCorr(ds, holdings);

  // Compute intuitive Diversification Score (0-100):
  // - 50% from cluster coverage relative to target (up to 6 distinct clusters gives full coverage points for retail portfolios)
  // - 50% from low average pairwise correlation
  const targetClustersForFull = Math.min(6, totalClusters);
  const clusterRatio = clamp(distinctClusterCount / targetClustersForFull, 0, 1);
  const corrComponent = avgCorr === null ? 0 : clamp((1 - avgCorr) / 0.9, 0, 1);
  const duplicatePenalty = duplicateClusters.reduce(
    (sum, dc) => sum + (dc.symbols.length - 1) * 7,
    0,
  );
  const rawScore =
    holdings.length === 1
      ? 15
      : clusterRatio * 50 + corrComponent * 50 - duplicatePenalty;
  const diversificationScore = Math.round(clamp(rawScore, 5, 100));

  const riskLevel: 'Thấp' | 'Trung bình' | 'Cao' =
    diversificationScore >= 70
      ? 'Thấp'
      : diversificationScore >= 45
        ? 'Trung bình'
        : 'Cao';

  const warnings: string[] = [];
  if (unknownSymbols.length > 0) {
    warnings.push(
      `Các mã chưa có trong dữ liệu ${ds.raw.label}: ${unknownSymbols.join(', ')}.`,
    );
  }
  if (holdings.length === 1) {
    warnings.push('Danh mục chỉ có 1 mã duy nhất nên chịu toàn bộ rủi ro đặc thù của doanh nghiệp.');
  }
  for (const dc of duplicateClusters) {
    const pct = (dc.totalWeight * 100).toFixed(1);
    warnings.push(
      `Rủi ro trùng cụm: ${dc.symbols.join(', ')} đều thuộc Cụm ${dc.clusterId} (${dc.dominantSector}), chiếm ${pct}% vốn.`,
    );
  }
  if (avgCorr !== null && avgCorr >= 0.55) {
    warnings.push(
      `Tương quan trung bình nội bộ ở mức cao (ρ = ${avgCorr.toFixed(2)}), các mã dễ giảm đồng loạt khi thị trường điều chỉnh.`,
    );
  }
  const topHolding = holdings[0];
  if (holdings.length >= 2 && topHolding.weight >= 0.55) {
    warnings.push(
      `Tỷ trọng tập trung mạnh vào ${topHolding.symbol} (${(topHolding.weight * 100).toFixed(1)}% danh mục).`,
    );
  }

  // Suggest up to 3 Medoid stocks from missing clusters with lowest avg correlation to current holdings
  const existingClusters = new Set(holdings.map((h) => h.clusterId));
  const candidates = ds.raw.medoidRepresentatives
    .map((sym) => ds.symbolMetaMap.get(sym))
    .filter((m): m is NonNullable<typeof m> => Boolean(m) && !existingClusters.has(m!.clusterId))
    .map((meta) => {
      const avgCorrToPortfolio =
        holdings.reduce((sum, h) => sum + h.weight * getCorr(ds, meta.symbol, h.symbol), 0);
      return {
        symbol: meta.symbol,
        clusterId: meta.clusterId,
        sector: meta.sector,
        avgCorrToPortfolio: round(avgCorrToPortfolio, 4),
        annVolTrain: meta.annVolTrain,
      };
    })
    .sort((a, b) => a.avgCorrToPortfolio - b.avgCorrToPortfolio)
    .slice(0, 3);

  return {
    market,
    label: ds.raw.label,
    holdings,
    unknownSymbols,
    distinctClusterCount,
    totalClusters,
    diversificationScore,
    riskLevel,
    avgPairwiseCorr: avgCorr,
    maxPairwiseCorr: maxPair,
    duplicateClusters,
    warnings,
    suggestedAdditions: candidates,
  };
}

export function suggestPortfolio(
  market: MarketKey,
  budgetInput: number,
  numStocksInput = 5,
  strategy: PortfolioStrategy = 'inv_vol',
): SuggestPortfolioResult {
  const ds = getDataset(market);
  const numStocks = Math.round(clamp(numStocksInput, 3, ds.raw.clusters.length));
  const defaultBudget = market === 'sp100' ? 10000 : 50000000;
  const budget = Number.isFinite(budgetInput) && budgetInput > 0 ? budgetInput : defaultBudget;

  // Pool: Medoid representative of each cluster
  const pool = ds.raw.medoidRepresentatives
    .map((sym) => ds.symbolMetaMap.get(sym))
    .filter((m): m is NonNullable<typeof m> => Boolean(m));

  // Greedy max-diversification selection starting from lowest volatility Medoid
  const selected: typeof pool = [];
  const remaining = [...pool];
  remaining.sort((a, b) => a.annVolTrain - b.annVolTrain);
  if (remaining.length > 0) {
    selected.push(remaining.shift()!);
  }

  while (selected.length < numStocks && remaining.length > 0) {
    let bestIdx = 0;
    let bestScore = Number.POSITIVE_INFINITY;
    for (let i = 0; i < remaining.length; i++) {
      const cand = remaining[i];
      const avgCorr =
        selected.reduce((sum, s) => sum + getCorr(ds, cand.symbol, s.symbol), 0) /
        selected.length;
      if (avgCorr < bestScore) {
        bestScore = avgCorr;
        bestIdx = i;
      }
    }
    selected.push(remaining.splice(bestIdx, 1)[0]);
  }

  // Weighting scheme
  const rawWeights = selected.map((m) =>
    strategy === 'equal_weight' ? 1 : 1 / Math.max(m.annVolTrain, 0.05),
  );
  const sumRaw = rawWeights.reduce((a, b) => a + b, 0);

  const allocations = selected.map((m, idx) => {
    const weight = rawWeights[idx] / sumRaw;
    const otherSyms = selected.filter((s) => s.symbol !== m.symbol);
    const avgCorrToRest =
      otherSyms.length > 0
        ? otherSyms.reduce((sum, s) => sum + getCorr(ds, m.symbol, s.symbol), 0) / otherSyms.length
        : 0;
    return {
      symbol: m.symbol,
      clusterId: m.clusterId,
      sector: m.sector,
      weight: round(weight, 4),
      amount: Math.round(budget * weight),
      annVolTrain: m.annVolTrain,
      lastClose: m.lastClose,
      avgCorrToRest: round(avgCorrToRest, 4),
    };
  });

  allocations.sort((a, b) => b.weight - a.weight);

  const { avgCorr } = calcWeightedAvgCorr(
    ds,
    allocations.map((a) => ({ symbol: a.symbol, weight: a.weight })),
  );

  return {
    market,
    label: ds.raw.label,
    currency: ds.raw.currency,
    budget,
    numStocks: allocations.length,
    strategy,
    avgPairwiseCorr: avgCorr ?? 0,
    allocations,
    benchmarkComparison: ds.raw.benchmarks.slice(0, 2).concat(ds.raw.benchmarks.slice(-2)),
  };
}

export function findRelatedStocks(
  market: MarketKey,
  symbolInput: string,
  topInput = 5,
): RelatedStocksResult {
  const ds = getDataset(market);
  const symbol = symbolInput.trim().toUpperCase();
  const target = ds.symbolMetaMap.get(symbol);
  if (!target) {
    throw new Error(`Không tìm thấy mã cổ phiếu "${symbol}" trong bộ dữ liệu ${ds.raw.label}.`);
  }

  const top = Math.round(clamp(topInput, 3, 10));
  const items: RelatedStockItem[] = ds.raw.symbolsMeta
    .filter((m) => m.symbol !== symbol)
    .map((m) => ({
      symbol: m.symbol,
      clusterId: m.clusterId,
      sector: m.sector,
      subSector: m.subSector,
      isMedoid: m.isMedoid,
      corr: round(getCorr(ds, symbol, m.symbol), 4),
      distance: round(getDist(ds, symbol, m.symbol), 4),
      sameCluster: m.clusterId === target.clusterId,
      sameSector: m.sector === target.sector,
      annVolTrain: m.annVolTrain,
    }));

  const mostSimilar = [...items].sort((a, b) => a.distance - b.distance).slice(0, top);
  const leastCorrelated = [...items].sort((a, b) => b.distance - a.distance).slice(0, top);

  return {
    market,
    label: ds.raw.label,
    target,
    top,
    mostSimilar,
    leastCorrelated,
  };
}

function simulateCurve(
  ds: IndexedDataset,
  weightsByIdx: Array<{ idx: number; weight: number }>,
  label: string,
): { curve: number[]; metrics: CurveMetrics } {
  const rows = ds.raw.testReturns;
  const n = rows.length;
  const curve: number[] = [];
  const dailySimpleReturns: number[] = [];

  let equity = 100;
  let peak = 100;
  let maxDd = 0;

  for (let t = 0; t < n; t++) {
    const row = rows[t];
    let simpleRet = 0;
    for (const item of weightsByIdx) {
      const logR = row[item.idx] ?? 0;
      simpleRet += item.weight * (Math.exp(logR) - 1);
    }
    dailySimpleReturns.push(simpleRet);
    equity *= 1 + simpleRet;
    if (equity > peak) peak = equity;
    const dd = peak > 0 ? (equity - peak) / peak : 0;
    if (dd < maxDd) maxDd = dd;
    curve.push(round(equity, 2));
  }

  const cumulativeReturn = equity / 100 - 1;
  const meanDaily =
    dailySimpleReturns.reduce((sum, r) => sum + r, 0) / Math.max(n, 1);
  const variance =
    dailySimpleReturns.reduce((sum, r) => sum + (r - meanDaily) ** 2, 0) /
    Math.max(n - 1, 1);
  const annVol = Math.sqrt(variance) * Math.sqrt(252);
  const annRet = n > 0 ? (equity / 100) ** (252 / n) - 1 : 0;
  const sharpe = annVol > 0 ? (annRet - ds.raw.riskFreeRate) / annVol : 0;

  return {
    curve,
    metrics: {
      label,
      numStocks: weightsByIdx.length,
      cumulativeReturnPct: round(cumulativeReturn * 100, 2),
      annualizedReturnPct: round(annRet * 100, 2),
      annualizedVolPct: round(annVol * 100, 2),
      sharpeRatio: round(sharpe, 3),
      maxDrawdownPct: round(maxDd * 100, 2),
    },
  };
}

export function compareBacktest(
  market: MarketKey,
  inputHoldings: HoldingInput[],
): BacktestResult {
  const ds = getDataset(market);
  const { holdings, unknownSymbols } = normalizeHoldings(ds, inputHoldings);

  if (holdings.length === 0) {
    throw new Error('Không tìm thấy mã cổ phiếu hợp lệ nào để chạy backtest.');
  }

  const userWeights = holdings.map((h) => ({
    idx: ds.symbolIndex.get(h.symbol)!,
    weight: h.weight,
  }));

  // Medoid Inv-Vol weights using training-set volatility (no look-ahead bias)
  const medoidMetas = ds.raw.medoidRepresentatives
    .map((sym) => ds.symbolMetaMap.get(sym))
    .filter((m): m is NonNullable<typeof m> => Boolean(m));
  const invVolRaw = medoidMetas.map((m) => 1 / Math.max(m.annVolTrain, 0.05));
  const invVolSum = invVolRaw.reduce((a, b) => a + b, 0);
  const medoidWeights = medoidMetas.map((m, idx) => ({
    idx: ds.symbolIndex.get(m.symbol)!,
    weight: invVolRaw[idx] / invVolSum,
  }));

  // Market equal-weight
  const nAll = ds.raw.symbols.length;
  const marketWeights = ds.raw.symbols.map((_, idx) => ({
    idx,
    weight: 1 / nAll,
  }));

  const userSim = simulateCurve(ds, userWeights, 'Danh mục của bạn');
  const medoidSim = simulateCurve(ds, medoidWeights, 'Phân cụm Medoid (Inv-Vol)');
  const marketSim = simulateCurve(
    ds,
    marketWeights,
    `Toàn thị trường ${market === 'sp100' ? 'S&P 100' : 'VN100'} (EW)`,
  );

  return {
    market,
    label: ds.raw.label,
    testPeriod: ds.raw.modelMeta.testPeriod,
    testSessions: ds.raw.modelMeta.testSessions,
    riskFreeRate: ds.raw.riskFreeRate,
    holdings,
    unknownSymbols,
    dates: ds.raw.testDates,
    userCurve: userSim.curve,
    medoidInvVolCurve: medoidSim.curve,
    marketEqualWeightCurve: marketSim.curve,
    metrics: {
      user: userSim.metrics,
      medoidInvVol: medoidSim.metrics,
      marketEqualWeight: marketSim.metrics,
    },
    benchmarks: ds.raw.benchmarks,
  };
}
