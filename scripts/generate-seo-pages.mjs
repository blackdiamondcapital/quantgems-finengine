import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import {
  PAGE_FAQS,
  PAGE_SEO,
  SITE_URL,
  buildCrawlerMainHtml,
} from '../src/lib/seo.js'

const distDir = resolve(process.cwd(), 'dist')
const indexPath = resolve(distDir, 'index.html')

const pages = [
  { file: 'index.html', view: 'landing', type: 'WebPage' },
  { file: 'financial-statements.html', view: 'engine', type: 'WebPage' },
  { file: 'financial-screener.html', view: 'screener', type: 'CollectionPage' },
]

function replaceMeta(html, selector, value) {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const pattern = new RegExp(`(<meta[^>]+${escaped}[^>]+content=")[^"]*(")`, 'i')
  return html.replace(pattern, `$1${value}$2`)
}

function replaceLink(html, relation, hreflang, value) {
  const language = hreflang ? `[^>]+hreflang="${hreflang}"` : ''
  const pattern = new RegExp(`(<link[^>]+rel="${relation}"${language}[^>]+href=")[^"]*(")`, 'i')
  return html.replace(pattern, `$1${value}$2`)
}

function injectAppHtml(html, inner) {
  if (!html.includes('id="app"')) return html
  return html.replace(/<div id="app"><\/div>/i, `<div id="app">${inner}</div>`)
}

function jsonLd(page, origin, seo) {
  const url = `${origin}${seo.path}`
  const faqs = PAGE_FAQS[page.view] || []
  const graph = [
    {
      '@type': page.type,
      '@id': `${url}#webpage`,
      url,
      name: seo.title,
      headline: seo.h1,
      description: seo.description,
      inLanguage: 'zh-Hant',
      isPartOf: { '@id': `${origin}/#website` },
    },
    {
      '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: 'QuantGems® 財報引擎', item: `${origin}/` },
        ...(page.view === 'landing'
          ? []
          : [{ '@type': 'ListItem', position: 2, name: seo.h1, item: url }]),
      ],
    },
  ]
  if (faqs.length) {
    graph.push({
      '@type': 'FAQPage',
      mainEntity: faqs.map(([q, a]) => ({
        '@type': 'Question',
        name: q,
        acceptedAnswer: { '@type': 'Answer', text: a },
      })),
    })
  }
  return { '@context': 'https://schema.org', '@graph': graph }
}

function applyPage(baseHtml, origin, page) {
  const seo = PAGE_SEO[page.view]
  const url = `${origin}${seo.path}`
  let html = baseHtml.replace(/<title>[^<]*<\/title>/i, `<title>${seo.title}</title>`)
  html = replaceMeta(html, 'name="description"', seo.description)
  html = replaceMeta(html, 'property="og:title"', seo.title)
  html = replaceMeta(html, 'property="og:description"', seo.description)
  html = replaceMeta(html, 'property="og:url"', url)
  html = replaceMeta(html, 'property="og:site_name"', 'QuantGems® 財報引擎')
  html = replaceMeta(html, 'name="application-name"', 'QuantGems® 財報引擎')
  html = replaceMeta(html, 'name="twitter:title"', seo.title)
  html = replaceMeta(html, 'name="twitter:description"', seo.description)
  html = replaceLink(html, 'canonical', '', url)
  html = replaceLink(html, 'alternate', 'zh-Hant', url)
  html = replaceLink(html, 'alternate', 'x-default', url)
  html = injectAppHtml(html, buildCrawlerMainHtml(page.view))
  html = html.replace(
    '</head>',
    `    <script type="application/ld+json">${JSON.stringify(jsonLd(page, origin, seo))}</script>\n  </head>`,
  )
  return html
}

const baseHtml = await readFile(indexPath, 'utf8')
const originMatch = baseHtml.match(/<link rel="canonical" href="([^"]+)"/i)
const origin = originMatch ? new URL(originMatch[1]).origin : SITE_URL

await mkdir(distDir, { recursive: true })

for (const page of pages) {
  const html = applyPage(baseHtml, origin, page)
  await writeFile(resolve(distDir, page.file), html)
}

console.log(`Generated ${pages.length} SEO hubs. Sitemap is served live at /sitemap.xml.`)
