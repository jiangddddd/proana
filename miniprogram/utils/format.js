function money(value, currency = "¥") {
  const number = Number(value || 0);
  return `${currency}${number.toLocaleString("zh-CN", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0
  })}`;
}

function signedMoney(value, currency = "¥") {
  const number = Number(value || 0);
  const prefix = number >= 0 ? "+" : "-";
  return `${prefix}${money(Math.abs(number), currency)}`;
}

function percent(value) {
  const number = Number(value || 0);
  const prefix = number > 0 ? "+" : "";
  return `${prefix}${number.toFixed(2)}%`;
}

module.exports = {
  money,
  percent,
  signedMoney
};
