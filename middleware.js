import { next } from '@vercel/edge'
import { SITE_URL, buildCrawlerMainHtml, cleanStockCode, stockSeo } from './src/lib/seo.js'

export const config = {
  matcher: ['/stock/:path*'],
}

function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function injectMeta(html, seo, canonicalUrl) {
  let out = html.replace(/<title>[^<]*<\/title>/i, `<title>${esc(seo.title)}</title>`)
  out = out.replace(
    /(<meta[^>]+name="description"[^>]+content=")[^"]*(")/i,
    `$1${esc(seo.description)}$2`,
  )
  out = out.replace(/(<meta[^>]+property="og:title"[^>]+content=")[^"]*(")/i, `$1${esc(seo.title)}$2`)
  out = out.replace(
    /(<meta[^>]+property="og:description"[^>]+content=")[^"]*(")/i,
    `$1${esc(seo.description)}$2`,
  )
  out = out.replace(/(<meta[^>]+property="og:url"[^>]+content=")[^"]*(")/i, `$1${esc(canonicalUrl)}$2`)
  out = out.replace(/(<meta[^>]+name="twitter:title"[^>]+content=")[^"]*(")/i, `$1${esc(seo.title)}$2`)
  out = out.replace(
    /(<meta[^>]+name="twitter:description"[^>]+content=")[^"]*(")/i,
    `$1${esc(seo.description)}$2`,
  )
  out = out.replace(/(<link[^>]+rel="canonical"[^>]+href=")[^"]*(")/i, `$1${esc(canonicalUrl)}$2`)
  if (out.includes('<div id="app"></div>') && seo.h1) {
    out = out.replace(
      '<div id="app"></div>',
      `<div id="app">${buildCrawlerMainHtml('engine', { stock: seo })}</div>`,
    )
  }
  return out
}

async function fetchJson(url, ms = 4500) {
  const ac = new AbortController()
  const timer = setTimeout(() => ac.abort(), ms)
  try {
    const r = await fetch(url, { headers: { Accept: 'application/json' }, signal: ac.signal })
    if (!r.ok) return null
    return await r.json()
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}

export default async function middleware(request) {
  const url = new URL(request.url)
  const path = url.pathname.replace(/\/+$/, '') || '/'
  const code = cleanStockCode(decodeURIComponent(path.slice('/stock/'.length).split('/')[0] || ''))
  if (!code) return next()

  const json = await fetchJson(`${url.origin}/api/reports/${encodeURIComponent(code)}/overview`)
  const name = String(json?.symbol?.label || json?.symbol?.short_name || json?.symbol?.name || '').trim()
  const seo = stockSeo(code, name)
  const canonicalUrl = `${SITE_URL}${seo.path}`

  const shell = await fetch(new URL('/index.html', request.url)).catch(() => null)
  if (!shell?.ok) return next()
  const html = injectMeta(await shell.text(), seo, canonicalUrl)
  return new Response(html, {
    status: 200,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'public, max-age=0, s-maxage=300, stale-while-revalidate=3600',
    },
  })
}
