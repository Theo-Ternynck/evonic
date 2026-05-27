import { proxyOrMock } from "../../_proxy";

export async function GET(request: Request) {
  return proxyOrMock(request, "/v1/challenges", () => ({
    challenges: [
      {
        id: "speocare_t60_supplier",
        title: "New supplier for SpeoCare T60",
        product_need: "Tributyrin product",
        specifications: ["Minimum 60 percent tributyrin content"],
        distribution: { US: 1000, EU: 500, India: 500, "South Africa": 100 },
      },
      {
        id: "phytogenic_eimeria_mix",
        title: "New supplier for phytogenic compounds targeting Eimeria",
        product_need: "Phytogenic feed additive with saponins targeting Eimeria",
        specifications: ["Standardised saponin content", "Suitable for broilers and layers"],
        distribution: { EU: 800, US: 400, Brazil: 300 },
      },
      {
        id: "post_weaning_diarrhea_combination",
        title: "Combination product for post-weaning diarrhea in piglets",
        product_need: "Organic acid and capsaicin combination for piglet gut health",
        specifications: ["Formic acid base", "Capsaicin component for palatability"],
        distribution: { EU: 600, US: 300, China: 500 },
      },
    ],
  }));
}
