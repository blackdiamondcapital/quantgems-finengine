/** 表頭期別：累計模式用「1–9月」等，比「Q3 累計」好懂 */
export function displayPeriodLabel(periodValue, apiLabel, { cumulative = false } = {}) {
  if (!cumulative) return apiLabel || String(periodValue || '')

  const p = String(periodValue || '')
  if (p.length >= 6 && /^\d{6}$/.test(p)) {
    const y = p.slice(0, 4)
    const q = parseInt(p.slice(4, 6), 10)
    if (q === 1) return `${y} Q1`
    if (q === 2) return `${y} 1–6月`
    if (q === 3) return `${y} 1–9月`
    if (q === 4) return `${y} 全年`
  }
  return apiLabel || p
}