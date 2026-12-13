import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import {
  applyDirectQuote,
  applyTrendingQuotes,
  preserveQuotes,
  replaceWithQuotes,
} from './trackedQuotes.ts';

describe('tracked quote merge', () => {
  it('prices holdings that are on the trending list and leaves the rest', () => {
    const tracked = [
      { symbol: 'aapl', name: 'Apple' },
      { symbol: 'BRK.B', name: 'Berkshire' },
    ];
    const { updated, missing } = applyTrendingQuotes(tracked, [
      { symbol: 'AAPL', current_price: '190.5', change_percent_24h: '0' },
    ]);
    assert.equal(updated[0].current_price, '190.5');
    assert.equal(updated[0].change_percent_24h, '0');
    assert.equal(updated[1].current_price, undefined);
    assert.deepEqual(missing.map((item) => item.symbol), ['BRK.B']);
  });

  it('keeps a previous price when a direct quote fails', () => {
    const held = { symbol: 'BRK.B', current_price: '410', change_percent_24h: '-1.2' };
    assert.equal(applyDirectQuote(held, { error: 'Unable to fetch price data' }).current_price, '410');
    assert.equal(applyDirectQuote(held, null).current_price, '410');
    const next = applyDirectQuote(held, { current_price: '412.25', change_percent_24h: '0.5' });
    assert.equal(next.current_price, '412.25');
    assert.equal(next.change_percent_24h, '0.5');
  });

  it('does not let a later account reload wipe a quote, including a real zero', () => {
    const kept = preserveQuotes(
      [{ symbol: 'BRK.B', name: 'Berkshire' }],
      [{ symbol: 'brk.b', current_price: '410', change_percent_24h: '0' }],
    );
    assert.equal(kept[0].current_price, '410');
    assert.equal(kept[0].change_percent_24h, '0');
  });

  it('overlays fresh quotes onto the holdings the screen still shows', () => {
    const shown = replaceWithQuotes(
      [
        { symbol: 'AAPL', current_price: '1' },
        { symbol: 'BRK.B' },
      ],
      [{ symbol: 'BRK.B', current_price: '410', change_percent_24h: '0.1' }],
    );
    assert.equal(shown[0].current_price, '1');
    assert.equal(shown[1].current_price, '410');
  });
});
