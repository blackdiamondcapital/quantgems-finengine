<script setup>
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useMobileUi } from '../composables/useMobileUi'
import { MAIN_SITE_URL } from '../lib/siteLinks'
import SiteFooter from './SiteFooter.vue'

const { isMobileUi } = useMobileUi()

const props = defineProps({
  stats: { type: Object, default: null },
  ready: { type: Boolean, default: false },
})
defineEmits(['enter', 'goto-screener'])

const periodText = computed(() => {
  const p = String(props.stats?.latestPeriod || '')
  if (p.length >= 6 && /^\d{6}/.test(p)) {
    return `${p.slice(0, 4)} Q${Number(p.slice(4, 6))}`
  }
  return p || '—'
})

const fieldTotal = computed(() => {
  const s = props.stats
  if (!s) return null
  const n = (s.incomeFields || 0) + (s.balanceFields || 0) + (s.cashflowFields || 0)
  return n || null
})

let sectionObserver = null

onMounted(() => {
  const sections = document.querySelectorAll('.reveal-section')

  if (!('IntersectionObserver' in window)) {
    sections.forEach((section) => section.classList.add('is-visible'))
    return
  }

  sectionObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return
        entry.target.classList.add('is-visible')
        sectionObserver?.unobserve(entry.target)
      })
    },
    {
      threshold: 0.14,
      rootMargin: '0px 0px -8% 0px',
    },
  )

  sections.forEach((section) => sectionObserver.observe(section))
})

onBeforeUnmount(() => {
  sectionObserver?.disconnect()
  sectionObserver = null
})
</script>

<template>
  <main class="landing">
  <section class="hero">
    <div class="hero-atmosphere" aria-hidden="true">
      <div class="glow g1" />
      <div class="glow g2" />
      <div class="grid-fade" />
    </div>

    <header class="topbar anim-rise" :class="{ 'topbar--mobile': isMobileUi }">
      <template v-if="isMobileUi">
        <p class="mobile-head__kicker">台股財報查詢</p>
        <nav class="topnav topnav--mobile" aria-label="頁面導覽">
          <button type="button" :disabled="!ready" @click="$emit('enter')">開啟工作台</button>
        </nav>
      </template>
      <template v-else>
        <div class="brand-lockup">
          <img
            class="brand-icon"
            src="/quantgems-finengine-icon.png"
            alt="QuantGems 財報引擎"
            width="40"
            height="40"
            decoding="async"
          />
          <span class="brand-title">
            <span class="brand-title__name">QuantGems®</span>
            <span class="brand-title__tag">財報引擎</span>
          </span>
        </div>
        <nav class="topnav" aria-label="頁面導覽">
          <a class="home-link" :href="MAIN_SITE_URL" target="_blank" rel="noopener noreferrer">
            <span class="home-link__full">QuantGems® 主站</span>
            <span class="home-link__short">主站</span>
          </a>
          <a href="#capabilities">核心能力</a>
          <a href="#workflow">解讀流程</a>
          <button type="button" class="screener-entry--desktop" :disabled="!ready" @click="$emit('goto-screener')">財務選股</button>
          <button type="button" :disabled="!ready" @click="$emit('enter')">開啟工作台</button>
        </nav>
      </template>
    </header>

    <div class="hero-stage">
      <div class="copy anim-rise">
        <p v-if="!isMobileUi" class="eyebrow">台股基本面情報 · 01</p>
        <p v-if="!isMobileUi" class="brand">QuantGems®</p>
        <h1 class="headline anim-rise anim-rise-delay-1">財報引擎</h1>
        <p class="lead anim-rise anim-rise-delay-2">
          不只是看數字，而是看見企業如何運轉。把季報切成可讀的切面——損益、資產負債、現金流，一次對齊。
        </p>
        <div class="hero-points anim-rise anim-rise-delay-2">
          <span>多期趨勢</span>
          <span>三表對照</span>
          <span>關鍵比率</span>
        </div>
        <div class="actions anim-rise anim-rise-delay-3">
          <button class="cta with-arrow" type="button" :disabled="!ready" @click="$emit('enter')">
            進入引擎 <span class="arrow">→</span>
          </button>
          <button class="ghost screener-entry--desktop" type="button" :disabled="!ready" @click="$emit('goto-screener')">
            財務選股
          </button>
          <button class="ghost" type="button" :disabled="!ready" @click="$emit('enter')">
            以台積電示範
          </button>
        </div>
      </div>

      <aside class="visual anim-rise anim-rise-delay-2" aria-hidden="true">
        <div class="facet-panel">
          <div class="facet-ring" />
          <div class="facet-inner">
            <span class="facet-label">財報切面</span>
            <ul class="ledger">
              <li><span>營收</span><i /><b>成長力</b></li>
              <li><span>毛利</span><i /><b>獲利率</b></li>
              <li class="on"><span>營業利益</span><i /><b>本業力</b></li>
              <li><span>淨利</span><i /><b>盈餘</b></li>
              <li><span>現金流</span><i /><b>現金力</b></li>
            </ul>
            <div class="facet-foot">
              <span>合併季報</span>
              <span>三表對齊</span>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <footer class="hero-foot muted anim-rise anim-rise-delay-3" v-if="stats">
      <span>{{ Number(stats.companies || 0).toLocaleString('zh-TW') }} 家公司</span>
      <span class="dot">·</span>
      <span>{{ Number(stats.income || 0).toLocaleString('zh-TW') }} 筆損益</span>
      <span class="dot">·</span>
      <span>最新 {{ periodText }}</span>
      <span class="foot-note">資料來源 · 公開資訊觀測站</span>
    </footer>
  </section>

  <section id="capabilities" class="content-section capabilities reveal-section">
    <div class="section-heading">
      <div>
        <p class="section-index">01 · 讀懂企業</p>
        <h2 class="display">一份財報，三個觀察角度</h2>
      </div>
      <p>將分散的會計科目重新排列成投資人真正需要的營運脈絡。</p>
    </div>

    <div class="statement-cards">
      <article class="statement-card income-card" style="--accent: #e8c98a; --accent-soft: rgba(212, 175, 110, 0.16)">
        <div class="card-top">
          <span class="card-no mono">01</span>
          <span class="card-code">損益表</span>
        </div>
        <h3>獲利的品質</h3>
        <p>從營收到淨利，追蹤毛利率、營益率與 EPS，辨認成長來自本業還是業外。</p>
        <ul>
          <li>營收與獲利趨勢</li>
          <li>核心費用結構</li>
          <li>每股盈餘變化</li>
        </ul>
      </article>

      <article class="statement-card balance-card" style="--accent: #d4a574; --accent-soft: rgba(212, 165, 116, 0.16)">
        <div class="card-top">
          <span class="card-no mono">02</span>
          <span class="card-code">資產負債</span>
        </div>
        <h3>體質的韌性</h3>
        <p>檢視資產配置、負債壓力與股東權益，理解企業承受景氣循環的能力。</p>
        <ul>
          <li>資產與負債結構</li>
          <li>流動性與償債力</li>
          <li>權益累積速度</li>
        </ul>
      </article>

      <article class="statement-card cash-card" style="--accent: #3ecf9a; --accent-soft: rgba(62, 207, 154, 0.16)">
        <div class="card-top">
          <span class="card-no mono">03</span>
          <span class="card-code">現金流量</span>
        </div>
        <h3>現金的方向</h3>
        <p>對照營業、投資與籌資現金流，判讀帳面獲利是否真正轉化為現金。</p>
        <ul>
          <li>營業現金含金量</li>
          <li>資本支出強度</li>
          <li>股利與融資動向</li>
        </ul>
      </article>
    </div>
  </section>

  <section id="workflow" class="content-section workflow reveal-section">
    <div class="workflow-copy">
      <p class="section-index">02 · 從資料到訊號</p>
      <h2 class="display">把複雜季報，縮成清楚的判讀順序</h2>
      <p class="workflow-lead">
        先看趨勢，再查結構，最後驗證現金。QuantGems 讓每一次財報研究都有一致的起點。
      </p>
      <button class="cta" type="button" :disabled="!ready" @click="$emit('enter')">
        用 2330 開始分析
      </button>
    </div>
    <ol class="steps">
      <li>
        <div class="step-head">
          <span class="step-no mono">01</span>
          <span class="step-mark display"><i>搜</i></span>
        </div>
        <div><b>搜尋公司</b><p>輸入股票代號或名稱，快速定位上市櫃公司。</p></div>
      </li>
      <li>
        <div class="step-head">
          <span class="step-no mono">02</span>
          <span class="step-mark display"><i>表</i></span>
        </div>
        <div><b>切換報表</b><p>損益、資產負債、現金流在同一工作區查看。</p></div>
      </li>
      <li>
        <div class="step-head">
          <span class="step-no mono">03</span>
          <span class="step-mark display"><i>比</i></span>
        </div>
        <div><b>比較多期</b><p>用趨勢與增減幅度，辨認結構性變化。</p></div>
      </li>
      <li>
        <div class="step-head">
          <span class="step-no mono">04</span>
          <span class="step-mark display"><i>觀</i></span>
        </div>
        <div><b>形成觀點</b><p>回到獲利、體質與現金，完成基本面判讀。</p></div>
      </li>
    </ol>
  </section>

  <section class="content-section data-section reveal-section">
    <div class="data-copy">
      <p class="section-index">03 · 資料涵蓋</p>
      <h2 class="display">不是範例資料，<br>是持續更新的台股財報庫。</h2>
    </div>
    <div class="data-metrics">
      <div><strong class="display">{{ Number(stats?.companies || 0).toLocaleString('zh-TW') }}</strong><span>涵蓋公司</span></div>
      <div><strong class="display">{{ Number(stats?.income || 0).toLocaleString('zh-TW') }}</strong><span>損益紀錄</span></div>
      <div><strong class="display">{{ fieldTotal ? fieldTotal.toLocaleString('zh-TW') : '—' }}</strong><span>涵蓋科目</span></div>
      <div><strong class="display">{{ periodText }}</strong><span>最新資料期別</span></div>
    </div>
  </section>

  <section class="final-cta reveal-section">
    <p>QuantGems® 財報引擎</p>
    <h2 class="display">數字很多，真正重要的是脈絡。</h2>
    <button class="cta" type="button" :disabled="!ready" @click="$emit('enter')">進入財報引擎</button>
  </section>

  <SiteFooter />
  </main>
</template>

<style scoped>
.hero {
  position: relative;
  min-height: 100vh;
  min-height: 100dvh;
  display: grid;
  grid-template-rows: auto 1fr auto;
  padding: clamp(1.25rem, 3.5vw, 2.75rem) clamp(1.25rem, 5vw, 4rem);
  overflow: hidden;
}

.hero-atmosphere {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 0;
}

.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(8px);
}

.g1 {
  width: 55vw;
  height: 55vw;
  max-width: 680px;
  max-height: 680px;
  right: -8%;
  top: -10%;
  background: radial-gradient(circle, rgba(212, 175, 110, 0.16), transparent 68%);
}

.g2 {
  width: 40vw;
  height: 40vw;
  max-width: 420px;
  max-height: 420px;
  left: -10%;
  bottom: 5%;
  background: radial-gradient(circle, rgba(212, 165, 116, 0.12), transparent 70%);
}

.grid-fade {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(232, 228, 220, 0.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(232, 228, 220, 0.035) 1px, transparent 1px);
  background-size: 72px 72px;
  mask-image: radial-gradient(ellipse 70% 60% at 70% 45%, #000 20%, transparent 75%);
  -webkit-mask-image: radial-gradient(ellipse 70% 60% at 70% 45%, #000 20%, transparent 75%);
}

.topbar,
.hero-stage,
.hero-foot {
  position: relative;
  z-index: 1;
}

.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.78rem;
  letter-spacing: 0.18em;
}

.topbar--mobile {
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 0.5rem;
  margin-bottom: 0.25rem;
}

.mobile-head__kicker {
  flex: 1 1 100%;
  margin: 0;
  padding: 0.5rem 0.65rem;
  font-family: var(--sans);
  font-size: 0.92rem;
  font-weight: 650;
  letter-spacing: 0.14em;
  color: var(--gold);
  background: linear-gradient(
    90deg,
    rgba(212, 175, 110, 0.16),
    rgba(212, 175, 110, 0.05)
  );
  border: 1px solid rgba(212, 175, 110, 0.22);
  border-radius: 8px;
}

.topnav--mobile {
  margin-left: auto;
}

.brand-lockup {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-icon {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  border-radius: 12px;
  object-fit: cover;
  display: block;
  background: #080f1c;
  border: 1px solid rgba(212, 175, 110, 0.28);
  box-shadow: inset 0 1px 0 rgba(255, 248, 230, 0.1);
}

.brand-title {
  display: flex;
  align-items: center;
  flex-wrap: nowrap;
  gap: 10px;
  font-family: var(--sans);
  font-size: 1.55rem;
  line-height: 1.2;
  letter-spacing: 0;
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

.topnav {
  display: flex;
  align-items: center;
  gap: 1.4rem;
}

.topnav a {
  position: relative;
  color: var(--muted);
  text-decoration: none;
  font-size: 0.76rem;
  letter-spacing: 0.08em;
  padding-bottom: 0.25rem;
  transition: color 0.2s;
}

.topnav a::after {
  content: '';
  position: absolute;
  left: 0;
  bottom: 0;
  width: 100%;
  height: 1px;
  background: var(--aqua);
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}

.topnav a:hover { color: var(--paper); }
.topnav a:hover::after { transform: scaleX(1); }

.topnav button {
  padding: 0.48rem 0.8rem;
  font-size: 0.74rem;
}


.hero-stage {
  display: grid;
  align-items: center;
  gap: clamp(2rem, 5vw, 4rem);
  width: min(1120px, 100%);
  margin: 0 auto;
  padding: clamp(1.5rem, 4vh, 3rem) 0;
}

@media (min-width: 900px) {
  .hero-stage {
    grid-template-columns: minmax(0, 1.05fr) minmax(280px, 0.85fr);
  }
}

.copy {
  min-width: 0;
}

.eyebrow {
  margin: 0 0 1rem;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  background: linear-gradient(90deg, #e8c98a, rgba(212, 175, 110, 0.55));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.brand {
  margin: 0;
  font-family: var(--sans);
  font-size: clamp(2.4rem, 5.5vw, 4.2rem);
  font-weight: 700;
  letter-spacing: 0.04em;
  line-height: 1.05;
  white-space: nowrap;
  color: #f7edd4;
  text-shadow: 0 1px 18px rgba(232, 201, 138, 0.18);
}

.headline {
  margin: 0.55rem 0 0;
  font-family: var(--sans);
  font-size: clamp(1.55rem, 3vw, 2.2rem);
  font-weight: 600;
  letter-spacing: 0.12em;
  background: linear-gradient(90deg, #e8c98a, #c9a56a 55%, rgba(232, 201, 138, 0.72));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.lead {
  margin: 1.25rem 0 0;
  max-width: 32ch;
  font-size: clamp(1rem, 1.5vw, 1.12rem);
  color: var(--paper-dim);
  line-height: 1.7;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  margin-top: 2rem;
}

.with-arrow .arrow {
  display: inline-block;
  margin-left: 0.3rem;
  transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}

.with-arrow:hover:not(:disabled) .arrow {
  transform: translateX(4px);
}

.hero-points {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
  margin-top: 1.25rem;
}

.hero-points span {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.35rem 0.7rem;
  border-radius: 999px;
  border: 1px solid rgba(212, 175, 110, 0.28);
  background: linear-gradient(165deg, rgba(212, 175, 110, 0.12), rgba(8, 15, 28, 0.55));
  box-shadow: inset 0 1px 0 rgba(255, 248, 230, 0.1);
  color: var(--paper-dim);
  font-size: 0.75rem;
  letter-spacing: 0.08em;
  transition: border-color 0.2s, color 0.2s;
}

.hero-points span::before {
  content: '';
  width: 5px;
  height: 5px;
  background: var(--aqua);
  transform: rotate(45deg);
  flex-shrink: 0;
}

.hero-points span:hover {
  border-color: rgba(212, 175, 110, 0.5);
  color: var(--paper);
}

.visual {
  display: none;
  justify-content: center;
}

@media (min-width: 900px) {
  .visual {
    display: flex;
  }
}

.facet-panel {
  position: relative;
  width: min(100%, 380px);
  aspect-ratio: 1 / 1.05;
  display: grid;
  place-items: center;
}

.facet-ring {
  position: absolute;
  inset: 0;
  clip-path: polygon(50% 0%, 100% 25%, 100% 75%, 50% 100%, 0% 75%, 0% 25%);
  background:
    linear-gradient(160deg, rgba(212, 175, 110, 0.18), transparent 55%),
    linear-gradient(320deg, rgba(232, 201, 138, 0.1), transparent 48%),
    rgba(8, 15, 28, 0.72);
  box-shadow:
    inset 0 0 0 1px rgba(212, 175, 110, 0.34),
    inset 0 1px 0 rgba(255, 248, 230, 0.12),
    0 18px 40px rgba(0, 0, 0, 0.35);
  animation: facetPulse 8s ease-in-out infinite;
}

.facet-inner {
  position: relative;
  width: 72%;
  padding: 0.2rem 0;
}

.facet-label {
  display: block;
  font-size: 0.95rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--aqua);
  margin-bottom: 1rem;
}

.ledger {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.7rem;
}

.ledger li {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: 0.65rem;
  font-size: 0.92rem;
  color: var(--paper-dim);
}

.ledger li i {
  height: 1px;
  background: linear-gradient(90deg, rgba(232, 228, 220, 0.28), transparent);
}

.ledger li b {
  font-family: var(--mono);
  font-weight: 500;
  font-size: 0.72rem;
  color: var(--muted);
}

.ledger li.on {
  color: var(--paper);
}

.ledger li.on span {
  color: var(--brass);
  font-weight: 600;
}

.ledger li.on b {
  color: var(--aqua);
}

.facet-foot {
  display: flex;
  justify-content: space-between;
  margin-top: 1.25rem;
  padding-top: 0.85rem;
  border-top: 1px solid var(--line);
  font-size: 0.72rem;
  color: var(--muted);
  letter-spacing: 0.06em;
}

.hero-foot {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  font-family: var(--mono);
  font-size: 0.78rem;
  letter-spacing: 0.02em;
  border-top: 1px solid var(--line);
  padding-top: 1rem;
  width: min(1120px, 100%);
  margin: 0 auto;
}

.dot { opacity: 0.45; }

.foot-note {
  margin-left: auto;
}

.content-section {
  position: relative;
  width: min(1120px, calc(100% - 2.5rem));
  margin: 0 auto;
  padding: clamp(5rem, 9vw, 8rem) 0;
}

.reveal-section {
  opacity: 0;
  transform: translateY(72px);
  filter: blur(5px);
  transition:
    opacity 0.85s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.85s cubic-bezier(0.22, 1, 0.36, 1),
    filter 0.75s ease;
  will-change: opacity, transform, filter;
}

.reveal-section.is-visible {
  opacity: 1;
  transform: translateY(0);
  filter: blur(0);
}

.reveal-section .statement-card,
.reveal-section .steps li,
.reveal-section .data-metrics > div {
  opacity: 0;
  transform: translateY(28px);
  transition:
    opacity 0.6s ease,
    transform 0.7s cubic-bezier(0.22, 1, 0.36, 1),
    border-color 0.25s ease,
    background 0.25s ease;
}

.reveal-section.is-visible .statement-card,
.reveal-section.is-visible .steps li,
.reveal-section.is-visible .data-metrics > div {
  opacity: 1;
  transform: translateY(0);
}

.reveal-section.is-visible .statement-card:nth-child(2),
.reveal-section.is-visible .steps li:nth-child(2),
.reveal-section.is-visible .data-metrics > div:nth-child(2) {
  transition-delay: 0.1s;
}

.reveal-section.is-visible .statement-card:nth-child(3),
.reveal-section.is-visible .steps li:nth-child(3),
.reveal-section.is-visible .data-metrics > div:nth-child(3) {
  transition-delay: 0.2s;
}

.reveal-section.is-visible .steps li:nth-child(4),
.reveal-section.is-visible .data-metrics > div:nth-child(4) {
  transition-delay: 0.3s;
}

.reveal-section.is-visible .statement-card:hover,
.reveal-section.is-visible .steps li:hover {
  transition-delay: 0s;
}

.reveal-section.is-visible .statement-card:hover {
  transform: translateY(-5px);
}

.reveal-section.is-visible .steps li:hover {
  transform: translateY(-4px);
}

.workflow.reveal-section.is-visible .steps li:nth-child(2):hover,
.workflow.reveal-section.is-visible .steps li:nth-child(4):hover {
  transform: translateY(calc(1.25rem - 4px));
}

.section-heading {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(260px, 0.7fr);
  align-items: end;
  gap: 3rem;
  margin-bottom: 3rem;
}

.section-index {
  margin: 0 0 1rem;
  color: var(--aqua);
  font-size: 1rem;
  font-weight: 500;
  letter-spacing: 0.08em;
}

.section-heading h2,
.workflow h2,
.data-copy h2,
.final-cta h2 {
  margin: 0;
  font-size: clamp(2rem, 4vw, 3.6rem);
  line-height: 1.12;
  letter-spacing: -0.03em;
}

.section-heading > p {
  margin: 0;
  color: var(--paper-dim);
  line-height: 1.8;
}

.capabilities {
  border-bottom: 1px solid var(--line);
}

.statement-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.statement-card {
  --accent: var(--aqua);
  --accent-soft: rgba(212, 175, 110, 0.16);
  position: relative;
  min-height: 390px;
  padding: 2rem;
  border-right: 1px solid var(--line);
  overflow: hidden;
  transition:
    opacity 0.6s ease,
    transform 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    background 0.3s ease;
}

.statement-card:last-child { border-right: 0; }

.statement-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 2px;
  background: linear-gradient(90deg, var(--accent), transparent 70%);
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 0.4s cubic-bezier(0.22, 1, 0.36, 1);
}

.statement-card::after {
  content: '';
  position: absolute;
  width: 180px;
  height: 180px;
  right: -75px;
  bottom: -75px;
  transform: rotate(45deg);
  border: 1px solid var(--accent-soft);
  transition: border-color 0.3s ease, transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}

.statement-card:hover {
  background:
    radial-gradient(340px 240px at 85% 100%, var(--accent-soft), transparent 70%),
    rgba(12, 15, 22, 0.5);
  transform: translateY(-5px);
}

.statement-card:hover::before {
  transform: scaleX(1);
}

.statement-card:hover::after {
  transform: rotate(45deg) scale(1.12);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--muted);
  font-size: 1.05rem;
  letter-spacing: 0.06em;
}

.card-no {
  color: var(--accent);
  font-size: 1.2rem;
  font-weight: 600;
}

.card-code {
  font-size: 1.05rem;
  font-weight: 500;
}

.statement-card h3 {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  margin: 4.5rem 0 1rem;
  font-family: var(--display);
  font-size: 1.65rem;
}

.statement-card h3::before {
  content: '';
  width: 8px;
  height: 8px;
  background: var(--accent);
  transform: rotate(45deg);
  flex-shrink: 0;
}

.statement-card > p {
  margin: 0;
  min-height: 5.4em;
  color: var(--paper-dim);
  line-height: 1.8;
}

.statement-card ul {
  list-style: none;
  margin: 1.8rem 0 0;
  padding: 1.2rem 0 0;
  border-top: 1px solid var(--line);
  color: var(--muted);
  font-size: 0.82rem;
}

.statement-card li {
  margin-top: 0.45rem;
  transition: color 0.2s;
}

.statement-card:hover li {
  color: var(--paper-dim);
}

.statement-card li::before {
  content: '—';
  margin-right: 0.55rem;
  color: var(--accent);
}

.workflow {
  display: grid;
  grid-template-columns: minmax(0, 0.9fr) minmax(380px, 1.1fr);
  gap: clamp(3rem, 8vw, 7rem);
  align-items: center;
}

.workflow-lead {
  margin: 1.5rem 0 2rem;
  max-width: 38ch;
  color: var(--paper-dim);
  line-height: 1.8;
}

.steps {
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.9rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.steps li {
  position: relative;
  min-height: 210px;
  padding: 1.25rem;
  border: 1px solid var(--line);
  background:
    linear-gradient(145deg, rgba(212, 175, 110, 0.08), transparent 55%),
    rgba(12, 15, 22, 0.72);
  overflow: hidden;
  transition:
    opacity 0.6s ease,
    transform 0.25s ease,
    border-color 0.25s ease,
    background 0.25s ease;
}

.steps li:nth-child(2),
.steps li:nth-child(3) {
  background:
    linear-gradient(145deg, rgba(212, 165, 116, 0.09), transparent 58%),
    rgba(12, 15, 22, 0.72);
}

.steps li:nth-child(2),
.steps li:nth-child(4) {
  transform: translateY(1.25rem);
}

.workflow.reveal-section.is-visible .steps li:nth-child(2),
.workflow.reveal-section.is-visible .steps li:nth-child(4) {
  transform: translateY(1.25rem);
}

.steps li:hover {
  transform: translateY(-4px);
  border-color: rgba(212, 175, 110, 0.4);
  background:
    linear-gradient(145deg, rgba(212, 175, 110, 0.14), transparent 60%),
    rgba(14, 18, 26, 0.92);
}

.steps li:nth-child(2):hover,
.steps li:nth-child(4):hover {
  transform: translateY(calc(1.25rem - 4px));
}

.steps li::after {
  content: '';
  position: absolute;
  right: -34px;
  bottom: -45px;
  width: 105px;
  height: 105px;
  border: 1px solid rgba(212, 175, 110, 0.15);
  transform: rotate(45deg);
}

.steps li:nth-child(2)::after,
.steps li:nth-child(3)::after {
  border-color: rgba(212, 165, 116, 0.2);
}

.step-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 1.5rem;
}

.step-no {
  color: var(--aqua);
  font-size: 1.35rem;
  font-weight: 600;
  line-height: 1;
  letter-spacing: 0.04em;
}

.steps li:nth-child(2) .step-no,
.steps li:nth-child(3) .step-no {
  color: var(--brass);
}

.step-mark {
  display: grid;
  place-items: center;
  width: 2.6rem;
  height: 2.6rem;
  border: 1px solid rgba(212, 175, 110, 0.3);
  color: var(--aqua);
  font-size: 1rem;
  transform: rotate(45deg);
}

.step-mark i {
  font-style: normal;
  transform: rotate(-45deg);
}

.steps li:nth-child(2) .step-mark,
.steps li:nth-child(3) .step-mark {
  color: var(--brass);
  border-color: rgba(212, 165, 116, 0.35);
}

.steps b {
  font-family: var(--display);
  font-size: 1.15rem;
  letter-spacing: 0.03em;
  font-weight: 600;
}

.steps p {
  margin: 0.55rem 0 0;
  color: var(--muted);
  font-size: 0.86rem;
  line-height: 1.7;
}

.data-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4rem;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.data-metrics {
  display: grid;
  grid-template-columns: 1fr 1fr;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
}

.data-metrics > div {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-height: 150px;
  padding: 1.25rem;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  transition:
    opacity 0.6s ease,
    transform 0.7s cubic-bezier(0.22, 1, 0.36, 1),
    background 0.25s ease;
}

.data-metrics > div:hover {
  background: rgba(212, 175, 110, 0.05);
}

.data-metrics strong {
  color: var(--aqua);
  font-size: clamp(1.6rem, 3vw, 2.5rem);
  letter-spacing: -0.02em;
}

.data-metrics > div:nth-child(2n) strong {
  color: var(--brass);
}

.data-metrics span {
  margin-top: 0.4rem;
  color: var(--muted);
  font-size: 0.78rem;
  letter-spacing: 0.08em;
}

.final-cta {
  position: relative;
  width: min(1120px, calc(100% - 2.5rem));
  margin: 0 auto;
  padding: clamp(6rem, 12vw, 10rem) 1rem;
  text-align: center;
  overflow: hidden;
}

.final-cta::before,
.final-cta::after {
  content: '';
  position: absolute;
  left: 50%;
  top: 50%;
  border: 1px solid rgba(212, 175, 110, 0.12);
  pointer-events: none;
}

.final-cta::before {
  width: 520px;
  height: 520px;
  animation: diamondSpin 60s linear infinite;
}

.final-cta::after {
  width: 380px;
  height: 380px;
  border-color: rgba(212, 165, 116, 0.12);
  animation: diamondSpin 45s linear infinite reverse;
}

@keyframes diamondSpin {
  from { transform: translate(-50%, -50%) rotate(45deg); }
  to { transform: translate(-50%, -50%) rotate(405deg); }
}

.final-cta p {
  color: var(--aqua);
  font-size: 1rem;
  font-weight: 500;
  letter-spacing: 0.08em;
}

.final-cta h2 {
  position: relative;
  margin: 1.2rem auto 2rem;
  max-width: 17ch;
}

@media (max-width: 899px) {
  .topnav a:not(.home-link) { display: none; }

  .brand {
    white-space: normal;
    font-size: clamp(2.1rem, 10vw, 3.2rem);
  }

  .lead {
    max-width: 36ch;
  }

  .section-heading,
  .workflow,
  .data-section {
    grid-template-columns: 1fr;
  }

  .statement-cards {
    grid-template-columns: 1fr;
  }

  .statement-card {
    min-height: auto;
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }

  .statement-card:last-child { border-bottom: 0; }
  .statement-card h3 { margin-top: 2.5rem; }
  .statement-card > p { min-height: auto; }

  .steps li:nth-child(2),
  .steps li:nth-child(4) {
    transform: none;
  }

  .steps li:nth-child(2):hover,
  .steps li:nth-child(4):hover {
    transform: translateY(-4px);
  }
}

@media (max-width: 767px) {
  .screener-entry--desktop {
    display: none !important;
  }

  .topbar:not(.topbar--mobile) {
    gap: 0.5rem;
    align-items: flex-start;
  }

  .topbar:not(.topbar--mobile) .topnav {
    display: flex;
    gap: 0.55rem;
    flex-shrink: 0;
  }

  .topbar:not(.topbar--mobile) .topnav a:not(.home-link) { display: none; }

  .topnav button {
    min-height: 44px;
    padding: 0.55rem 0.85rem;
    font-size: 0.78rem;
    letter-spacing: 0.04em;
  }

  .topbar:not(.topbar--mobile) .brand-title__name { display: none; }

  .topbar--mobile + .hero-stage .headline {
    margin-top: 0.15rem;
  }
}

@media (max-width: 560px) {
  .brand-icon {
    width: 36px;
    height: 36px;
    border-radius: 10px;
  }

  .brand-title {
    font-size: 1.15rem;
    gap: 8px;
  }

  .hero-points {
    gap: 0.45rem;
  }

  .actions {
    flex-direction: column;
    align-items: stretch;
  }

  .actions button {
    min-height: 48px;
    width: 100%;
  }

  .foot-note { width: 100%; margin: 0.3rem 0 0; }
  .content-section { width: min(100% - 2rem, 1120px); }
  .data-metrics { grid-template-columns: 1fr; }
  .steps { grid-template-columns: 1fr; }
}

@media (prefers-reduced-motion: reduce) {
  .reveal-section,
  .reveal-section .statement-card,
  .reveal-section .steps li,
  .reveal-section .data-metrics > div {
    opacity: 1;
    transform: none;
    filter: none;
    transition: none;
  }

  .final-cta::before,
  .final-cta::after {
    animation: none;
  }
}
</style>
