<script setup>
import { computed } from 'vue'
import { changePct, formatMoney, formatRatio } from '../utils/format'
import { displayPeriodLabel } from '../utils/periodLabel'
import { isMobileEssentialKey } from '../utils/mobileFocusKeys'

const props = defineProps({
  payload: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  /** 手機：僅顯示精簡科目清單（無展開全部） */
  strictMobileFocus: { type: Boolean, default: false },
  /** 手機：損益表不顯示「其他綜合損益」區（桌機仍顯示） */
  hideOciSection: { type: Boolean, default: false },
  /** 損益表：數字單色、不顯示 QoQ % */
  flatNumbers: { type: Boolean, default: false },
})

const emit = defineEmits(['toggle-full'])

const periods = computed(() => {
  const list = props.payload?.periods || []
  const cumulative =
    props.payload?.kind === 'income' &&
    props.payload?.incomeBasis === 'cumulative'
  return list.map((p) => ({
    ...p,
    label: displayPeriodLabel(p.value, p.label, { cumulative }),
  }))
})

const showAllFields = computed(() => props.payload?.showAllFields ?? false)

const sections = computed(() => {
  let src = props.payload?.sections || []
  if (props.hideOciSection) {
    src = src.filter(
      (sec) => sec.id !== 'oci' && sec.section !== '其他綜合損益',
    )
  }
  if (props.strictMobileFocus) {
    const kind = props.payload?.kind || 'income'
    src = src
      .map((sec) => ({
        ...sec,
        items: (sec.items || []).filter((item) =>
          props.strictMobileFocus
            ? isMobileEssentialKey(kind, item.key)
            : item.emphasis,
        ),
      }))
      .filter((sec) => sec.items.length)
  }
  return src
})

const canToggleFull = computed(
  () => !props.strictMobileFocus && props.payload?.kind !== 'income',
)

const isCumulativeIncome = computed(
  () =>
    props.payload?.kind === 'income' &&
    props.payload?.incomeBasis === 'cumulative',
)

function cell(item, periodValue) {
  return item.values?.[periodValue]
}

function formatCell(item, value, period) {
  if (item?.isRatio) {
    return formatRatio(item.key, value, item.unit, {
      applicable: item.applicability?.[period] ?? item.applicable,
    })
  }
  return formatMoney(value, { isEps: item?.isEps })
}

function prevPeriodValue(periodValue) {
  const idx = periods.value.findIndex((p) => p.value === periodValue)
  if (idx < 0 || idx >= periods.value.length - 1) return undefined
  return periods.value[idx + 1]?.value
}

function delta(item, periodValue) {
  const prevValue = prevPeriodValue(periodValue)
  if (prevValue == null) return null
  return changePct(cell(item, periodValue), cell(item, prevValue))
}

function formatDelta(item, periodValue) {
  const d = delta(item, periodValue)
  if (d == null) return null
  return `${d > 0 ? '+' : ''}${d.toFixed(1)}%`
}

</script>

<template>
  <div
    class="table-shell"
    :class="{
      'table-shell--mono': flatNumbers,
      'table-shell--cumulative': isCumulativeIncome,
    }"
  >
    <div v-if="payload && !loading && canToggleFull" class="toolbar">
      <div class="toolbar-actions">
        <label class="toggle-full">
          <input
            type="checkbox"
            :checked="showAllFields"
            @change="emit('toggle-full', ($event.target).checked)"
          />
          顯示全部科目
        </label>
      </div>
    </div>

    <div v-if="loading" class="state muted">讀取報表中…</div>
    <div v-else-if="!payload || !sections.length" class="state muted">
      尚無此報表資料
    </div>
    <template v-else>
      <p class="scroll-hint muted">左右滑動查看更多期間</p>
      <div class="scroller-wrap">
        <div class="scroller">
      <table>
        <thead>
          <tr>
            <th class="sticky col-item">科目</th>
            <th
              v-for="p in periods"
              :key="p.value"
              class="col-num mono"
            >
              {{ p.label }}
            </th>
          </tr>
        </thead>
        <tbody>
          <template v-for="sec in sections" :key="sec.id">
            <tr class="section-row">
              <td class="sticky col-item section-title">{{ sec.section }}</td>
              <td
                v-for="p in periods"
                :key="`${sec.id}-${p.value}`"
                class="section-fill"
              />
            </tr>
            <tr
              v-for="item in sec.items"
              :key="item.key"
            >
              <td class="sticky col-item">
                <span class="label">{{ item.label }}</span>
              </td>
              <td
                v-for="p in periods"
                :key="p.value"
                class="col-num mono"
              >
                <div class="val">{{ formatCell(item, cell(item, p.value), p.value) }}</div>
                <div
                  v-if="!flatNumbers && formatDelta(item, p.value)"
                  class="delta"
                >
                  {{ formatDelta(item, p.value) }}
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.table-shell {
  --stmt-gold: #c9a56a;
  --stmt-gold-soft: rgba(232, 201, 138, 0.92);
  border: 1px solid var(--line);
  background: rgba(10, 12, 18, 0.55);
  min-height: 280px;
  min-width: 0;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.75rem 0.9rem;
  border-bottom: 1px solid rgba(232, 228, 220, 0.06);
}

.toolbar-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

.toggle-full {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.82rem;
  color: var(--muted);
  cursor: pointer;
  white-space: nowrap;
}

.state {
  padding: 2.5rem 1.25rem;
  text-align: center;
}

.scroller-wrap {
  position: relative;
  min-width: 0;
}

.scroller {
  overflow-x: auto;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior-x: contain;
  touch-action: pan-x pan-y;
  max-height: min(70vh, 720px);
  width: 100%;
  max-width: 100%;
}

table {
  width: max-content;
  min-width: max-content;
  border-collapse: separate;
  border-spacing: 0;
  table-layout: auto;
}

th, td {
  padding: 0.7rem 0.9rem;
  border-bottom: 1px solid rgba(232, 228, 220, 0.06);
  vertical-align: top;
  white-space: nowrap;
}

thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  background: #0c1524;
  color: var(--stmt-gold);
  font-weight: 600;
  font-size: 0.72rem;
  letter-spacing: 0.12em;
  border-bottom: 1px solid var(--line-strong);
}

.col-item {
  text-align: left;
  min-width: 180px;
  max-width: 220px;
  white-space: normal;
  overflow: hidden;
  overflow-wrap: anywhere;
  word-break: break-word;
  line-height: 1.35;
}

.sticky {
  position: -webkit-sticky;
  position: sticky;
  left: 0;
  z-index: 2;
  background: #080f1c;
  color: var(--stmt-gold-soft);
}

thead .sticky {
  z-index: 3;
  background: #0c1524;
  color: var(--stmt-gold);
}

.col-num {
  text-align: right;
  min-width: 118px;
}

thead th.col-num {
  color: var(--stmt-gold);
  font-weight: 650;
  text-align: right;
  white-space: normal;
  line-height: 1.3;
  overflow-wrap: anywhere;
  word-break: keep-all;
}

.table-shell--cumulative thead th.col-num {
  min-width: 132px;
  max-width: 148px;
  letter-spacing: 0.04em;
  padding-left: 0.35rem;
  padding-right: 0.5rem;
}

.sticky.col-item {
  box-shadow: 6px 0 10px rgba(0, 0, 0, 0.35);
}

tbody td.col-num {
  color: rgba(232, 228, 220, 0.92);
}

.table-shell--mono tbody td.col-num {
  color: var(--stmt-ink);
}

.section-row td {
  padding-top: 1rem;
  border-bottom-color: rgba(232, 228, 220, 0.08);
}

.section-row .section-title {
  color: var(--muted);
  font-family: var(--sans);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  background: #0c1524;
}

.section-row .section-fill {
  background: transparent;
}

.label {
  display: block;
  color: var(--stmt-gold-soft);
  overflow-wrap: anywhere;
  word-break: break-word;
}

.val { font-size: 0.92rem; }

.delta {
  font-size: 0.68rem;
  margin-top: 0.1rem;
  color: inherit;
}

.table-shell--mono {
  --stmt-ink: rgba(232, 228, 220, 0.9);
}

.table-shell--mono .section-row .section-title {
  color: rgba(201, 165, 106, 0.72);
  font-weight: 500;
}

.scroll-hint {
  display: none;
}

@media (max-width: 767px) {
  .scroll-hint {
    display: block;
    margin: 0 0.75rem 0.45rem;
    font-size: 0.76rem;
  }

  .toolbar {
    padding: 0.7rem 0.75rem;
  }

  .toolbar-actions {
    width: 100%;
    flex-direction: column;
    align-items: stretch;
    gap: 0.35rem;
  }

  .scroller {
    max-height: min(60vh, 560px);
    overflow-x: scroll;
  }

  table {
    width: max-content;
    min-width: max-content;
  }

  .col-item {
    width: 128px;
    min-width: 128px;
    max-width: 128px;
    font-size: 0.78rem;
  }

  .col-num {
    width: 92px;
    min-width: 92px;
    max-width: 92px;
  }

  .table-shell--cumulative .col-num {
    width: auto;
    min-width: 100px;
    max-width: 118px;
  }

  .table-shell--cumulative thead th.col-num {
    min-width: 100px;
    max-width: 118px;
    font-size: 0.68rem;
    letter-spacing: 0.02em;
  }

  th, td {
    padding: 0.55rem 0.4rem;
  }

  .val {
    font-size: 0.82rem;
  }

  .delta {
    display: none;
  }
}
</style>
