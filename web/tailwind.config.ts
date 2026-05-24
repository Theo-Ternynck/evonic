import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        evonik: {
          purple: "#7A1E8B",
          teal: "#009999",
          dark: "#1a1a2e",
        },
      },
    },
  },
  plugins: [],
};

export default config;
