<script setup>
import { computed } from 'vue'
import { formatMoney } from '../utils/format'

const props = defineProps({
  valuation: { type: Object, default: null },
})

function fmtEps(v) {
  if (v == null || Number.isNaN(Number(v))) return '—'
  return `${formatMoney(v, { isEps: true })} 元`
}

function fmtPe(v) {
  if (v == null || Number.isNaN(Number(v))) return '—'
  return `${Number(v).toFixed(2)} 倍`
}

function fmtPrice(v) {
  if (v == null || Number.isNaN(Number(v))) return '—'
  return `${Number(v).toLocaleString('zh-TW', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} 元`
}

const rows = computed(() => {
  const v = props.valuation
  if (!v) return []
  return [
    { k: '最新收盤價', value: fmtPrice(v.closePrice) },
    { k: '最新財報季度', value: v.periodQuarterLabel || '—' },
    { k: '本年度累計 EPS', value: fmtEps(v.ytdEps) },
    { k: '近四季累計 EPS', value: fmtEps(v.ttmEps) },
    { k: '近四季本益比', value: fmtPe(v.ttmPe) },
    { k: '粗估全年 EPS', value: fmtEps(v.estAnnualEps), accent: true },
    { k: '粗估本益比', value: fmtPe(v.estPe), accent: true, emphasize: true },
  ]
})
</script>

<template>
  <section v-if="valuation" class="pe-card" aria-label="個股本益比摘要">
    <header class="pe-card__head">
      <h2 class="pe-card__title">個股本益比</h2>
      <p v-if="valuation.closeDate" class="pe-card__sub muted">收盤 {{ valuation.closeDate }}</p>
    </header>
    <dl class="pe-card__list">
      <div
        v-for="row in rows"
        :key="row.k"
        class="pe-card__row"
        :class="{
          'pe-card__row--accent': row.accent,
          'pe-card__row--emphasize': row.emphasize,
        }"
      >
        <dt>{{ row.k }}</dt>
        <dd>{{ row.value }}</dd>
      </div>
    </dl>
    <p class="pe-card__note muted">※ 粗估數值僅供研究參考。</p>
  </section>
</template>

<style scoped>
.pe-card {
  margin: 0 0 1rem;
  border: 1px solid rgba(212, 175, 110, 0.28);
  border-radius: 12px;
  background:
    linear-gradient(165deg, rgba(212, 175, 110, 0.1), rgba(8, 15, 28, 0.55) 42%, rgba(8, 15, 28, 0.72));
  overflow: hidden;
}

.pe-card__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.75rem 0.9rem 0.55rem;
  border-bottom: 1px solid rgba(212, 175, 110, 0.18);
}

.pe-card__title {
  margin: 0;
  font-size: 0.92rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--gold, #e8c98a);
}

.pe-card__sub {
  margin: 0;
  font-size: 0.7rem;
  font-variant-numeric: tabular-nums;
}

.pe-card__list {
  margin: 0;
  padding: 0.15rem 0;
}

.pe-card__row {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
  gap: 0.5rem 0.75rem;
  align-items: baseline;
  padding: 0.55rem 0.9rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.pe-card__row:last-of-type {
  border-bottom: none;
}

.pe-card__row dt {
  margin: 0;
  font-size: 0.82rem;
  color: var(--muted);
  letter-spacing: 0.02em;
}

.pe-card__row dd {
  margin: 0;
  text-align: right;
  font-size: 0.95rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums lining-nums;
  color: var(--paper);
}

.pe-card__row--accent dt {
  color: rgba(232, 201, 138, 0.88);
}

.pe-card__row--accent dd {
  color: var(--gold, #e8c98a);
}

.pe-card__row--emphasize dd {
  font-size: 1.12rem;
  font-weight: 700;
}

.pe-card__note {
  margin: 0;
  padding: 0.45rem 0.9rem 0.7rem;
  font-size: 0.72rem;
  line-height: 1.4;
  border-top: 1px solid rgba(212, 175, 110, 0.12);
}
</style>
