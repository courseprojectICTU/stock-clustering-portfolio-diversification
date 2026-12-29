import sp100Raw from '../data/sp100.json';
import vn100Raw from '../data/vn100.json';
import type { ClusterInfo, DatasetBundle, MarketKey, SymbolMeta } from '../types';

export interface IndexedDataset {
  raw: DatasetBundle;
  symbolIndex: Map<string, number>;
  symbolMetaMap: Map<string, SymbolMeta>;
  clusterMap: Map<number, ClusterInfo>;
}

const vn100Bundle = vn100Raw as DatasetBundle;
const sp100Bundle = sp100Raw as DatasetBundle;

const cache = new Map<MarketKey, IndexedDataset>();

export function normalizeMarket(value?: string | null): MarketKey {
  if (!value) return 'vn100';
  const cleaned = value.trim().toLowerCase();
  if (cleaned === 'sp100' || cleaned === 's&p100' || cleaned === 's&p 100' || cleaned === 'us') {
    return 'sp100';
  }
  return 'vn100';
}

export function getDataset(market: MarketKey = 'vn100'): IndexedDataset {
  const existing = cache.get(market);
  if (existing) return existing;

  const raw = market === 'sp100' ? sp100Bundle : vn100Bundle;
  const symbolIndex = new Map<string, number>();
  raw.symbols.forEach((sym, idx) => symbolIndex.set(sym.toUpperCase(), idx));

  const symbolMetaMap = new Map<string, SymbolMeta>();
  raw.symbolsMeta.forEach((meta) => symbolMetaMap.set(meta.symbol.toUpperCase(), meta));

  const clusterMap = new Map<number, ClusterInfo>();
  raw.clusters.forEach((cl) => clusterMap.set(cl.clusterId, cl));

  const indexed: IndexedDataset = {
    raw,
    symbolIndex,
    symbolMetaMap,
    clusterMap,
  };
  cache.set(market, indexed);
  return indexed;
}

export function getAllMarketKeys(): MarketKey[] {
  return ['vn100', 'sp100'];
}
