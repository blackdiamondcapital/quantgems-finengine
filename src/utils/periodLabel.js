/**
 * 累計損益表頭：
 * - Q1／Q4 顯示「2025 Q1」「2025 Q4」（全年累計仍稱 Q4）
 * - Q2／Q3 顯示「2025 1-6月」「2025 1-9月」以區分累計區間
 */
export function displayPeriodLabel(periodValue, apiLabel, { cumulative = false } = {}) {
  if (!cumulative) return apiLabel || String(periodValue || '')

  const p = String(periodValue || '')
  if (p.length >= 6 && /^\d{6}$/.test(p)) {
    const y = p.slice(0, 4)
    const q = parseInt(p.slice(4, 6), 10)
    if (q === 1 || q === 4) return `${y} Q${q}`
    const ranges = { 2: '1-6', 3: '1-9' }
    const range = ranges[q]
    // 年與區間之間允許斷行，避免表頭被固定科目欄遮住
    if (range) return `${y}\u200b ${range}月`
  }
  return apiLabel || p
}

/** 概覽「最新」期別：202603 → 2026Q3 */
export function compactPeriodLabel(periodValue) {
  const p = String(periodValue || '')
  if (/^\d{6}$/.test(p)) {
    const y = p.slice(0, 4)
    const q = parseInt(p.slice(4, 6), 10)
    if (q >= 1 && q <= 4) return `${y}Q${q}`
  }
  return p
}
