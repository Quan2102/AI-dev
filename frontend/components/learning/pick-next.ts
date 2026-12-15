import type { Recommendation } from "@/lib/types";

export type Option = { workspaceId: string; recommendation: Recommendation };

const ORDER: Recommendation["kind"][] = ["review", "diagnose", "develop", "refresh"];

/** Compare the first item of each workspace by the order the server uses inside one. */
export function pickNext(options: Option[]): Option | undefined {
  const key = ({ recommendation: { kind, score, assessed_at } }: Option) => [
    ORDER.indexOf(kind),
    kind === "refresh" ? 0 : (score ?? 0),
    assessed_at ? Date.parse(assessed_at) : 0,
  ];
  return options.toSorted((a, b) => {
    const [left, right] = [key(a), key(b)];
    const index = left.findIndex((value, position) => value !== right[position]);
    return index < 0 ? 0 : left[index]! - right[index]!;
  })[0];
}
