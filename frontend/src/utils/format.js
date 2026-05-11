const currencyFormatter = new Intl.NumberFormat("zh-CN", {
  style: "currency",
  currency: "CNY",
  maximumFractionDigits: 2
});

const numberFormatter = new Intl.NumberFormat("zh-CN", {
  maximumFractionDigits: 2
});

const currencyFormatterCache = new Map();

export function getCurrencyFormatter(currency = "CNY") {
  if (!currencyFormatterCache.has(currency)) {
    currencyFormatterCache.set(
      currency,
      new Intl.NumberFormat("zh-CN", {
        style: "currency",
        currency,
        maximumFractionDigits: 2
      })
    );
  }
  return currencyFormatterCache.get(currency);
}

export function formatCurrencyByCode(value = 0, currency = "CNY") {
  const n = Number(value || 0);
  const sign = n < 0 ? "-" : "";
  const abs = Math.abs(n);
  const formatted = getCurrencyFormatter(currency).format(abs);
  if (currency === "USD") {
    const numPart = formatted.replace(/^US\$\s*/, "").trim();
    return `${sign}$${numPart}`;
  }
  return `${sign}${formatted}`;
}

export function formatCurrency(value = 0) {
  return formatCurrencyByCode(Number(value || 0), "CNY");
}

export function formatSignedCurrency(value = 0) {
  const amount = Number(value || 0);
  if (amount > 0) return `+${formatCurrency(amount)}`;
  if (amount < 0) return `-${formatCurrency(Math.abs(amount))}`;
  return formatCurrency(0);
}

export function formatSignedCurrencyByCode(value = 0, currency = "CNY") {
  const amount = Number(value || 0);
  if (amount > 0) return `+${formatCurrencyByCode(amount, currency)}`;
  if (amount < 0) return `-${formatCurrencyByCode(Math.abs(amount), currency)}`;
  return formatCurrencyByCode(0, currency);
}

export function formatNumber(value = 0) {
  return numberFormatter.format(Number(value || 0));
}

export function formatPercent(value = 0) {
  return `${(Number(value || 0) * 100).toFixed(2)}%`;
}

export function formatPercentNumber(value = 0) {
  return `${Number(value || 0).toFixed(2)}%`;
}

export function formatDate(value) {
  if (!value) return "--";
  return new Date(value).toLocaleDateString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit"
  });
}

export function signClass(value = 0) {
  if (Number(value) > 0) return "is-positive";
  if (Number(value) < 0) return "is-negative";
  return "";
}

export function formatRelativeTime(value) {
  if (!value) return "--";
  const target = new Date(value).getTime();
  const diff = Date.now() - target;
  const minute = 60 * 1000;
  const hour = 60 * minute;
  const day = 24 * hour;

  if (diff < minute) return "刚刚";
  if (diff < hour) return `${Math.floor(diff / minute)} 分钟前`;
  if (diff < day) return `${Math.floor(diff / hour)} 小时前`;
  if (diff < day * 7) return `${Math.floor(diff / day)} 天前`;
  return formatDate(value);
}
