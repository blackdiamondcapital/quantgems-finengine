<script setup>
import { onMounted, ref, watch } from 'vue'
import { api } from '../api'

function isIosTouchDevice() {
  if (typeof navigator === 'undefined') return false
  return /iPad|iPhone|iPod/i.test(navigator.userAgent)
    || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
}

const emit = defineEmits(['select'])
const props = defineProps({
  initial: { type: String, default: '' },
})

const q = ref(props.initial)
const items = ref([])
const open = ref(false)
const loading = ref(false)
let timer = null
/** iOS 主畫面 PWA 首次聚焦常無法彈鍵盤；focus 時移除此屬性 */
const iosReadonlyUntilFocus = ref(false)

onMounted(() => {
  iosReadonlyUntilFocus.value = isIosTouchDevice()
})

function onInputFocus(e) {
  if (e?.target?.hasAttribute?.('readonly')) {
    e.target.removeAttribute('readonly')
    iosReadonlyUntilFocus.value = false
  }
  if (items.value.length > 0) open.value = true
}

watch(
  () => props.initial,
  (v) => {
    if (v && v !== q.value) q.value = v
  },
)

function onInput() {
  clearTimeout(timer)
  const value = q.value.trim()
  if (!value) {
    items.value = []
    open.value = false
    return
  }
  timer = setTimeout(async () => {
    loading.value = true
    try {
      const data = await api.search(value)
      items.value = data.items || []
      open.value = items.value.length > 0
    } catch {
      items.value = []
      open.value = false
    } finally {
      loading.value = false
    }
  }, 180)
}

function pick(item) {
  q.value = `${item.code} ${item.label || ''}`.trim()
  open.value = false
  emit('select', item)
}

function onEnter() {
  const code = q.value.trim().split(/\s+/)[0]
  if (!code) return
  if (items.value[0]) {
    pick(items.value[0])
    return
  }
  emit('select', { code, label: code, symbol: `${code}.TW` })
}
</script>

<template>
  <div class="search" @keydown.escape="open = false">
    <label class="label muted" for="symbol-q">股票代號</label>
    <form class="row" @submit.prevent="onEnter">
      <input
        id="symbol-q"
        v-model="q"
        type="search"
        inputmode="search"
        enterkeyhint="go"
        placeholder="股票代號"
        autocomplete="off"
        autocorrect="off"
        autocapitalize="off"
        spellcheck="false"
        aria-label="輸入股票代號"
        :readonly="iosReadonlyUntilFocus"
        @input="onInput"
        @focus="onInputFocus"
      />
      <button class="q-btn" type="submit" aria-label="查詢股票">Q</button>
    </form>
    <ul v-if="open" class="menu" role="listbox">
      <li
        v-for="item in items"
        :key="item.symbol || item.code"
        role="option"
        @mousedown.prevent="pick(item)"
      >
        <span class="code mono">{{ item.code }}</span>
        <span class="name">{{ item.label }}</span>
        <span class="market muted">{{ item.market || '' }}</span>
      </li>
    </ul>
    <p v-if="loading" class="hint muted">搜尋中…</p>
  </div>
</template>

<style scoped>
.search {
  position: relative;
}

.label {
  display: block;
  font-size: 0.75rem;
  letter-spacing: 0.12em;
  margin-bottom: 0.45rem;
  color: var(--gold, #e8c98a);
}

@media (max-width: 767px) {
  .label {
    /* 手機改以輸入框 placeholder「股票代號」為主 */
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }

  .row input::placeholder {
    color: rgba(247, 237, 212, 0.72);
    opacity: 1;
  }
}

.row {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 0.45rem;
  margin: 0;
}

.q-btn {
  height: 38px;
  min-height: 38px;
  min-width: 2.6rem;
  padding: 0 0.7rem;
  border: 1px solid rgba(212, 175, 110, 0.5);
  border-radius: 8px;
  background:
    linear-gradient(145deg, rgba(212, 175, 110, 0.28), rgba(212, 175, 110, 0.08));
  color: var(--gold, #e8c98a);
  font-family: var(--mono, ui-monospace, monospace);
  font-size: 1rem;
  font-weight: 750;
  letter-spacing: 0.04em;
  cursor: pointer;
}

.q-btn:hover {
  border-color: rgba(212, 175, 110, 0.85);
  color: #f3e0b0;
}

.menu {
  position: absolute;
  z-index: 20;
  left: 0;
  right: 0;
  top: calc(100% + 4px);
  margin: 0;
  padding: 0.35rem 0;
  list-style: none;
  background: #10151f;
  border: 1px solid var(--line-strong);
  max-height: 280px;
  overflow: auto;
}

.menu li {
  display: grid;
  grid-template-columns: 4.5rem 1fr auto;
  gap: 0.75rem;
  padding: 0.65rem 0.9rem;
  cursor: pointer;
}

.menu li:hover {
  background: var(--aqua-dim);
}

.code {
  color: var(--aqua);
  font-size: 0.9rem;
}

.name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.market {
  font-size: 0.75rem;
}

.hint {
  margin: 0.4rem 0 0;
  font-size: 0.78rem;
}

.row input {
  -webkit-appearance: none;
  appearance: none;
  -webkit-user-select: text;
  user-select: text;
  font-size: 16px;
}

@media (max-width: 767px) {
  .row input {
    min-height: 44px;
    height: 44px;
    padding: 0 0.75rem;
  }

  .q-btn {
    height: 44px;
    min-height: 44px;
    min-width: 2.85rem;
    font-size: 1.05rem;
  }

  .menu li {
    grid-template-columns: 3.8rem 1fr auto;
    gap: 0.5rem;
    padding: 0.8rem 0.85rem;
    min-height: 48px;
    align-items: center;
  }
}
</style>
