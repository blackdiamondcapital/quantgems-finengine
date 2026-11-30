/**
 * 累計損益表頭：
 * - Q1 仍顯示「2026 Q1」（首季不必寫 1-3月合計）
 * - Q2 起為「2026 1-6月合計」等（只顯示兩季時，各欄仍依該季對應區間命名）
 */
export function displayPeriodLabel(periodValue, apiLabel, { cumulative = false } = {}) {
  if (!cumulative) return apiLabel || String(periodValue || '')

  const p = String(periodValue || '')
  if (p.length >= 6 && /^\d{6}$/.test(p)) {
    const y = p.slice(0, 4)
    const q = parseInt(p.slice(4, 6), 10)
    if (q === 1) return `${y} Q1`
    const ranges = { 2: '1-6', 3: '1-9', 4: '1-12' }
    const range = ranges[q]
    // 年與區間之間允許斷行，避免表頭被固定科目欄遮住
    if (range) return `${y}\u200b ${range}月合計`
  }
  return apiLabel || p
}