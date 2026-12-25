<script setup>
import { MAIN_SITE_URL, PRICING_URL, WARRANT_URL } from '../lib/siteLinks'

const year = new Date().getFullYear()
</script>

<template>
  <footer class="site-footer">
    <div class="site-footer__inner">
      <div class="site-footer__brand">
        <p class="site-footer__kicker">QuantGems®</p>
        <h2 class="site-footer__title">財報引擎</h2>
        <p class="site-footer__lead">台股三大財報與基本面選股，僅供研究參考，不構成投資建議。</p>
      </div>

      <nav class="site-footer__nav" aria-label="頁尾導覽">
        <div class="site-footer__col">
          <p class="site-footer__label">本站</p>
          <ul>
            <li><a href="/">財報引擎首頁</a></li>
            <li><a href="/financial-statements">三大財報查詢</a></li>
            <li><a href="/financial-screener">基本面選股</a></li>
            <li><a href="/stock/2330">2330 台積電財報</a></li>
            <li><a :href="PRICING_URL" target="_blank" rel="noopener noreferrer">訂閱方案</a></li>
          </ul>
        </div>
        <div class="site-footer__col">
          <p class="site-footer__label">生態系</p>
          <ul>
            <li>
              <a :href="MAIN_SITE_URL" target="_blank" rel="noopener noreferrer">
                QuantGems® 主站
              </a>
            </li>
            <li>
              <a :href="WARRANT_URL" target="_blank" rel="noopener noreferrer">權證引擎</a>
            </li>
            <li>
              <a href="https://prob.quantgems.com/" target="_blank" rel="noopener noreferrer">歷史漲跌機率</a>
            </li>
            <li>
              <a href="https://portfolio.quantgems.com/" target="_blank" rel="noopener noreferrer">效率前緣</a>
            </li>
          </ul>
        </div>
        <div class="site-footer__col">
          <p class="site-footer__label">聯絡</p>
          <ul>
            <li>
              <a href="mailto:contact@quantgems.com">contact@quantgems.com</a>
            </li>
            <li>
              <a
                href="https://www.facebook.com/profile.php?id=61554132953038"
                target="_blank"
                rel="noopener noreferrer"
              >Facebook</a>
            </li>
            <li>
              <a
                href="https://www.youtube.com/@bdcapitals168"
                target="_blank"
                rel="noopener noreferrer"
              >YouTube</a>
            </li>
          </ul>
        </div>
      </nav>
    </div>

    <div class="site-footer__bottom">
      <p>© {{ year }} QuantGems® · Black Diamond Financial Technology</p>
      <div class="site-footer__legal">
        <a :href="`${MAIN_SITE_URL}#terms`" target="_blank" rel="noopener noreferrer">服務條款</a>
        <a :href="`${MAIN_SITE_URL}#privacy`" target="_blank" rel="noopener noreferrer">隱私政策</a>
        <a :href="`${MAIN_SITE_URL}#disclaimer`" target="_blank" rel="noopener noreferrer">免責聲明</a>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.site-footer {
  margin-top: clamp(2.5rem, 6vw, 4rem);
  padding:
    clamp(2rem, 4vw, 3rem)
    clamp(1.25rem, 5vw, 4rem)
    calc(1.5rem + env(safe-area-inset-bottom));
  border-top: 1px solid rgba(212, 175, 110, 0.22);
  background:
    linear-gradient(180deg, rgba(30, 41, 59, 0.35) 0%, rgba(8, 15, 28, 0.96) 48%);
}

.site-footer__inner {
  width: min(1120px, 100%);
  margin: 0 auto;
  display: grid;
  gap: 2rem;
}

@media (min-width: 860px) {
  .site-footer__inner {
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 1.4fr);
    gap: 3rem;
    align-items: start;
  }
}

.site-footer__kicker {
  margin: 0 0 0.35rem;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  background: linear-gradient(90deg, #e8c98a, rgba(212, 175, 110, 0.55));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.site-footer__title {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 700;
  letter-spacing: 0.1em;
  color: #f7edd4;
}

.site-footer__lead {
  margin: 0.7rem 0 0;
  max-width: 34ch;
  font-size: 0.86rem;
  line-height: 1.65;
  color: rgba(232, 201, 138, 0.72);
}

.site-footer__nav {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.25rem 1rem;
}

.site-footer__label {
  margin: 0 0 0.65rem;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.18em;
  color: #c9a56a;
}

.site-footer__col ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.45rem;
}

.site-footer__col a {
  color: rgba(244, 230, 196, 0.88);
  text-decoration: none;
  font-size: 0.86rem;
  letter-spacing: 0.02em;
}

.site-footer__col a:hover {
  color: #e8c98a;
}

.site-footer__bottom {
  width: min(1120px, 100%);
  margin: 1.75rem auto 0;
  padding-top: 1.1rem;
  border-top: 1px solid rgba(212, 175, 110, 0.16);
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 1.25rem;
  justify-content: space-between;
  align-items: center;
}

.site-footer__bottom p {
  margin: 0;
  font-size: 0.72rem;
  letter-spacing: 0.04em;
  color: rgba(232, 201, 138, 0.5);
}

.site-footer__legal {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 1rem;
}

.site-footer__legal a {
  font-size: 0.72rem;
  letter-spacing: 0.04em;
  color: rgba(232, 201, 138, 0.62);
  text-decoration: none;
}

.site-footer__legal a:hover {
  color: #e8c98a;
}

@media (max-width: 640px) {
  .site-footer__nav {
    grid-template-columns: 1fr 1fr;
  }
  .site-footer__col:last-child {
    grid-column: 1 / -1;
  }
}
</style>
