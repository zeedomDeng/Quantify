/**
 * Format large numbers with Chinese units (万/亿)
 */
export function formatNumber(n: number | undefined | null): string {
  if (n === undefined || n === null) return '--';
  const abs = Math.abs(n);
  if (abs >= 1e8) {
    return (n / 1e8).toFixed(2) + '亿';
  }
  if (abs >= 1e4) {
    return (n / 1e4).toFixed(2) + '万';
  }
  return n.toFixed(2);
}

/**
 * Format number as percentage
 */
export function formatPercent(n: number | undefined | null): string {
  if (n === undefined || n === null) return '--';
  return (n >= 0 ? '+' : '') + n.toFixed(2) + '%';
}

/**
 * Format date string to YYYY-MM-DD
 */
export function formatDate(d: string | undefined | null): string {
  if (!d) return '--';
  const date = new Date(d);
  if (isNaN(date.getTime())) return d;
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}
