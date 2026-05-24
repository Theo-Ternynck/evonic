import type { SearchCriteria, ScenarioPayload } from "./api";

function textLines(value: string): string[] {
  return value
    .split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
}

export function parseMarkets(text: string): { country_or_region: string; tons_per_year: number }[] {
  if (!text.trim()) return [];
  return text.split(",").flatMap((part) => {
    const trimmed = part.trim();
    if (!trimmed) return [];
    const [region, tons] = trimmed.split(":").map((s) => s.trim());
    const country = region || trimmed;
    const volume = tons ? Number.parseFloat(tons) : 500;
    if (!country || Number.isNaN(volume) || volume <= 0) return [];
    return [{ country_or_region: country, tons_per_year: volume }];
  });
}

export function toScenarioPayload(values: SearchCriteria): ScenarioPayload {
  const slug = values.title
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .slice(0, 40);
  return {
    scenario_id: `search_${slug || "custom"}_${Date.now()}`,
    title: values.title.trim(),
    product_need: values.product_need.trim(),
    specifications: textLines(values.specifications),
    target_species: values.target_species.trim() || undefined,
    target_markets: parseMarkets(values.target_markets),
    constraints: textLines(values.constraints),
  };
}
