import { MONTHS } from "./copy";

const whole = new Intl.NumberFormat("en-US");

export const int = (n: number): string => whole.format(n);
export const money = (dollars: number): string => `$${dollars.toFixed(2)}`;
export const cents = (c: number): string => money(c / 100);
export const clock = (minuteOfDay: number): string => {
  const m = ((minuteOfDay % 1440) + 1440) % 1440;
  return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
};
export const monthName = (month: number): string => MONTHS[month - 1] ?? "";
export const percent = (points: number, digits: number): string => `${points.toFixed(digits)}%`;
