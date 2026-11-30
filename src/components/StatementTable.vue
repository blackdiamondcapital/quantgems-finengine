<script setup>
import { computed, ref } from 'vue'
import { changeClass, changePct, formatMoney, formatRatio } from '../utils/format'
import { isMobileEssentialKey } from '../utils/mobileFocusKeys'

const props = defineProps({
  payload: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  fieldTotal: { type: Number, default: null },
  /** 手機：僅顯示重點科目，直到使用者展開全部 */
  focusKeyAccounts: { type: Boolean, default: false },
  /** 手機：更精簡科目清單（覆寫 emphasis） */
  strictMobileFocus: { type: Boolean, default: false },
})

const emit = defineEmits(['toggle-full'])

const query = ref('')

const periods = computed(() => props.payload?.periods || [])

const totalFields = computed(
  () => props.payload?.fieldTotal ?? props.fieldTotal ?? null,
)

const shownFields = computed(() => props.payload?.fieldShown ?? null)

const showAllFields = computed(() => props.payload?.showAllFields ?? false)

const keyAccountsOnly = computed(
  () => props.focusKeyAccounts && !showAllFields.value,
)

const sections = computed(() => {
  const q = query.value.trim().toLowerCase()
  let src = (props.payload?.sections || []).filter(
    (sec) => sec.id !== 'oci' && sec.section !== '其他綜合損益',
  )
  if (keyAccountsOnly.value) {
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
  if (!q) return src

  return src
    .map((sec) => ({
      ...sec,
      items: sec.items.filter(
        (item) =>
          item.label?.toLowerCase().includes(q) ||
          item.key?.toLowerCase().includes(q),
      ),
    }))
    .filter((sec) => sec.items.length)
})

const visibleCount = computed(() =>
  sections.value.reduce((n, sec) => n + sec.items.length, 0),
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
  <div class="table-shell">
    <div v-if="payload && !loading" class="toolbar">
      <div class="counts muted">
        <span v-if="keyAccountsOnly" class="counts-focus">重點科目 · {{ visibleCount }} 項</span>
        <span v-else-if="shownFields != null && totalFields != null">
          顯示 {{ query ? visibleCount : shownFields }} / {{ totalFields }} 科目
        </span>
        <span v-else-if="visibleCount">共 {{ visibleCount }} 科目</span>
      </div>
      <div class="toolbar-actions">
        <input
          v-if="!keyAccountsOnly"
          v-model="query"
          class="search"
          type="search"
          placeholder="搜尋科目名稱或代碼…"
          aria-label="搜尋科目"
        />
        <button
          v-if="focusKeyAccounts"
          type="button"
          class="focus-toggle"
          @click="emit('toggle-full', !showAllFields)"
        >
          {{ showAllFields ? '只看重點科目' : '查看更多科目' }}
        </button>
        <label v-else class="toggle-full">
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
      {{ query ? '找不到符合的科目' : '尚無此報表資料' }}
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
              :class="{ emphasis: item.emphasis }"
            >
              <td class="sticky col-item">
                <span class="label">{{ item.label }}</span>
              </td>
              <td
                v-for="p in periods"
                :key="p.value"
                class="col-num mono"
                :class="changeClass(cell(item, p.value), cell(item, prevPeriodValue(p.value)))"
              >
                <div class="val">{{ formatCell(item, cell(item, p.value), p.value) }}</div>
                <div v-if="formatDelta(item, p.value)" class="delta">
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

.counts {
  font-size: 0.82rem;
  font-family: var(--mono);
  letter-spacing: 0.04em;
}

.toolbar-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

.search {
  min-width: min(280px, 100%);
  padding: 0.45rem 0.65rem;
  border: 1px solid var(--line);
  background: rgba(8, 10, 14, 0.85);
  color: var(--paper);
  font-size: 0.88rem;
}

.search:focus {
  outline: none;
  border-color: rgba(212, 175, 110, 0.45);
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

.focus-toggle {
  flex-shrink: 0;
  padding: 0.42rem 0.75rem;
  border: 1px solid rgba(212, 175, 110, 0.45);
  border-radius: 999px;
  background: rgba(212, 175, 110, 0.1);
  color: var(--aqua);
  font-size: 0.82rem;
  font-weight: 650;
  cursor: pointer;
}

.counts-focus {
  color: var(--aqua);
  font-weight: 650;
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
  color: #c9a56a;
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
  color: rgba(232, 201, 138, 0.88);
}

thead .sticky {
  z-index: 3;
  background: #0c1524;
}

.col-num {
  text-align: right;
  min-width: 118px;
}

.section-row td {
  padding-top: 1rem;
  border-bottom-color: rgba(212, 175, 110, 0.18);
}

.section-row .section-title {
  color: rgba(232, 201, 138, 0.78);
  font-family: var(--display);
  font-size: 0.78rem;
  letter-spacing: 0.2em;
  background: #0c1524;
}

.section-row .section-fill {
  background: linear-gradient(90deg, rgba(212, 175, 110, 0.1), transparent 70%);
}

.emphasis .label {
  color: var(--paper);
  font-weight: 600;
}

.emphasis .val {
  color: var(--brass);
  font-weight: 600;
}

.label {
  display: block;
  overflow-wrap: anywhere;
  word-break: break-word;
}

.val { font-size: 0.92rem; }

.delta {
  font-size: 0.68rem;
  opacity: 0.8;
  margin-top: 0.1rem;
}

.up .delta { color: var(--up); }
.down .delta { color: var(--down); }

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

  .counts {
    font-size: 0.76rem;
  }

  .toolbar-actions {
    width: 100%;
    flex-direction: column;
    align-items: stretch;
    gap: 0.35rem;
  }

  .search {
    width: 100%;
    min-width: 0;
    min-height: 44px;
    font-size: 1rem;
  }

  .toggle-full {
    display: none;
  }

  .focus-toggle {
    width: 100%;
    min-height: 44px;
    justify-content: center;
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
    width: 86px;
    min-width: 86px;
    max-width: 86px;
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
