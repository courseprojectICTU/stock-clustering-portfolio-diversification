import { DISCLAIMER_TEXT, SYSTEM_PROMPT } from '../prompts/systemPrompt';
import type {
  BacktestResult,
  ChatCard,
  ChatHistoryMessage,
  ChatResponse,
  CheckPortfolioResult,
  Env,
  MarketKey,
  RelatedStocksResult,
  SuggestPortfolioResult,
  ToolName,
} from '../types';
import {
  checkPortfolio,
  compareBacktest,
  findRelatedStocks,
  suggestPortfolio,
} from './analytics';
import { getDataset, normalizeMarket } from './dataLoader';
import {
  answerClusterLookup,
  answerConceptQuery,
  answerPairExplanation,
  isConceptQuestion,
} from './knowledgeBase';

interface OpenAiToolCall {
  id: string;
  type: 'function';
  function: {
    name: string;
    arguments: string;
  };
}

interface OpenAiMessage {
  role: 'system' | 'user' | 'assistant' | 'tool';
  content: string | null;
  tool_calls?: OpenAiToolCall[];
  tool_call_id?: string;
}

interface OpenAiResponse {
  choices?: Array<{
    message?: OpenAiMessage;
  }>;
  error?: {
    message?: string;
  };
}

const TOOL_DEFINITIONS = [
  {
    type: 'function',
    function: {
      name: 'check_portfolio',
      description:
        'Kiểm tra mức độ đa dạng hóa, rủi ro trùng cụm và tương quan nội bộ cho danh mục cổ phiếu người dùng đang nắm giữ.',
      parameters: {
        type: 'object',
        properties: {
          market: { type: 'string', enum: ['vn100', 'sp100'] },
          symbols: {
            type: 'array',
            items: { type: 'string' },
            description: 'Danh sách mã cổ phiếu, ví dụ ["SSI", "VCI", "MBB"]',
          },
          weights: {
            type: 'array',
            items: { type: 'number' },
            description: 'Tỷ trọng tương ứng (tùy chọn). Nếu không có sẽ tự chia đều.',
          },
        },
        required: ['symbols'],
      },
    },
  },
  {
    type: 'function',
    function: {
      name: 'suggest_portfolio',
      description:
        'Gợi ý danh mục đầu tư phân tán rủi ro gồm các mã Medoid từ các cụm ít tương quan nhất và phân bổ vốn theo Inverse-Volatility hoặc chia đều.',
      parameters: {
        type: 'object',
        properties: {
          market: { type: 'string', enum: ['vn100', 'sp100'] },
          budget: {
            type: 'number',
            description: 'Số vốn đầu tư (VNĐ với VN100, USD với S&P 100).',
          },
          numStocks: {
            type: 'integer',
            minimum: 3,
            maximum: 10,
            description: 'Số lượng mã cổ phiếu muốn nắm giữ (mặc định 5).',
          },
          strategy: {
            type: 'string',
            enum: ['inv_vol', 'equal_weight'],
            description: 'inv_vol (ưu tiên giảm rủi ro biến động) hoặc equal_weight (chia đều).',
          },
        },
        required: ['budget'],
      },
    },
  },
  {
    type: 'function',
    function: {
      name: 'find_related_stocks',
      description:
        'Tìm các mã cổ phiếu biến động giống nhất (khoảng cách Mantegna nhỏ) và các mã ít tương quan nhất (hữu ích để phòng thủ/giảm rủi ro) so với một mã mục tiêu.',
      parameters: {
        type: 'object',
        properties: {
          market: { type: 'string', enum: ['vn100', 'sp100'] },
          symbol: {
            type: 'string',
            description: 'Mã cổ phiếu cần tra cứu, ví dụ "MBB" hoặc "AAPL".',
          },
          top: {
            type: 'integer',
            minimum: 3,
            maximum: 10,
            description: 'Số lượng mã mỗi nhóm (mặc định 5).',
          },
        },
        required: ['symbol'],
      },
    },
  },
  {
    type: 'function',
    function: {
      name: 'compare_backtest',
      description:
        'So sánh hiệu suất Out-of-Sample (2025-2026) của danh mục người dùng với danh mục Medoid Inv-Vol và toàn thị trường.',
      parameters: {
        type: 'object',
        properties: {
          market: { type: 'string', enum: ['vn100', 'sp100'] },
          symbols: {
            type: 'array',
            items: { type: 'string' },
            description: 'Danh sách mã cổ phiếu muốn backtest.',
          },
          weights: {
            type: 'array',
            items: { type: 'number' },
            description: 'Tỷ trọng tương ứng (tùy chọn).',
          },
        },
        required: ['symbols'],
      },
    },
  },
];

function stripVietnamese(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'D')
    .toLowerCase();
}

function isOutOfScopePredictionQuestion(message: string): boolean {
  const norm = stripVietnamese(message);
  const patterns = [
    /ngay mai.*(tang|giam|len|xuong)/,
    /tuan sau.*(tang|giam|len|xuong)/,
    /thang sau.*(tang|giam|len|xuong)/,
    /du doan gia/,
    /gia muc tieu/,
    /co chac chan lai/,
    /chac chan khong lo/,
    /mua con nao de x2/,
    /phim hang/,
  ];
  return patterns.some((re) => re.test(norm));
}

function extractSymbolsFromText(market: MarketKey, message: string): string[] {
  const ds = getDataset(market);
  const tokens = message.toUpperCase().match(/[A-Z0-9]{2,5}/g) ?? [];
  const found: string[] = [];
  const seen = new Set<string>();
  // Avoid common Vietnamese/English words accidentally matching tickers
  const stopWords = new Set(['USD', 'VND', 'VN', 'MA', 'CO', 'CHO', 'THE', 'AND', 'OR', 'TOP', 'ALL', 'SO', 'VOI', 'NAM', 'TOT', 'CAO', 'HON', 'KHI', 'TU', 'DEN', 'LA', 'IN', 'IT', 'ON', 'AT', 'AI', 'ML', 'K10']);

  for (const tok of tokens) {
    if (stopWords.has(tok) && !new RegExp(`\\b${tok}\\b`).test(message)) {
      continue;
    }
    if (tok === 'MA' && market === 'sp100') {
      // Only treat MA as Mastercard if written uppercase explicitly
      if (!/\bMA\b/.test(message)) continue;
    }
    if (ds.symbolMetaMap.has(tok) && !seen.has(tok)) {
      seen.add(tok);
      found.push(tok);
    }
  }
  return found;
}

function extractBudgetFromText(market: MarketKey, message: string): number {
  const norm = stripVietnamese(message).replace(/,/g, '.');
  const tyMatch = norm.match(/(\d+(?:\.\d+)?)\s*(ty|ti)\b/);
  if (tyMatch) return Number(tyMatch[1]) * 1_000_000_000;

  const trMatch = norm.match(/(\d+(?:\.\d+)?)\s*(trieu|tr|m)\b/);
  if (trMatch) return Number(trMatch[1]) * 1_000_000;

  const kMatch = norm.match(/(\d+(?:\.\d+)?)\s*(k|nghin|ngan)\b/);
  if (kMatch) return Number(kMatch[1]) * 1_000;

  const rawNumMatch = norm.match(/(\d{4,12})/);
  if (rawNumMatch) return Number(rawNumMatch[1]);

  return market === 'sp100' ? 10_000 : 50_000_000;
}

function extractNumStocks(message: string): number {
  const norm = stripVietnamese(message);
  const m = norm.match(/(\d{1,2})\s*(ma|co phieu|stock)/);
  if (m) return Math.min(10, Math.max(3, Number(m[1])));
  return 5;
}

function executeTool(
  name: string,
  args: Record<string, unknown>,
  defaultMarket: MarketKey,
): { intent: ToolName; card: ChatCard; summaryForLlm: string } {
  const market = normalizeMarket((args.market as string | undefined) ?? defaultMarket);

  switch (name) {
    case 'check_portfolio': {
      const symbols = Array.isArray(args.symbols) ? args.symbols.map(String) : [];
      const weights = Array.isArray(args.weights) ? args.weights.map(Number) : undefined;
      const holdings = symbols.map((symbol, idx) => ({
        symbol,
        weight: weights?.[idx],
      }));
      const data = checkPortfolio(market, holdings);
      return {
        intent: 'check_portfolio',
        card: { type: 'portfolio_check', data },
        summaryForLlm: JSON.stringify(data),
      };
    }

    case 'suggest_portfolio': {
      const budget = Number(args.budget ?? (market === 'sp100' ? 10_000 : 50_000_000));
      const numStocks = Number(args.numStocks ?? 5);
      const strategy = args.strategy === 'equal_weight' ? 'equal_weight' : 'inv_vol';
      const data = suggestPortfolio(market, budget, numStocks, strategy);
      return {
        intent: 'suggest_portfolio',
        card: { type: 'portfolio_suggest', data },
        summaryForLlm: JSON.stringify(data),
      };
    }

    case 'find_related_stocks': {
      const symbol = String(args.symbol ?? '');
      const top = Number(args.top ?? 5);
      const data = findRelatedStocks(market, symbol, top);
      return {
        intent: 'find_related_stocks',
        card: { type: 'related_stocks', data },
        summaryForLlm: JSON.stringify(data),
      };
    }

    case 'compare_backtest': {
      const symbols = Array.isArray(args.symbols) ? args.symbols.map(String) : [];
      const weights = Array.isArray(args.weights) ? args.weights.map(Number) : undefined;
      const holdings = symbols.map((symbol, idx) => ({
        symbol,
        weight: weights?.[idx],
      }));
      const data = compareBacktest(market, holdings);
      // Trim raw curves when feeding back to LLM to save tokens
      const compactForLlm = {
        ...data,
        dates: undefined,
        userCurve: undefined,
        medoidInvVolCurve: undefined,
        marketEqualWeightCurve: undefined,
      };
      return {
        intent: 'compare_backtest',
        card: { type: 'backtest_compare', data },
        summaryForLlm: JSON.stringify(compactForLlm),
      };
    }

    default:
      throw new Error(`Tool không được hỗ trợ: ${name}`);
  }
}

function formatFallbackReply(card: ChatCard): string {
  switch (card.type) {
    case 'portfolio_check': {
      const d = card.data as CheckPortfolioResult;
      const lines = [
        `Danh mục ${d.holdings.map((h) => h.symbol).join(', ')} đạt **${d.diversificationScore}/100 điểm đa dạng hóa** (mức rủi ro tập trung: **${d.riskLevel}**).`,
        `Bạn đang phân bổ qua **${d.distinctClusterCount}/${d.totalClusters} cụm** với tương quan trung bình nội bộ ${d.avgPairwiseCorr !== null ? `ρ = ${d.avgPairwiseCorr.toFixed(2)}` : 'chưa đủ dữ liệu (chỉ có 1 mã)'}.`,
      ];
      if (d.duplicateClusters.length > 0) {
        const dc = d.duplicateClusters[0];
        lines.push(
          `Lưu ý: nhóm **${dc.symbols.join(', ')}** nằm chung **Cụm ${dc.clusterId} (${dc.dominantSector})** nên dễ biến động cùng chiều.`,
        );
      }
      if (d.suggestedAdditions.length > 0) {
        lines.push(
          `Gợi ý cân bằng: cân nhắc bổ sung mã đại diện ít tương quan như **${d.suggestedAdditions.map((s) => s.symbol).join(', ')}**.`,
        );
      }
      return lines.join('\n');
    }

    case 'portfolio_suggest': {
      const d = card.data as SuggestPortfolioResult;
      const unit = d.currency === 'USD' ? 'USD' : 'VNĐ';
      const fmtBudget = d.budget.toLocaleString('vi-VN');
      const stratLabel = d.strategy === 'inv_vol' ? 'Inverse-Volatility (ưu tiên mã ít biến động)' : 'chia đều (Equal-Weight)';
      return [
        `Với ngân sách **${fmtBudget} ${unit}**, hệ thống chọn **${d.numStocks} mã Medoid** từ các cụm tách biệt nhất theo chiến lược **${stratLabel}**.`,
        `Các mã được chọn: **${d.allocations.map((a) => `${a.symbol} (${(a.weight * 100).toFixed(1)}%)`).join(', ')}** — tương quan trung bình giữa các mã chỉ **ρ = ${d.avgPairwiseCorr.toFixed(2)}**.`,
        'Xem chi tiết tỷ trọng và biểu đồ phân bổ ở thẻ bên dưới.',
      ].join('\n');
    }

    case 'related_stocks': {
      const d = card.data as RelatedStocksResult;
      return [
        `Mã **${d.target.symbol}** thuộc **Cụm ${d.target.clusterId} (${d.target.sector})**.`,
        `Nhóm biến động giống nhất: **${d.mostSimilar.slice(0, 3).map((x) => `${x.symbol} (ρ=${x.corr.toFixed(2)})`).join(', ')}**.`,
        `Nhóm ít tương quan nhất để giảm rủi ro tập trung: **${d.leastCorrelated.slice(0, 3).map((x) => `${x.symbol} (ρ=${x.corr.toFixed(2)})`).join(', ')}**.`,
      ].join('\n');
    }

    case 'backtest_compare': {
      const d = card.data as BacktestResult;
      const u = d.metrics.user;
      const m = d.metrics.medoidInvVol;
      return [
        `Kết quả kiểm thử Out-of-Sample (${d.testPeriod}): danh mục của bạn đạt **${u.cumulativeReturnPct > 0 ? '+' : ''}${u.cumulativeReturnPct}%** (Sharpe **${u.sharpeRatio}**, Max Drawdown **${u.maxDrawdownPct}%**).`,
        `Để so sánh, danh mục **Phân cụm Medoid (Inv-Vol)** đạt **${m.cumulativeReturnPct > 0 ? '+' : ''}${m.cumulativeReturnPct}%** (Sharpe **${m.sharpeRatio}**, Max Drawdown **${m.maxDrawdownPct}%**).`,
        'Biểu đồ đường và bảng so sánh chi tiết hiển thị ở thẻ bên dưới.',
      ].join('\n');
    }
  }
}

function runRuleBasedFallback(
  market: MarketKey,
  message: string,
  reason?: string,
  modelLabel = 'rule-based',
): ChatResponse {
  if (isOutOfScopePredictionQuestion(message)) {
    return {
      reply:
        'Mình không thể dự đoán giá tương lai hay cam kết lợi nhuận. Mình chỉ hỗ trợ phân tích cấu trúc tương quan, phát hiện rủi ro trùng cụm và gợi ý đa dạng hóa danh mục dựa trên dữ liệu lịch sử (2022–2026).',
      intent: 'guardrail',
      usedLlm: false,
      model: modelLabel,
      fallbackReason: reason,
      cards: [],
      disclaimer: DISCLAIMER_TEXT,
    };
  }

  const norm = stripVietnamese(message);
  const ds = getDataset(market);
  const symbols = extractSymbolsFromText(market, message);
  const askingConcept = isConceptQuestion(norm);

  try {
    // 0a. Cluster lookup: "Cụm 6 gồm những mã nào?"
    const clusterMatch = norm.match(/\bcum\s*(\d{1,2})\b/);
    if (clusterMatch && /(gom|nhung ma|ma nao|la gi|nganh gi|medoid|danh sach)/.test(norm)) {
      const cid = Number(clusterMatch[1]);
      const text = answerClusterLookup(ds, cid);
      if (text) {
        return {
          reply: text,
          intent: 'general',
          usedLlm: false,
          model: modelLabel,
          fallbackReason: reason,
          cards: [],
          disclaimer: DISCLAIMER_TEXT,
        };
      }
    }

    // 0b. Pair explanation: "Vì sao SSI và VCI hay giảm cùng nhau?"
    if (
      askingConcept &&
      symbols.length >= 2 &&
      /(giam cung|tang cung|cung nhau|cung nhip|di cung|tuong quan|trung cum)/.test(norm)
    ) {
      const explain = answerPairExplanation(ds, symbols[0], symbols[1]);
      const exec = executeTool('check_portfolio', { market, symbols }, market);
      return {
        reply: explain || formatFallbackReply(exec.card),
        intent: exec.intent,
        usedLlm: false,
        model: modelLabel,
        fallbackReason: reason,
        cards: [exec.card],
        disclaimer: DISCLAIMER_TEXT,
      };
    }

    // 0c. Concept / Glossary Q&A (checked BEFORE suggest/check regex so words like "Volatility" never trigger "ty")
    const hasActionIntent =
      /\b(goi y|chia tien|chia von|phan bo|ngan sach|trieu|ty|ti|usd|vnd|xay dung danh muc|dau tu bao nhieu|so sanh|backtest|tim ma|tim cac ma|kiem tra|check)\b/.test(
        norm,
      );
    const conceptAnswer = answerConceptQuery(ds, norm);
    if (conceptAnswer && (askingConcept || (!hasActionIntent && symbols.length === 0))) {
      return {
        reply: conceptAnswer,
        intent: 'general',
        usedLlm: false,
        model: modelLabel,
        fallbackReason: reason,
        cards: [],
        disclaimer: DISCLAIMER_TEXT,
      };
    }

    // 1. Backtest intent
    if (
      symbols.length >= 1 &&
      /\b(so sanh|backtest|hieu suat|test|2025|2026|loi suat|sharpe|drawdown)\b/.test(norm)
    ) {
      const exec = executeTool('compare_backtest', { market, symbols }, market);
      return {
        reply: formatFallbackReply(exec.card),
        intent: exec.intent,
        usedLlm: false,
        model: modelLabel,
        fallbackReason: reason,
        cards: [exec.card],
        disclaimer: DISCLAIMER_TEXT,
      };
    }

    // 2. Related / opposite stock intent
    if (
      symbols.length >= 1 &&
      /\b(khac nhip|it tuong quan|nguoc|phong thu|giong|sinh doi|thay the|doi lap|tuong dong|lien quan)\b/.test(norm)
    ) {
      const exec = executeTool(
        'find_related_stocks',
        { market, symbol: symbols[0], top: 5 },
        market,
      );
      return {
        reply: formatFallbackReply(exec.card),
        intent: exec.intent,
        usedLlm: false,
        model: modelLabel,
        fallbackReason: reason,
        cards: [exec.card],
        disclaimer: DISCLAIMER_TEXT,
      };
    }

    // 3. Suggest portfolio intent (strict word boundaries to avoid matching "volatility" -> "ty"!)
    if (
      !askingConcept &&
      /\b(goi y|chia tien|chia von|phan bo|ngan sach|trieu|ty|ti|usd|vnd|xay dung danh muc|dau tu bao nhieu)\b/.test(norm)
    ) {
      const budget = extractBudgetFromText(market, message);
      const numStocks = extractNumStocks(message);
      const strategy = /\b(chia deu|equal)\b/.test(norm) ? 'equal_weight' : 'inv_vol';
      const exec = executeTool(
        'suggest_portfolio',
        { market, budget, numStocks, strategy },
        market,
      );
      return {
        reply: formatFallbackReply(exec.card),
        intent: exec.intent,
        usedLlm: false,
        model: modelLabel,
        fallbackReason: reason,
        cards: [exec.card],
        disclaimer: DISCLAIMER_TEXT,
      };
    }

    // 4. Portfolio check if tickers are mentioned
    if (symbols.length >= 1) {
      const exec = executeTool('check_portfolio', { market, symbols }, market);
      return {
        reply: formatFallbackReply(exec.card),
        intent: exec.intent,
        usedLlm: false,
        model: modelLabel,
        fallbackReason: reason,
        cards: [exec.card],
        disclaimer: DISCLAIMER_TEXT,
      };
    }
  } catch (err) {
    return {
      reply:
        err instanceof Error
          ? `Không thể phân tích yêu cầu: ${err.message}`
          : 'Không thể phân tích yêu cầu với dữ liệu hiện tại.',
      intent: 'general',
      usedLlm: false,
      model: modelLabel,
      fallbackReason: reason,
      cards: [],
      disclaimer: DISCLAIMER_TEXT,
    };
  }

  const exampleTickers = market === 'sp100' ? 'AAPL, MSFT, NVDA' : 'SSI, VCI, MBB';
  const exampleBudget = market === 'sp100' ? '10000 USD' : '50 triệu';
  return {
    reply: [
      `Mình là **Chatbot Trợ lý Đầu tư Giảm Rủi ro Tài chính** (${market === 'sp100' ? 'S&P 100' : 'VN100'}). Bạn có thể hỏi mình theo 4 hướng:`,
      `- Kiểm tra trùng cụm: *"Check rủi ro danh mục ${exampleTickers}"*`,
      `- Gợi ý chia vốn an toàn hơn: *"Tôi có ${exampleBudget}, gợi ý chia vào 5 mã ít tương quan"*`,
      `- Tìm mã phòng thủ/tương đồng: *"Tìm mã đi khác nhịp với ${market === 'sp100' ? 'AAPL' : 'MBB'}"*`,
      `- So sánh quá khứ: *"So sánh ${exampleTickers} với Medoid Inv-Vol giai đoạn 2025-2026"*`,
    ].join('\n'),
    intent: 'general',
    usedLlm: false,
    model: modelLabel,
    fallbackReason: reason,
    cards: [],
    disclaimer: DISCLAIMER_TEXT,
  };
}

async function callVaiChatCompletions(
  env: Env,
  messages: OpenAiMessage[],
  includeTools: boolean,
): Promise<OpenAiResponse> {
  const baseUrl = env.VAI_BASE_URL.replace(/\/+$/, '');
  const endpoint = `${baseUrl}/chat/completions`;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 25_000);

  try {
    const body: Record<string, unknown> = {
      model: env.VAI_MODEL || 'VAI-1.3',
      messages,
      temperature: 0.2,
    };
    if (includeTools) {
      body.tools = TOOL_DEFINITIONS;
      body.tool_choice = 'auto';
    }

    const res = await fetch(endpoint, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${env.VAI_API_KEY}`,
      },
      body: JSON.stringify(body),
      signal: controller.signal,
    });

    const text = await res.text();
    let json: OpenAiResponse;
    try {
      json = JSON.parse(text) as OpenAiResponse;
    } catch {
      throw new Error(`VAI API trả về dữ liệu không phải JSON (HTTP ${res.status})`);
    }

    if (!res.ok) {
      throw new Error(
        json.error?.message || `VAI API lỗi HTTP ${res.status}`,
      );
    }
    return json;
  } finally {
    clearTimeout(timeout);
  }
}

export async function handleChat(
  env: Env,
  market: MarketKey,
  message: string,
  history: ChatHistoryMessage[] = [],
): Promise<ChatResponse> {
  const trimmed = message.trim();
  if (!trimmed) {
    throw new Error('Nội dung tin nhắn không được để trống.');
  }

  // Fast guardrail check before hitting external API
  if (isOutOfScopePredictionQuestion(trimmed)) {
    return runRuleBasedFallback(market, trimmed, undefined, env.VAI_MODEL || 'guardrail');
  }

  const key = (env.VAI_API_KEY || '').trim();
  const isPlaceholderKey = !key || /^your_.*_here$/i.test(key);
  if (isPlaceholderKey) {
    return runRuleBasedFallback(
      market,
      trimmed,
      'Chưa cấu hình VAI_API_KEY thật — đang chạy chế độ phân tích dự phòng.',
      'rule-based',
    );
  }

  const ds = getDataset(market);
  const marketContext = `Thị trường đang chọn: ${ds.raw.label} (market="${market}", currency="${ds.raw.currency}", số mã=${ds.raw.symbols.length}, K*=${ds.raw.modelMeta.kOptimal}, linkage=${ds.raw.modelMeta.linkage}).`;

  const sanitizedHistory: OpenAiMessage[] = history
    .slice(-6)
    .filter((h) => h.role === 'user' || h.role === 'assistant')
    .map((h) => ({ role: h.role, content: String(h.content).slice(0, 1500) }));

  const messages: OpenAiMessage[] = [
    { role: 'system', content: `${SYSTEM_PROMPT}\n\n${marketContext}` },
    ...sanitizedHistory,
    { role: 'user', content: trimmed },
  ];

  try {
    const firstResp = await callVaiChatCompletions(env, messages, true);
    const assistantMsg = firstResp.choices?.[0]?.message;

    if (!assistantMsg) {
      return runRuleBasedFallback(market, trimmed, 'Phản hồi VAI-1.3 rỗng.');
    }

    const toolCalls = assistantMsg.tool_calls ?? [];
    if (toolCalls.length === 0) {
      const content = assistantMsg.content?.trim();
      if (!content) {
        return runRuleBasedFallback(market, trimmed, 'VAI-1.3 không trả về nội dung.');
      }
      return {
        reply: content,
        intent: 'general',
        usedLlm: true,
        model: env.VAI_MODEL || 'VAI-1.3',
        cards: [],
        disclaimer: DISCLAIMER_TEXT,
      };
    }

    const cards: ChatCard[] = [];
    let primaryIntent: ToolName | 'general' = 'general';
    const followUpMessages: OpenAiMessage[] = [
      ...messages,
      {
        role: 'assistant',
        content: assistantMsg.content ?? null,
        tool_calls: toolCalls,
      },
    ];

    for (const tc of toolCalls.slice(0, 3)) {
      let parsedArgs: Record<string, unknown> = {};
      try {
        parsedArgs = JSON.parse(tc.function.arguments || '{}') as Record<string, unknown>;
      } catch {
        parsedArgs = {};
      }

      try {
        const exec = executeTool(tc.function.name, parsedArgs, market);
        if (primaryIntent === 'general') primaryIntent = exec.intent;
        cards.push(exec.card);
        followUpMessages.push({
          role: 'tool',
          tool_call_id: tc.id,
          content: exec.summaryForLlm,
        });
      } catch (toolErr) {
        followUpMessages.push({
          role: 'tool',
          tool_call_id: tc.id,
          content: JSON.stringify({
            error: toolErr instanceof Error ? toolErr.message : 'Lỗi thực thi công cụ',
          }),
        });
      }
    }

    const secondResp = await callVaiChatCompletions(env, followUpMessages, false);
    const finalText = secondResp.choices?.[0]?.message?.content?.trim();

    return {
      reply:
        finalText ||
        (cards.length > 0
          ? formatFallbackReply(cards[0])
          : 'Đã hoàn tất phân tích dữ liệu, xem chi tiết ở thẻ bên dưới.'),
      intent: primaryIntent,
      usedLlm: Boolean(finalText),
      model: env.VAI_MODEL || 'VAI-1.3',
      cards,
      disclaimer: DISCLAIMER_TEXT,
    };
  } catch (err) {
    const reason = err instanceof Error ? err.message : 'Lỗi kết nối VAI-1.3';
    return runRuleBasedFallback(market, trimmed, reason);
  }
}
