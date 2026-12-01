<script setup>
import { computed } from 'vue'
import { formatMoney, formatRatio } from '../utils/format'

const props = defineProps({
  highlight: { type: Object, default: null },
  ratios: { type: Array, default: () => [] },
  /** 手機：財務現況緊湊摘要（10 欄） */
  compact: { type: Boolean, default: false },
})

const latestRatio = computed(() => props.ratios?.[0] || null)

function fmtYoy(v) {
  if (v == null || Number.isNaN(Number(v))) return '—'
  return formatRatio('revenue_yoy', v)
}

function fmtPe(v) {
  if (v == null || Number.isNaN(Number(v))) return '—'
  return `${Number(v).toFixed(2)} 倍`
}

const tiles = computed(() => {
  const h = props.highlight || {}
  const r = latestRatio.value || {}
  const period = h.periodLabel || r.periodLabel || ''
  const grossMargin = h.gross_margin ?? r.gross_margin
  const roe = h.roe ?? r.roe
  const interestCoverage = h.interest_coverage ?? r.interest_coverage
  const revenueYoy = h.revenue_yoy ?? r.revenue_yoy
  const cfo = h.cfo
  const monthlyYoy = h.monthly_revenue_yoy
  const monthlySub = h.monthlyRevenuePeriod || 'YoY'
  const epsSingle = h.eps_single ?? h.eps
  const epsCumulative = h.eps_cumulative ?? h.eps

  if (props.compact) {
    return [
      { k: '營收', v: formatMoney(h.revenue), sub: period },
      { k: '營業利益', v: formatMoney(h.op_profit), sub: period },
      { k: '本期淨利', v: formatMoney(h.net_profit), sub: period },
      { k: '當季 EPS', v: formatMoney(epsSingle, { isEps: true }), sub: '單季' },
      { k: '累計 EPS', v: formatMoney(epsCumulative, { isEps: true }), sub: 'YTD' },
      { k: '當季營業現金流', v: formatMoney(cfo), sub: period },
      { k: '粗估本益比', v: fmtPe(h.est_pe), sub: '研究用', accent: true },
      { k: '月營收成長率', v: fmtYoy(monthlyYoy), sub: monthlySub },
      { k: '年營收成長率', v: fmtYoy(revenueYoy), sub: period },
      { k: '利息倍數', v: formatRatio('interest_coverage', interestCoverage), sub: period },
    ]
  }

  return [
    { k: '營收', v: formatMoney(h.revenue), sub: period },
    { k: '營業利益', v: formatMoney(h.op_profit), sub: period },
    { k: '本期淨利', v: formatMoney(h.net_profit), sub: period },
    { k: 'EPS', v: formatMoney(h.eps, { isEps: true }), sub: '基本' },
    { k: '毛利率', v: formatRatio('gross_margin', grossMargin), sub: period },
    { k: 'ROE', v: formatRatio('roe', roe), sub: period },
    { k: '利息保障倍數', v: formatRatio('interest_coverage', interestCoverage), sub: period },
  ]
})
</script>

<template>
  <div
    v-if="highlight"
    class="strip"
    :class="{ 'strip--compact': compact }"
  >
    <div
      v-for="(t, idx) in tiles"
      :key="t.k"
      class="tile"
      :class="{
        'tile--extra': !compact && idx >= 4,
        'tile--accent': t.accent,
      }"
    >
      <div class="k">{{ t.k }}</div>
      <div class="v">{{ t.v }}</div>
      <div class="s muted">{{ t.sub }}</div>
    </div>
  </div>
</template>

<style scoped>
.strip {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.tile {
  padding: 1rem 0.9rem;
  border-right: 1px solid var(--line);
  min-width: 0;
}

.tile:last-child { border-right: none; }

.k {
  font-size: 0.72rem;
  letter-spacing: 0.12em;
  color: var(--muted);
}

.v {
  margin-top: 0.35rem;
  font-size: clamp(1rem, 1.8vw, 1.25rem);
  font-weight: 600;
  color: var(--paper);
  font-family: var(--sans);
  font-variant-numeric: tabular-nums lining-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.s {
  margin-top: 0.2rem;
  font-size: 0.72rem;
  font-family: var(--sans);
  font-variant-numeric: tabular-nums lining-nums;
}

.tile--accent .k {
  color: rgba(232, 201, 138, 0.9);
}

.tile--accent .v {
  color: var(--gold, #e8c98a);
}

@media (max-width: 960px) {
  .strip:not(.strip--compact) { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .strip:not(.strip--compact) .tile:nth-child(3n) { border-right: none; }
  .strip:not(.strip--compact) .tile:nth-child(n + 4) { border-top: 1px solid var(--line); }
}

@media (max-width: 520px) {
  .strip:not(.strip--compact) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .strip:not(.strip--compact) .tile { border-right: 1px solid var(--line); }
  .strip:not(.strip--compact) .tile:nth-child(2n) { border-right: none; }
  .strip:not(.strip--compact) .tile:nth-child(n + 3) { border-top: 1px solid var(--line); }
}

@media (max-width: 767px) {
  .strip:not(.strip--compact) .tile--extra {
    display: none;
  }

  .strip:not(.strip--compact) {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .strip:not(.strip--compact) .tile {
    padding: 0.75rem 0.65rem;
  }

  .strip:not(.strip--compact) .tile:nth-child(2n) {
    border-right: none;
  }

  .strip:not(.strip--compact) .tile:nth-child(n + 3) {
    border-top: 1px solid var(--line);
  }

  .strip:not(.strip--compact) .v {
    font-size: 1rem;
  }
}

.strip--compact {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.55rem;
  margin: 0.75rem 0 0;
  padding: 0.55rem;
  border: 1px solid rgba(212, 175, 110, 0.28);
  border-radius: 10px;
  background:
    linear-gradient(165deg, rgba(212, 175, 110, 0.08), rgba(8, 15, 28, 0.42) 48%, rgba(8, 15, 28, 0.58));
  overflow: visible;
}

.strip--compact .tile {
  padding: 0.72rem 0.7rem 0.68rem;
  border: 1px solid rgba(255, 255, 255, 0.07);
  border-radius: 8px;
  background: rgba(8, 15, 28, 0.35);
  min-height: 4.35rem;
}

.strip--compact .tile:nth-child(3n),
.strip--compact .tile:nth-child(n + 10) {
  border-right: 1px solid rgba(255, 255, 255, 0.07);
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}

.strip--compact .k {
  font-size: 0.78rem;
  font-weight: 650;
  letter-spacing: 0.04em;
  line-height: 1.3;
  color: var(--gold, #e8c98a);
  white-space: normal;
  overflow: visible;
  text-overflow: unset;
}

.strip--compact .v {
  margin-top: 0.35rem;
  font-size: 1.02rem;
  line-height: 1.25;
  color: var(--paper, #f7edd4);
}

.strip--compact .tile--accent .k {
  color: var(--gold, #e8c98a);
}

.strip--compact .tile--accent .v {
  color: var(--gold, #e8c98a);
}

.strip--compact .s {
  display: block;
  margin-top: 0.22rem;
  font-size: 0.68rem;
  color: rgba(232, 201, 138, 0.62);
}
</style>
