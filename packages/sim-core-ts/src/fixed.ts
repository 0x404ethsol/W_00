export const FP_SCALE = 1000;

export function toFixed(value: number): number {
  return Math.round(value * FP_SCALE);
}

export function fromFixed(value: number): number {
  return value / FP_SCALE;
}

export function addFixed(a: number, b: number): number {
  return (a | 0) + (b | 0);
}

export function subFixed(a: number, b: number): number {
  return (a | 0) - (b | 0);
}

export function mulFixed(a: number, b: number): number {
  return Math.trunc(((a | 0) * (b | 0)) / FP_SCALE);
}

export function divFixed(a: number, b: number): number {
  if (b === 0) return 0;
  return Math.trunc(((a | 0) * FP_SCALE) / (b | 0));
}

