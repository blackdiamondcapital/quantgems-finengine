<script setup>
import { computed } from 'vue'
import { formatRatio } from '../utils/format'

const props = defineProps({
  highlight: { type: Object, default: null },
  ratios: { type: Array, default: () => [] },
  /** 手機損益：只顯示利息保障倍數 */
  compact: { type: Boolean, default: false },
})

const latestRatio = computed(() => props.ratios?.[0] || null)

const items = computed(() => {
  const h = props.highlight || {}
  const r = latestRatio.value || {}
  const sub = h.periodLabel || r.periodLabel || ''
  const defs = [
    { k: 'ROIC', key: 'roic', v: h.roic ?? r.roic },
    { k: '利息保障倍數', key: 'interest_coverage', v: h.interest_coverage ?? r.interest_coverage },
    { k: '流動比率', key: 'current_ratio', v: h.current_ratio ?? r.current_ratio },
  ]
  const list = props.compact
    ? defs.filter((d) => d.key === 'interest_coverage')
    : defs
  return list.map((item) => ({
    ...item,
    display: formatRatio(item.key, item.v),
    sub,
  }))
})
</script>

<template>
  <div v-if="highlight" class="peek" :class="{ 'peek--compact': compact }">
    <div v-for="item in items" :key="item.k" class="chip">
      <span class="chip-k">{{ item.k }}</span>
      <span class="chip-v">{{ item.display }}</span>
      <span class="chip-s muted">{{ item.sub }}</span>
    </div>
  </div>
</template>

<style scoped>
.peek--compact {
  grid-template-columns: 1fr;
}

.peek {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0;
  border-bottom: 1px solid var(--line);
  margin-bottom: 0.35rem;
}

.chip {
  padding: 0.65rem 0.75rem;
  border-right: 1px solid var(--line);
  min-width: 0;
}

.chip:last-child {
  border-right: none;
}

.chip-k {
  display: block;
  font-size: 0.68rem;
  letter-spacing: 0.08em;
  color: var(--gold, #e8c98a);
}

.chip-v {
  display: block;
  margin-top: 0.25rem;
  font-size: 1rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums lining-nums;
}

.chip-s {
  display: block;
  margin-top: 0.15rem;
  font-size: 0.68rem;
}

@media (max-width: 520px) {
  .peek {
    grid-template-columns: 1fr;
  }

  .chip {
    border-right: none;
    border-bottom: 1px solid var(--line);
  }

  .chip:last-child {
    border-bottom: none;
  }
}
</style>