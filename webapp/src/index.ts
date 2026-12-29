import { Hono } from 'hono';
import { cors } from 'hono/cors';
import {
  checkPortfolio,
  compareBacktest,
  findRelatedStocks,
  suggestPortfolio,
} from './services/analytics';
import { getAllMarketKeys, getDataset, normalizeMarket } from './services/dataLoader';
import { handleChat } from './services/vaiClient';
import type { ChatHistoryMessage, Env, HoldingInput, PortfolioStrategy } from './types';

const app = new Hono<{ Bindings: Env }>();

// Allow CORS for local dev or external frontend testing
app.use('/api/*', cors());

app.get('/api/health', (c) => {
  const key = (c.env.VAI_API_KEY || '').trim();
  const llmConfigured = Boolean(key) && !/^your_.*_here$/i.test(key);
  return c.json({
    ok: true,
    service: 'stock-risk-assistant-backend',
    markets: getAllMarketKeys(),
    model: c.env.VAI_MODEL || 'VAI-1.3',
    llmConfigured,
  });
});

app.get('/api/meta', (c) => {
  const market = normalizeMarket(c.req.query('market'));
  const ds = getDataset(market);
  return c.json({
    market: ds.raw.market,
    label: ds.raw.label,
    currency: ds.raw.currency,
    riskFreeRate: ds.raw.riskFreeRate,
    modelMeta: ds.raw.modelMeta,
    symbolCount: ds.raw.symbols.length,
    medoidRepresentatives: ds.raw.medoidRepresentatives,
    symbols: ds.raw.symbolsMeta,
    clusters: ds.raw.clusters,
    benchmarks: ds.raw.benchmarks,
  });
});

app.post('/api/check-portfolio', async (c) => {
  try {
    const body = (await c.req.json()) as {
      market?: string;
      holdings?: HoldingInput[];
      symbols?: string[];
    };
    const market = normalizeMarket(body.market);
    const holdings: HoldingInput[] = Array.isArray(body.holdings)
      ? body.holdings
      : Array.isArray(body.symbols)
        ? body.symbols.map((symbol) => ({ symbol }))
        : [];
    const result = checkPortfolio(market, holdings);
    return c.json(result);
  } catch (err) {
    return c.json(
      { error: err instanceof Error ? err.message : 'Yêu cầu không hợp lệ.' },
      400,
    );
  }
});

app.post('/api/suggest-portfolio', async (c) => {
  try {
    const body = (await c.req.json()) as {
      market?: string;
      budget?: number;
      numStocks?: number;
      strategy?: PortfolioStrategy;
    };
    const market = normalizeMarket(body.market);
    const budget = Number(body.budget ?? (market === 'sp100' ? 10_000 : 50_000_000));
    const numStocks = Number(body.numStocks ?? 5);
    const strategy: PortfolioStrategy =
      body.strategy === 'equal_weight' ? 'equal_weight' : 'inv_vol';
    const result = suggestPortfolio(market, budget, numStocks, strategy);
    return c.json(result);
  } catch (err) {
    return c.json(
      { error: err instanceof Error ? err.message : 'Yêu cầu không hợp lệ.' },
      400,
    );
  }
});

app.get('/api/related-stocks', (c) => {
  try {
    const market = normalizeMarket(c.req.query('market'));
    const symbol = c.req.query('symbol') ?? '';
    if (!symbol.trim()) {
      return c.json({ error: 'Thiếu tham số symbol.' }, 400);
    }
    const top = Number(c.req.query('top') ?? 5);
    const result = findRelatedStocks(market, symbol, Number.isFinite(top) ? top : 5);
    return c.json(result);
  } catch (err) {
    return c.json(
      { error: err instanceof Error ? err.message : 'Không tìm thấy mã cổ phiếu.' },
      404,
    );
  }
});

app.post('/api/backtest', async (c) => {
  try {
    const body = (await c.req.json()) as {
      market?: string;
      holdings?: HoldingInput[];
      symbols?: string[];
    };
    const market = normalizeMarket(body.market);
    const holdings: HoldingInput[] = Array.isArray(body.holdings)
      ? body.holdings
      : Array.isArray(body.symbols)
        ? body.symbols.map((symbol) => ({ symbol }))
        : [];
    const result = compareBacktest(market, holdings);
    return c.json(result);
  } catch (err) {
    return c.json(
      { error: err instanceof Error ? err.message : 'Yêu cầu backtest không hợp lệ.' },
      400,
    );
  }
});

app.post('/api/chat', async (c) => {
  try {
    const body = (await c.req.json()) as {
      market?: string;
      message?: string;
      history?: ChatHistoryMessage[];
    };
    const market = normalizeMarket(body.market);
    const message = String(body.message ?? '');
    const history = Array.isArray(body.history) ? body.history : [];
    const result = await handleChat(c.env, market, message, history);
    return c.json(result);
  } catch (err) {
    return c.json(
      { error: err instanceof Error ? err.message : 'Lỗi xử lý hội thoại.' },
      400,
    );
  }
});

// Fallback non-API routes to static assets (frontend)
app.all('*', async (c) => {
  if (c.env.ASSETS) {
    return c.env.ASSETS.fetch(c.req.raw);
  }
  return c.json({ ok: true, message: 'Backend API is running. Use /api/health.' });
});

export default app;
