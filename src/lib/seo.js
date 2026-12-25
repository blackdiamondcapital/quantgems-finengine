export const SITE_URL = 'https://fs.quantgems.com'

export const PAGE_SEO = {
  landing: {
    path: '/',
    title: '台股財報查詢與三大報表分析｜QuantGems® 財報引擎',
    description:
      'QuantGems® 財報引擎查詢上市櫃損益表、資產負債表、現金流量與 ROE、毛利率、負債比，比較單季與累計趨勢。僅供研究參考。',
    h1: 'QuantGems® 財報引擎：台股三大財報與基本面選股',
    intro:
      '把公開資訊觀測站的季報整理成可讀切面：損益、資產負債、現金流與關鍵財務比率。免寫程式即可比較多期趨勢，並用 ROE、毛利率、負債比等條件做基本面選股。',
  },
  engine: {
    path: '/financial-statements',
    title: '台股三大財報查詢｜損益、資產負債、現金流 - QuantGems®',
    description:
      '查詢台股上市櫃公司損益表、資產負債表、現金流量表與財務比率，以表格與趨勢圖比較單季、累計與多期變化。QuantGems® 財報引擎，僅供研究參考。',
    h1: '台股三大財報查詢',
    intro:
      '輸入股票代號即可查看損益、資產負債、現金流量與財務比率。支援單季／累計切換，以及多期趨勢圖。',
  },
  screener: {
    path: '/financial-screener',
    title: '台股基本面選股｜ROE、毛利率、負債比篩選 - QuantGems®',
    description:
      '依市場、產業、ROE、ROA、毛利率、負債比、流動比、本益比與殖利率篩選台股，快速建立基本面研究清單。QuantGems® 財報引擎。',
    h1: '台股基本面選股',
    intro:
      '用獲利能力、財務體質與估值條件篩出台股名單，點進個股即可對照三大財報。',
  },
}

export const PAGE_FAQS = {
  landing: [
    [
      'QuantGems 財報引擎可以查哪些報表？',
      '可查台股上市、上櫃公司的損益表、資產負債表、現金流量表，以及 ROE、ROA、毛利率、負債比等財務比率，並比較單季與累計。',
    ],
    [
      '和主站選股有什麼不同？',
      '主站（www.quantgems.com）偏技術面、籌碼與策略回測；財報引擎（fs.quantgems.com）專做三大報表與基本面選股。同一組 QuantGems® 帳號可登入。',
    ],
    [
      '資料從哪裡來？是否為投資建議？',
      '財報資料整理自公開資訊觀測站等公開來源。內容僅供研究參考，不構成買賣建議，亦不保證獲利。',
    ],
  ],
  engine: [
    [
      '如何查詢某檔股票的財報？',
      '在財報查詢頁搜尋代號或公司名，或開啟 /stock/2330 這類個股網址，即可查看該公司三大報表與比率。',
    ],
    [
      '單季和累計差在哪？',
      '單季看當季獲利與費用；累計看年初至今。兩者可切換，避免把四季加總與單季數字混在一起。',
    ],
  ],
  screener: [
    [
      '基本面選股支援哪些條件？',
      '可依市場、產業與 ROE、ROA、毛利率、營業利益率、負債比、流動比、本益比、殖利率等篩選，再點進個股看完整財報。',
    ],
    [
      '手機可以使用財務選股嗎？',
      '完整條件卡建議用桌機。手機可先查個股三大報表；桌機再開基本面選股。',
    ],
  ],
}

function setMeta(selector, attribute, value) {
  const node = document.head.querySelector(selector)
  if (node) node.setAttribute(attribute, value)
}

export function cleanStockCode(raw) {
  return String(raw || '')
    .trim()
    .toUpperCase()
    .replace(/\.(TW|TWO)$/i, '')
    .replace(/[^0-9A-Z]/g, '')
}

export function stockPath(code) {
  const c = cleanStockCode(code)
  return c ? `/stock/${encodeURIComponent(c)}` : PAGE_SEO.engine.path
}

export function stockSeo(code, name) {
  const c = cleanStockCode(code) || '台股'
  const label = name ? `${c} ${name}` : c
  return {
    path: stockPath(c),
    title: `${label}｜三大財報與財務比率 - QuantGems® 財報引擎`,
    description: `查詢${label}損益表、資產負債表、現金流量表與 ROE、毛利率、負債比等財務比率，比較單季與累計趨勢。QuantGems® 財報引擎，僅供研究參考。`,
    h1: `${label} 三大財報`,
    intro: `檢視 ${label} 的獲利品質、財務體質與現金流方向，並可切換單季／累計與多期趨勢。`,
  }
}

export function resolveViewFromLocation() {
  if (typeof window === 'undefined') return 'landing'
  const path = window.location.pathname.replace(/\/+$/, '') || '/'
  const params = new URLSearchParams(window.location.search)

  if (path.startsWith('/stock/')) return 'engine'
  if (path === '/financial-screener' || params.get('view') === 'screener') return 'screener'
  if (path === '/financial-statements' || params.get('view') === 'engine') return 'engine'
  return 'landing'
}

export function stockCodeFromLocation() {
  if (typeof window === 'undefined') return ''
  const path = window.location.pathname.replace(/\/+$/, '') || '/'
  if (path.startsWith('/stock/')) {
    return cleanStockCode(decodeURIComponent(path.slice('/stock/'.length).split('/')[0] || ''))
  }
  return cleanStockCode(new URLSearchParams(window.location.search).get('symbol') || '')
}

export function pagePath(view, code) {
  if (view === 'engine' && code) return stockPath(code)
  return PAGE_SEO[view]?.path || PAGE_SEO.landing.path
}

export function updatePageSeo(view, { code, name } = {}) {
  if (typeof document === 'undefined') return
  const seo = view === 'engine' && code ? stockSeo(code, name) : PAGE_SEO[view] || PAGE_SEO.landing
  const canonicalUrl = `${SITE_URL}${seo.path}`

  document.title = seo.title
  setMeta('meta[name="description"]', 'content', seo.description)
  setMeta('meta[name="application-name"]', 'content', 'QuantGems® 財報引擎')
  setMeta('meta[property="og:site_name"]', 'content', 'QuantGems® 財報引擎')
  setMeta('meta[property="og:title"]', 'content', seo.title)
  setMeta('meta[property="og:description"]', 'content', seo.description)
  setMeta('meta[property="og:url"]', 'content', canonicalUrl)
  setMeta('meta[name="twitter:title"]', 'content', seo.title)
  setMeta('meta[name="twitter:description"]', 'content', seo.description)
  setMeta('link[rel="canonical"]', 'href', canonicalUrl)
  setMeta('link[rel="alternate"][hreflang="zh-Hant"]', 'href', canonicalUrl)
  setMeta('link[rel="alternate"][hreflang="x-default"]', 'href', canonicalUrl)
}

export function escHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

export function buildCrawlerMainHtml(view, extra = {}) {
  const seo = extra.stock ? extra.stock : PAGE_SEO[view] || PAGE_SEO.landing
  const faqs = extra.faqs || PAGE_FAQS[view] || PAGE_FAQS.landing
  const faqHtml = faqs
    .map(([q, a]) => `<h2>${escHtml(q)}</h2><p>${escHtml(a)}</p>`)
    .join('\n')
  return `
      <main>
        <nav aria-label="Breadcrumb">
          <ol>
            <li><a href="/">財報引擎</a></li>
            ${view !== 'landing' ? `<li aria-current="page">${escHtml(seo.h1)}</li>` : ''}
          </ol>
        </nav>
        <h1>${escHtml(seo.h1)}</h1>
        <p>${escHtml(seo.intro)}</p>
        <nav aria-label="財報引擎功能">
          <a href="/financial-statements">台股三大財報查詢</a>
          <a href="/financial-screener">台股基本面選股</a>
          <a href="https://www.quantgems.com/">QuantGems® 主站</a>
          <a href="https://www.quantgems.com/pricing">訂閱方案</a>
        </nav>
        ${faqHtml}
        <p>內容僅供研究參考，非投資建議。</p>
      </main>`
}
