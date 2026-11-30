/** 手機閱讀：各報表只留最精簡科目（桌機仍用 emphasis） */
const MOBILE_ESSENTIAL = {
  income: new Set([
    'Revenue',
    'GrossProfitFromOperations',
    'ProfitLossFromOperatingActivities',
    'ProfitLoss',
    'BasicEarningsLossPerShareTotal',
  ]),
  balance: new Set(['Assets', 'Liabilities', 'Equity', 'CashAndCashEquivalents']),
  cashflow: new Set([
    'NetCashFlowsFromUsedInOperatingActivities',
    'NetCashFlowsFromUsedInInvestingActivities',
    'NetCashFlowsFromUsedInFinancingActivities',
  ]),
  ratios: new Set(['gross_margin', 'roe', 'current_ratio', 'debt_ratio']),
  combined: new Set([
    'Revenue',
    'ProfitLoss',
    'Assets',
    'Equity',
    'NetCashFlowsFromUsedInOperatingActivities',
    'gross_margin',
    'roe',
  ]),
}

export function isMobileEssentialKey(kind, key) {
  const set = MOBILE_ESSENTIAL[kind] || MOBILE_ESSENTIAL.income
  return set.has(key)
}