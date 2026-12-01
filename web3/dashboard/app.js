const $ = (id) => document.getElementById(id);
const esc = (value) => String(value ?? "—").replace(/[&<>"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[c]));
const num = (value, digits = 2) => value === null || value === undefined || Number.isNaN(Number(value))
  ? "—" : Number(value).toLocaleString(undefined, { maximumFractionDigits: digits });
const pct = (value) => value === null || value === undefined ? "—" : `${Number(value).toFixed(2)}%`;
const usd = (value) => value === null || value === undefined ? "—" : `$${Number(value).toFixed(3)}`;

async function getJson(path) {
  try {
    const response = await fetch(`${path}?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) return null;
    return await response.json();
  } catch {
    return null;
  }
}

async function refresh() {
  const [summary, arb, trending] = await Promise.all([
    getJson("data/monitor_summary.json"),
    getJson("data/latest_arb.json"),
    getJson("data/trending.json"),
  ]);

  if (summary) {
    $("snapshots").textContent = num(summary.snapshots, 0);
    $("profitable").textContent = num(summary.profitable, 0);
    $("bestNet").textContent = usd(summary.best_net_usd);
    $("latestNet").textContent = usd(summary.latest_net_usd);
    $("updated").textContent = summary.ts ? `updated ${summary.ts}` : "waiting for data";
  }

  if (arb) {
    $("arbTime").textContent = arb.ts || "—";
    $("arbPair").textContent = arb.best_pair ? `Best venue pair: ${arb.best_pair}` : "No pool pair available.";
    const body = $("poolTable").querySelector("tbody");
    body.innerHTML = Object.entries(arb.pools || {}).map(([name, pool]) => `
      <tr><td>${esc(name)}</td><td class="mono">${esc(pool.pair)}</td>
      <td>${num(pool.reserve0)}</td><td>${num(pool.reserve1)}</td>
      <td>${pct((pool.fee_bps || 0) / 100)}</td></tr>`).join("");
    const best = arb.best;
    $("arbBest").textContent = best
      ? `Best net: ${usd(best.net_profit_usd)} on ${num(best.amount_in, 4)} WBNB · gas ${usd(arb.gas_usd)} · buy ${best.buy_pool}, sell ${best.sell_pool}`
      : "No arbitrage opportunity in this snapshot.";
  }

  if (trending) {
    $("trendTime").textContent = trending.ts || "—";
    const body = $("trendTable").querySelector("tbody");
    const rows = (trending.results || []).map((item) => {
      const metrics = item.metrics || {};
      const security = item.security_ok
        ? "safe"
        : (item.security_reasons || []).join(", ") || "rejected";
      return `<tr>
        <td><strong>${esc(item.name)}</strong><br><span class="mono muted">${esc(item.base_address)}</span></td>
        <td>$${num(item.liquidity_usd, 0)}</td>
        <td>$${num(item.volume_h24, 0)}</td>
        <td class="${Number(item.change_h6) < 0 ? "neg" : "pos"}">${pct(item.change_h6)}</td>
        <td class="${item.security_ok ? "pos" : "neg"}">${esc(security)}</td>
        <td>${num(metrics.trades, 0)}</td>
        <td class="${Number(metrics.return_pct) < 0 ? "neg" : "pos"}">${pct(metrics.return_pct)}</td>
        <td>${num(metrics.profit_factor, 2)}</td>
        <td>${pct(metrics.max_drawdown_pct)}</td>
        <td class="${item.passed ? "pass" : "muted"}">${item.passed ? "paper pass" : (item.error ? "error" : "not passed")}</td>
      </tr>`;
    });
    body.innerHTML = rows.join("") || `<tr><td colspan="10" class="muted">No scan data yet.</td></tr>`;
  }
}

refresh();
setInterval(refresh, 60_000);
