export interface DeterministicRng {
  seed: string;
  next(): number;
  nextInt(maxExclusive: number): number;
}

function seedState(seed: string): number {
  let state = 0x811c9dc5;
  const input = String(seed || "frontline");
  for (let i = 0; i < input.length; i += 1) {
    state ^= input.charCodeAt(i);
    state = Math.imul(state, 0x01000193) >>> 0;
  }
  if (state === 0) {
    state = 0x9e3779b9;
  }
  return state >>> 0;
}

export function createDeterministicRng(seed: string): DeterministicRng {
  let state = seedState(seed);
  return {
    seed,
    next() {
      state ^= state << 13;
      state ^= state >>> 17;
      state ^= state << 5;
      return (state >>> 0) / 4294967296;
    },
    nextInt(maxExclusive: number) {
      if (maxExclusive <= 1) return 0;
      return Math.floor(this.next() * maxExclusive);
    },
  };
}

