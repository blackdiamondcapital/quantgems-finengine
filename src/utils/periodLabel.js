/** 累計損益：表頭統一「2026 1-9月合計」 */
export function displayPeriodLabel(periodValue, apiLabel, { cumulative = false } = {}) {
  if (!cumulative) return apiLabel || String(periodValue || '')

  const p = String(periodValue || '')
  if (p.length >= 6 && /^\d{6}$/.test(p)) {
    const y = p.slice(0, 4)
    const q = parseInt(p.slice(4, 6), 10)
    const ranges = { 1: '1-3', 2: '1-6', 3: '1-9', 4: '1-12' }
    const range = ranges[q]
    if (range) return `${y} ${range}月合計`
  }
  return apiLabel || p
}