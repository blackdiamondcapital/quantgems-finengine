<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import SymbolSearch from './SymbolSearch.vue'
import HighlightStrip from './HighlightStrip.vue'
import PeValuationCard from './PeValuationCard.vue'
import RatioPeekBar from './RatioPeekBar.vue'
import StatementTable from './StatementTable.vue'
import VisualPanel from './VisualPanel.vue'
import AuthBar from './AuthBar.vue'
import { MAIN_SITE_URL } from '../lib/siteLinks'
import { compactPeriodLabel } from '../utils/periodLabel'

const props = defineProps({
  seedCode: { type: String, default: '2330' },
})
const emit = defineEmits(['back', 'goto-screener', 'symbol-ready'])

const code = ref(props.seedCode || '2330')
const symbol = ref(null)
const overview = ref(null)
const kind = ref('income')
const statement = ref(null)
const fieldMeta = ref(null)
const showAllFields = ref(false)
const incomeBasis = ref('single')
const viewMode = ref('table')
const loadingOverview = ref(false)
const loadingStatement = ref(false)
const error = ref('')

const MOBILE_MQ = '(max-width: 767px)'
const isMobileUi = ref(
  typeof window !== 'undefined' && window.matchMedia(MOBILE_MQ).matches,
)
let mobileMq = null

const tabDefs = [
  { id: 'status', label: '財務現況', short: '財務現況', mobileOnly: true },
  { id: 'income', label: '損益表', short: '損益' },
  { id: 'balance', label: '資產負債', short: '資產' },
  { id: 'cashflow', label: '現金流量', short: '現金', hideOnMobile: true },
  { id: 'pe', label: '個股本益比', short: '本益比', mobileOnly: true },
  { id: 'ratios', label: '財務比率', short: '比率' },
  { id: 'combined', label: '綜合報表', short: '綜合' },
]

const isMobilePaneKind = (k) => k === 'pe' || k === 'status'

const tabs = computed(() => {
  const defs = isMobileUi.value
    ? tabDefs.filter((t) => t.id !== 'combined' && !t.hideOnMobile)
    : tabDefs.filter((t) => !t.mobileOnly)
  return defs.map((t) => ({
    ...t,
    count: fieldMeta.value?.fieldCounts?.[t.id] ?? null,
  }))
})

const statementLimit = computed(() => {
  if (viewMode.value === 'visual') return 12
  if (isMobileUi.value) {
    // 手機損益維持近四季；資產／現金／比率仍精簡三期
    return kind.value === 'income' ? 4 : 3
  }
  return 8
})
const statementFull = computed(() => {
  if (viewMode.value === 'visual') return true
  if (kind.value === 'income') return true
  return !isMobileUi.value && showAllFields.value
})
/** 手機僅損益表支援單季／累計；資產、現金、比率用時點／單季口徑 */
const statementBasis = computed(() => {
  if (isMobileUi.value && kind.value !== 'income') return 'single'
  return incomeBasis.value
})
const showIncomeBasisToggle = computed(() => {
  if (isMobileUi.value) return kind.value === 'income'
  return kind.value === 'income' || kind.value === 'combined' || kind.value === 'ratios'
})

const latestPeriodDisplay = computed(() =>
  compactPeriodLabel(overview.value?.latestPeriod),
)

async function loadMeta() {
  try {
    fieldMeta.value = await api.meta()
  } catch {
    fieldMeta.value = null
  }
}

async function loadAll(nextCode) {
  const c = (nextCode || code.value || '').trim()
  if (!c) return
  code.value = c
  error.value = ''
  loadingOverview.value = true
  loadingStatement.value = true
  try {
    const ov = await api.overview(c, { basis: incomeBasis.value })
    overview.value = ov
    symbol.value = ov.symbol
    emit('symbol-ready', {
      code: ov.symbol?.code || c,
      name: ov.symbol?.label || ov.symbol?.short_name || ov.symbol?.name || '',
    })
    if (isMobilePaneKind(kind.value)) {
      statement.value = null
    } else {
      statement.value = await api.statement(c, kind.value, statementLimit.value, {
        full: statementFull.value,
        basis: statementBasis.value,
      })
    }
  } catch (e) {
    error.value = e?.message || '載入失敗'
    overview.value = null
    statement.value = null
  } finally {
    loadingOverview.value = false
    loadingStatement.value = false
  }
}

async function loadStatement() {
  if (!code.value) return
  if (isMobilePaneKind(kind.value)) {
    statement.value = null
    loadingStatement.value = false
    return
  }
  loadingStatement.value = true
  error.value = ''
  try {
    statement.value = await api.statement(code.value, kind.value, statementLimit.value, {
      full: statementFull.value,
      basis: statementBasis.value,
    })
  } catch (e) {
    error.value = e?.message || '報表載入失敗'
    statement.value = null
  } finally {
    loadingStatement.value = false
  }
}

function onSelect(item) {
  loadAll(item.code)
}

function onToggleFull(checked) {
  showAllFields.value = checked
  loadStatement()
}

async function reloadOverview() {
  if (!code.value) return
  loadingOverview.value = true
  try {
    overview.value = await api.overview(code.value, { basis: incomeBasis.value })
  } catch (e) {
    error.value = e?.message || '概覽載入失敗'
  } finally {
    loadingOverview.value = false
  }
}

function setIncomeBasis(next) {
  if (incomeBasis.value === next) return
  incomeBasis.value = next
  reloadOverview()
  if (kind.value === 'income' || kind.value === 'combined' || kind.value === 'ratios') {
    loadStatement()
  }
}

function setViewMode(next) {
  if (isMobileUi.value && next === 'visual') return
  if (viewMode.value === next) return
  const prevLimit = statementLimit.value
  const prevFull = statementFull.value
  viewMode.value = next
  if (statementLimit.value !== prevLimit || statementFull.value !== prevFull) {
    loadStatement()
  }
}

function syncMobileUi() {
  if (typeof window === 'undefined') return
  const next = window.matchMedia(MOBILE_MQ).matches
  isMobileUi.value = next
  if (!next) {
    if (isMobilePaneKind(kind.value)) kind.value = 'income'
    return
  }
  if (kind.value === 'combined' || kind.value === 'cashflow') kind.value = 'status'
  if (viewMode.value === 'visual') {
    viewMode.value = 'table'
    loadStatement()
  }
}

watch(kind, (k) => {
  if (k === 'income' || isMobilePaneKind(k)) viewMode.value = 'table'
  loadStatement()
})

onMounted(async () => {
  syncMobileUi()
  if (isMobileUi.value) kind.value = 'status'
  if (typeof window !== 'undefined') {
    mobileMq = window.matchMedia(MOBILE_MQ)
    mobileMq.addEventListener('change', syncMobileUi)
  }
  await loadMeta()
  loadAll(props.seedCode || '2330')
})

onBeforeUnmount(() => {
  mobileMq?.removeEventListener('change', syncMobileUi)
  mobileMq = null
})
</script>

<template>
  <section class="engine">
    <header class="bar bar--kicker" :class="{ 'bar--mobile': isMobileUi }">
      <p class="mobile-head__kicker">QuantGems® 財報引擎</p>
      <div class="bar-row">
        <div v-if="!isMobileUi" class="bar-nav">
          <a class="home-link" :href="MAIN_SITE_URL" target="_blank" rel="noopener noreferrer">
            <span class="home-link__full">QuantGems® 主站</span>
            <span class="home-link__short">主站</span>
          </a>
          <span class="nav-sep" aria-hidden="true">·</span>
          <button class="nav-back" type="button" @click="$emit('back')">← 首頁</button>
        </div>
        <button
          v-else
          class="nav-back nav-back--mobile"
          type="button"
          @click="$emit('back')"
        >
          ← 首頁
        </button>
        <div v-if="!isMobileUi" class="spacer" />
        <div class="bar-actions">
        <button
          v-if="!isMobileUi"
          class="btn-screener"
          type="button"
          @click="$emit('goto-screener')"
        >
          <span class="btn-screener__icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M4 5h16l-6.2 7.4V18l-3.6 2v-7.6L4 5z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/>
              <circle cx="17.2" cy="7.2" r="1.35" fill="currentColor"/>
            </svg>
          </span>
          <span class="btn-screener__label">選股</span>
        </button>
          <AuthBar />
        </div>
      </div>
    </header>

    <div class="search-block">
      <!-- 手機不預填代號，讓輸入框顯示「股票代號」提示 -->
      <SymbolSearch :initial="isMobileUi ? '' : code" @select="onSelect" />
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <div v-if="symbol" class="identity anim-rise">
      <div>
        <h1 class="display">
          <span class="code mono">{{ symbol.code }}</span>
          {{ symbol.label }}
        </h1>
        <p class="muted meta">
          <span v-if="symbol.market">{{ symbol.market }}</span>
          <span v-if="symbol.industry"> · {{ symbol.industry }}</span>
          <span v-if="latestPeriodDisplay" class="meta-period"> · 最新 {{ latestPeriodDisplay }}</span>
        </p>
      </div>
      <p class="tagline muted tagline--desktop">季報切面 · 多期對照</p>
    </div>

    <div v-if="symbol" class="tabs tabs--under-name" role="tablist" aria-label="報表分頁">
      <button
        v-for="t in tabs"
        :key="t.id"
        class="tab"
        :class="{ active: kind === t.id }"
        type="button"
        role="tab"
        :aria-selected="kind === t.id"
        @click="kind = t.id"
      >
        <span class="tab-text tab-text--full">{{ t.label }}</span>
        <span class="tab-text tab-text--short">{{ t.short }}</span>
        <span v-if="t.count" class="tab-count mono">{{ t.count }}</span>
      </button>
    </div>

    <HighlightStrip
      v-if="!isMobileUi && overview?.highlight && kind !== 'income'"
      :highlight="overview.highlight"
      :ratios="overview.ratios"
    />

    <div
      class="statement-pane"
      :class="{
        'statement-pane--income': kind === 'income',
        'statement-pane--pe': kind === 'pe',
        'statement-pane--status': kind === 'status',
      }"
    >
        <template v-if="kind === 'status'">
          <HighlightStrip
            v-if="overview?.highlight"
            :highlight="overview.highlight"
            :ratios="overview.ratios"
            compact
          />
          <p v-else-if="loadingOverview" class="pe-empty muted">財務現況載入中…</p>
          <p v-else class="pe-empty muted">尚無財務現況資料</p>
        </template>
        <template v-else-if="kind === 'pe'">
          <PeValuationCard
            v-if="overview?.valuation"
            :valuation="overview.valuation"
          />
          <p v-else-if="loadingOverview" class="pe-empty muted">本益比載入中…</p>
          <p v-else class="pe-empty muted">尚無本益比資料</p>
        </template>
        <template v-else>
          <div
            v-if="showIncomeBasisToggle || (!isMobileUi && kind !== 'income')"
            class="toolbar-row"
            :class="{ 'toolbar-row--mobile-basis': isMobileUi && showIncomeBasisToggle }"
          >
            <div v-if="kind !== 'income'" class="view-bar view-bar--desktop">
              <span class="basis-label muted">顯示模式</span>
              <div class="basis-toggle">
                <button
                  type="button"
                  class="basis-btn"
                  :class="{ active: viewMode === 'table' }"
                  @click="setViewMode('table')"
                >
                  表格
                </button>
                <button
                  type="button"
                  class="basis-btn basis-btn--visual"
                  :class="{ active: viewMode === 'visual' }"
                  @click="setViewMode('visual')"
                >
                  視覺化
                </button>
              </div>
            </div>
            <div
              v-if="showIncomeBasisToggle"
              class="basis-bar"
            >
              <span class="basis-label muted basis-label--desktop">
                {{ kind === 'ratios' ? '比率計算' : '損益期間' }}
              </span>
              <div class="basis-toggle" role="group" aria-label="損益期間">
                <button
                  type="button"
                  class="basis-btn"
                  :class="{ active: incomeBasis === 'single' }"
                  @click="setIncomeBasis('single')"
                >
                  單季
                </button>
                <button
                  type="button"
                  class="basis-btn"
                  :class="{ active: incomeBasis === 'cumulative' }"
                  @click="setIncomeBasis('cumulative')"
                >
                  累計
                </button>
              </div>
              <span class="basis-hint muted basis-hint--desktop">
                {{
                  kind === 'ratios'
                    ? '毛利率／ROE 依下方損益期間重算'
                    : '累計：Q1／Q4 標季度；Q2／Q3 標 1-6／1-9 月區間'
                }}
              </span>
            </div>
          </div>
          <RatioPeekBar
            v-if="!isMobileUi && kind === 'income' && overview?.highlight"
            :highlight="overview.highlight"
            :ratios="overview.ratios"
          />
          <p
            v-if="isMobileUi && kind !== 'income'"
            class="mobile-table-hint muted"
          >
            左右滑動看各期。
          </p>
          <StatementTable
            v-if="viewMode === 'table'"
            :payload="statement"
            :loading="loadingStatement || loadingOverview"
            :strict-mobile-focus="isMobileUi && kind !== 'income'"
            :hide-oci-section="isMobileUi"
            :flat-numbers="kind === 'income'"
            @toggle-full="onToggleFull"
          />
          <VisualPanel
            v-else
            :kind="kind"
            :payload="statement"
            :loading="loadingStatement || loadingOverview"
            :income-basis="incomeBasis"
            :symbol="symbol"
          />
        </template>
    </div>
  </section>
</template>

<style scoped>
.engine {
  min-height: 100vh;
  min-height: 100dvh;
  padding: clamp(0.85rem, 2.5vw, 1.75rem);
  padding-bottom: calc(clamp(0.85rem, 2.5vw, 1.75rem) + env(safe-area-inset-bottom));
  max-width: 1280px;
  margin: 0 auto;
  min-width: 0;
}

.bar {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 0.55rem;
  margin-bottom: 1.5rem;
  min-width: 0;
}

.bar--kicker {
  padding-bottom: 0.65rem;
  border-bottom: 1px solid var(--line);
}

.bar-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.65rem 1rem;
  min-width: 0;
}

.nav-back--mobile {
  margin-right: auto;
}

.bar-nav {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  flex-shrink: 0;
}

.nav-sep {
  color: var(--muted);
  opacity: 0.55;
  font-size: 0.75rem;
}

.bar-actions {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  flex-shrink: 0;
  margin-left: auto;
}

.brand-line {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.brand-icon {
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  border-radius: 10px;
  object-fit: cover;
  display: block;
  background: #080f1c;
  border: 1px solid rgba(212, 175, 110, 0.28);
  box-shadow: inset 0 1px 0 rgba(255, 248, 230, 0.1);
}

.brand-title {
  display: flex;
  align-items: center;
  gap: 9px;
  font-family: var(--sans);
  font-size: 1.35rem;
  line-height: 1.2;
  white-space: nowrap;
}

.brand-title__name {
  font-weight: 700;
  color: #f7edd4;
}

.brand-title__tag {
  font-weight: 600;
  color: var(--gold-soft, var(--aqua));
  letter-spacing: 0.08em;
}

.spacer { flex: 1; }

.btn-screener {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  height: 36px;
  padding: 0 0.75rem 0 0.55rem;
  border: 1px solid rgba(212, 175, 110, 0.45);
  border-radius: 999px;
  background:
    linear-gradient(145deg, rgba(212, 175, 110, 0.22), rgba(212, 175, 110, 0.06) 55%, rgba(212, 165, 116, 0.1));
  color: var(--aqua);
  font-size: 0.84rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  overflow: hidden;
  box-shadow: none;
  transition:
    transform 0.22s cubic-bezier(0.34, 1.4, 0.64, 1),
    border-color 0.2s,
    box-shadow 0.25s,
    color 0.2s;
}

.btn-screener__icon {
  display: grid;
  place-items: center;
  width: 1.15rem;
  height: 1.15rem;
  border-radius: 999px;
  background: rgba(212, 175, 110, 0.18);
  transition: transform 0.22s cubic-bezier(0.34, 1.4, 0.64, 1);
}

.btn-screener__icon svg {
  width: 0.78rem;
  height: 0.78rem;
}

.btn-screener__label {
  position: relative;
  z-index: 1;
}

.btn-screener:hover:not(:disabled) {
  transform: translateY(-2px) scale(1.03);
  border-color: rgba(212, 175, 110, 0.85);
  color: #7ef0dc;
  background:
    linear-gradient(145deg, rgba(212, 175, 110, 0.32), rgba(212, 175, 110, 0.1) 55%, rgba(212, 165, 116, 0.16));
  box-shadow: 0 8px 22px rgba(212, 175, 110, 0.18);
}

.btn-screener:hover:not(:disabled) .btn-screener__icon {
  transform: rotate(-12deg) scale(1.08);
}

.btn-screener:active:not(:disabled) {
  transform: translateY(0) scale(0.98);
}

@media (prefers-reduced-motion: reduce) {
  .btn-screener,
  .btn-screener__icon {
    transition: none;
  }
}

.search-block {
  max-width: 560px;
  margin-bottom: 1.5rem;
}

.identity {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 1rem;
  margin-bottom: 1.25rem;
}

h1 {
  margin: 0;
  font-size: clamp(1.6rem, 3.5vw, 2.4rem);
  letter-spacing: 0.02em;
  font-weight: 700;
}

.code {
  color: var(--aqua);
  margin-right: 0.35rem;
}

.meta {
  margin: 0.35rem 0 0;
  font-size: 0.88rem;
}

.meta-period {
  color: rgba(247, 237, 212, 0.92);
  font-weight: 400;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.02em;
}

.tagline {
  font-family: var(--mono);
  font-size: 0.75rem;
  letter-spacing: 0.08em;
}

.statement-pane {
  display: grid;
  gap: 0.75rem;
  margin-top: 0.85rem;
  min-width: 0;
}

.statement-pane--income {
  margin-top: 0.65rem;
  gap: 0.55rem;
}

.tabs--under-name {
  display: flex;
  flex-wrap: nowrap;
  gap: 1.35rem;
  margin-top: 0.55rem;
  border-bottom: 1px solid var(--line);
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: thin;
}

.tabs--under-name .tab {
  flex: 0 0 auto;
  white-space: nowrap;
  color: rgba(247, 237, 212, 0.78);
  font-weight: 600;
}

.tabs--under-name .tab.active {
  color: var(--gold, #e8c98a);
  font-weight: 700;
}

.tabs--under-name .tab:hover:not(.active) {
  color: var(--paper, #f7edd4);
}

.tab-count {
  margin-left: 0.35rem;
  font-size: 0.72rem;
  color: var(--muted);
  opacity: 0.85;
}

.tab.active .tab-count {
  color: var(--aqua);
}

.tab-text--short {
  display: none;
}

.mobile-table-hint {
  display: none;
}

.basis-label--desktop {
  display: inline;
}

.statement-pane--pe,
.statement-pane--status {
  margin-top: 0.85rem;
}

.pe-empty {
  margin: 0.85rem 0 0;
  font-size: 0.9rem;
}

.tagline--desktop {
  display: inline;
}

.toolbar-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.85rem 1.5rem;
}

.view-bar,
.basis-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.65rem 1rem;
}

.basis-label {
  font-size: 0.78rem;
  letter-spacing: 0.08em;
}

.basis-toggle {
  display: inline-flex;
  border: 1px solid var(--line);
  overflow: hidden;
}

.basis-btn {
  padding: 0.35rem 0.85rem;
  border: none;
  background: transparent;
  color: var(--muted);
  font-size: 0.82rem;
  cursor: pointer;
}

.basis-btn + .basis-btn {
  border-left: 1px solid var(--line);
}

.basis-btn.active {
  background: rgba(212, 175, 110, 0.12);
  color: var(--aqua);
}

.basis-hint {
  font-size: 0.72rem;
}

.error {
  color: var(--down);
  border: 1px solid rgba(224, 122, 106, 0.35);
  background: rgba(224, 122, 106, 0.08);
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
  font-size: 0.9rem;
}

@media (max-width: 1023px) {
  .brand-title {
    font-size: 1.15rem;
  }
}

.bar--mobile {
  margin-bottom: 0.85rem;
}

.bar--mobile .bar-row {
  justify-content: flex-end;
  gap: 0.5rem;
}

.mobile-head__kicker {
  margin: 0;
  width: 100%;
  padding: 0.5rem 0.65rem;
  font-family: var(--sans);
  font-size: 0.92rem;
  font-weight: 650;
  letter-spacing: 0.08em;
  white-space: nowrap;
  color: var(--gold);
  background: linear-gradient(
    90deg,
    rgba(212, 175, 110, 0.16),
    rgba(212, 175, 110, 0.05)
  );
  border: 1px solid rgba(212, 175, 110, 0.22);
  border-radius: 8px;
}

.bar--mobile .bar-actions {
  margin-left: 0;
}

@media (max-width: 767px) {
  .search-block :deep(.label) {
    display: none;
  }

  .btn-screener {
    height: 34px;
    min-height: 34px;
    padding: 0 0.6rem 0 0.45rem;
    font-size: 0.78rem;
    gap: 0.3rem;
  }

  .btn-screener__icon {
    width: 1rem;
    height: 1rem;
  }

  .btn-screener__icon svg {
    width: 0.7rem;
    height: 0.7rem;
  }

  .search-block {
    max-width: none;
    margin-bottom: 1.1rem;
  }

  .identity {
    flex-direction: column;
    align-items: flex-start;
  }

  .tagline {
    order: -1;
  }

  .tab-count { display: none; }

  .basis-hint {
    width: 100%;
    line-height: 1.4;
  }

  .engine {
    padding: 0.75rem 0.85rem calc(0.85rem + env(safe-area-inset-bottom));
  }

  .tagline--desktop {
    display: none;
  }

  .identity {
    margin-bottom: 0;
  }

  .identity h1 {
    font-size: 1.15rem;
    letter-spacing: 0.01em;
    font-weight: 650;
    line-height: 1.25;
  }

  .identity .code {
    font-size: 1.05rem;
  }

  .identity .meta {
    margin-top: 0.18rem;
    font-size: 0.78rem;
  }

  .identity .meta-period {
    font-size: 0.9rem;
    font-weight: 400;
    color: var(--paper, #f7edd4);
  }

  .identity .meta span:not(:first-child):not(.meta-period) {
    display: none;
  }

  .statement-pane,
  .statement-pane--income,
  .statement-pane--pe,
  .statement-pane--status {
    margin-top: 0.55rem;
  }

  .tab-text--full {
    display: none;
  }

  .tab-text--short {
    display: inline;
  }

  .tabs--under-name {
    gap: 0.95rem;
    margin-top: 0.4rem;
    padding-bottom: 0.05rem;
  }

  .tabs--under-name .tab {
    font-size: 0.82rem;
    letter-spacing: 0.02em;
    padding: 0.42rem 0.12rem 0.38rem;
    color: rgba(247, 237, 212, 0.9);
    font-weight: 600;
  }

  .tabs--under-name .tab.active {
    color: var(--gold, #e8c98a);
    border-bottom-color: var(--gold, #e8c98a);
    font-weight: 700;
  }

  .statement-pane--status {
    margin-top: 0.35rem;
  }

  .toolbar-row--mobile-basis {
    margin: 0.15rem 0 0.25rem;
  }

  .view-bar--desktop {
    display: none;
  }

  .basis-label--desktop {
    display: none;
  }

  .basis-bar {
    flex-direction: row;
    align-items: center;
    gap: 0.5rem;
  }

  .basis-toggle {
    align-self: auto;
  }

  .basis-btn {
    min-width: 4.5rem;
    padding: 0.42rem 0.95rem;
    font-size: 0.86rem;
    font-weight: 650;
  }

  .basis-hint--desktop {
    display: none;
  }

  .mobile-table-hint {
    display: block;
    margin: 0;
    font-size: 0.78rem;
    line-height: 1.45;
  }
}
</style>
