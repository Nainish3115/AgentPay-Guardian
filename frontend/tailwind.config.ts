import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17212b",
        steel: "#516071",
        mint: "#2d8f73",
        amber: "#b7791f",
        rose: "#b42318",
        panel: "#f7f8fa"
      }
    }
  },
  plugins: [],
};

export default config;

