export const brl = (value: number) =>
  value.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });

export const num = (value: number, digits = 0) =>
  value.toLocaleString("pt-BR", { maximumFractionDigits: digits, minimumFractionDigits: digits });

export const meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

export function scoreTone(score: number) {
  if (score >= 70) return "good";
  if (score >= 40) return "mid";
  return "bad";
}
