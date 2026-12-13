/**
 * Merge live quotes onto tracked holdings.
 *
 * The trending payload only covers a fixed symbol list. Holdings outside that
 * list keep whatever price they already have until a direct quote replaces it.
 * A missing quote must not be rendered as $0.
 */

export interface QuoteFields {
  symbol?: string;
  current_price?: string | number | null;
  change_percent_24h?: string | number | null;
  error?: string;
}

export interface QuotedHolding {
  symbol: string;
  current_price?: string;
  change_percent_24h?: string;
}

export function quoteSymbol(symbol: string): string {
  return symbol.trim().toUpperCase();
}

export function hasLivePrice(price: string | number | null | undefined): boolean {
  return price !== undefined && price !== null && String(price).trim() !== '';
}

function changeText(value: string | number | null | undefined): string | undefined {
  if (value === undefined || value === null) return undefined;
  const text = String(value).trim();
  return text === '' ? undefined : text;
}

export function applyTrendingQuotes<T extends QuotedHolding>(
  tracked: T[],
  trending: QuoteFields[],
): { updated: T[]; missing: T[] } {
  const bySymbol = new Map<string, QuoteFields>();
  for (const row of trending) {
    const symbol = quoteSymbol(row.symbol || '');
    if (symbol && !bySymbol.has(symbol)) bySymbol.set(symbol, row);
  }

  const updated: T[] = [];
  const missing: T[] = [];
  for (const item of tracked) {
    const quote = bySymbol.get(quoteSymbol(item.symbol));
    if (quote && hasLivePrice(quote.current_price)) {
      const change = changeText(quote.change_percent_24h);
      updated.push({
        ...item,
        current_price: String(quote.current_price).trim(),
        change_percent_24h: change ?? item.change_percent_24h,
      });
    } else {
      missing.push(item);
      updated.push(item);
    }
  }
  return { updated, missing };
}

export function applyDirectQuote<T extends QuotedHolding>(
  item: T,
  quote: QuoteFields | null | undefined,
): T {
  if (!quote || quote.error || !hasLivePrice(quote.current_price)) return item;
  const change = changeText(quote.change_percent_24h);
  return {
    ...item,
    current_price: String(quote.current_price).trim(),
    change_percent_24h: change ?? item.change_percent_24h,
  };
}

export function preserveQuotes<T extends QuotedHolding>(incoming: T[], previous: T[]): T[] {
  const prev = new Map(previous.map((item) => [quoteSymbol(item.symbol), item]));
  return incoming.map((item) => {
    const old = prev.get(quoteSymbol(item.symbol));
    if (!old) return item;
    return {
      ...item,
      current_price: hasLivePrice(item.current_price) ? item.current_price : old.current_price,
      change_percent_24h: changeText(item.change_percent_24h) ?? old.change_percent_24h,
    };
  });
}

export function replaceWithQuotes<T extends QuotedHolding>(current: T[], priced: T[]): T[] {
  const bySymbol = new Map(priced.map((item) => [quoteSymbol(item.symbol), item]));
  return current.map((item) => bySymbol.get(quoteSymbol(item.symbol)) ?? item);
}

export async function mapPool<T, R>(
  items: T[],
  limit: number,
  worker: (item: T) => Promise<R>,
): Promise<R[]> {
  const results = new Array<R>(items.length);
  let next = 0;
  const run = async () => {
    while (next < items.length) {
      const index = next;
      next += 1;
      results[index] = await worker(items[index]);
    }
  };
  const workers = Math.max(1, Math.min(limit, items.length));
  if (items.length === 0) return results;
  await Promise.all(Array.from({ length: workers }, () => run()));
  return results;
}
