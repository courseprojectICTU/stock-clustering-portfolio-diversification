export type MarketKey = 'vn100' | 'sp100';

export type PortfolioStrategy = 'inv_vol' | 'equal_weight';

export type ToolName =
  | 'check_portfolio'
  | 'suggest_portfolio'
  | 'find_related_stocks'
  | 'compare_backtest';

export interface Env {
  ASSETS: Fetcher;
  VAI_BASE_URL: string;
  VAI_MODEL: string;
  VAI_API_KEY?: string;
}

export interface SymbolMeta {
  symbol: string;
  clusterId: number;
  sector: string;
  subSector: string;
  group: string;
  isMedoid: boolean;
  isMaxSharpe: boolean;
  avgCorrToCluster: number;
  annReturnTrain: number;
  annVolTrain: number;
  sharpeTrain: number;
  lastClose: number;
}

export interface ClusterInfo {
  clusterId: number;
  size: number;
  medoid: string;
  dominantSector: string;
  purity: number;
  symbols: string[];
}

export interface BenchmarkMetric {
  strategy: string;
  numStocks: number;
  cumulativeReturnPct: number;
  annualizedReturnPct: number;
  annualizedVolPct: number;
  sharpeRatio: number;
  maxDrawdownPct: number;
}

export interface DatasetModelMeta {
  linkage: string;
  kOptimal: number;
  silhouette: number;
  rhoIntra: number;
  rhoInter: number;
  deltaCorr: number;
  meanInterPhaseAri: number;
  overallPurity: number;
  trainPeriod: string;
  testPeriod: string;
  trainSessions: number;
  testSessions: number;
}

export interface DatasetBundle {
  market: MarketKey;
  label: string;
  currency: string;
  riskFreeRate: number;
  modelMeta: DatasetModelMeta;
  symbols: string[];
  symbolsMeta: SymbolMeta[];
  clusters: ClusterInfo[];
  medoidRepresentatives: string[];
  benchmarks: BenchmarkMetric[];
  corrMatrix: number[][];
  distMatrix: number[][];
  testDates: string[];
  testReturns: number[][];
}

export interface HoldingInput {
  symbol: string;
  weight?: number;
}

export interface NormalizedHolding {
  symbol: string;
  weight: number;
  clusterId: number;
  sector: string;
  isMedoid: boolean;
  annVolTrain: number;
}

export interface DuplicateClusterWarning {
  clusterId: number;
  dominantSector: string;
  symbols: string[];
  totalWeight: number;
}

export interface CheckPortfolioResult {
  market: MarketKey;
  label: string;
  holdings: NormalizedHolding[];
  unknownSymbols: string[];
  distinctClusterCount: number;
  totalClusters: number;
  diversificationScore: number;
  riskLevel: 'Thấp' | 'Trung bình' | 'Cao';
  avgPairwiseCorr: number | null;
  maxPairwiseCorr: { pair: [string, string]; corr: number } | null;
  duplicateClusters: DuplicateClusterWarning[];
  warnings: string[];
  suggestedAdditions: Array<{
    symbol: string;
    clusterId: number;
    sector: string;
    avgCorrToPortfolio: number;
    annVolTrain: number;
  }>;
}

export interface SuggestPortfolioResult {
  market: MarketKey;
  label: string;
  currency: string;
  budget: number;
  numStocks: number;
  strategy: PortfolioStrategy;
  avgPairwiseCorr: number;
  allocations: Array<{
    symbol: string;
    clusterId: number;
    sector: string;
    weight: number;
    amount: number;
    annVolTrain: number;
    lastClose: number;
    avgCorrToRest: number;
  }>;
  benchmarkComparison: BenchmarkMetric[];
}

export interface RelatedStockItem {
  symbol: string;
  clusterId: number;
  sector: string;
  subSector: string;
  isMedoid: boolean;
  corr: number;
  distance: number;
  sameCluster: boolean;
  sameSector: boolean;
  annVolTrain: number;
}

export interface RelatedStocksResult {
  market: MarketKey;
  label: string;
  target: SymbolMeta;
  top: number;
  mostSimilar: RelatedStockItem[];
  leastCorrelated: RelatedStockItem[];
}

export interface CurveMetrics {
  label: string;
  numStocks: number;
  cumulativeReturnPct: number;
  annualizedReturnPct: number;
  annualizedVolPct: number;
  sharpeRatio: number;
  maxDrawdownPct: number;
}

export interface BacktestResult {
  market: MarketKey;
  label: string;
  testPeriod: string;
  testSessions: number;
  riskFreeRate: number;
  holdings: NormalizedHolding[];
  unknownSymbols: string[];
  dates: string[];
  userCurve: number[];
  medoidInvVolCurve: number[];
  marketEqualWeightCurve: number[];
  metrics: {
    user: CurveMetrics;
    medoidInvVol: CurveMetrics;
    marketEqualWeight: CurveMetrics;
  };
  benchmarks: BenchmarkMetric[];
}

export interface ChatHistoryMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface ChatCard {
  type: 'portfolio_check' | 'portfolio_suggest' | 'related_stocks' | 'backtest_compare';
  data:
    | CheckPortfolioResult
    | SuggestPortfolioResult
    | RelatedStocksResult
    | BacktestResult;
}

export interface ChatResponse {
  reply: string;
  intent: ToolName | 'general' | 'guardrail';
  usedLlm: boolean;
  model: string;
  fallbackReason?: string;
  cards: ChatCard[];
  disclaimer: string;
}
