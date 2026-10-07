import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Background hierarchy
        "bg-base": "#050810",
        "bg-surface": "#0a0f1e",
        "bg-elevated": "#0f1629",
        "bg-card": "#131d35",
        "bg-hover": "#1a2440",

        // Borders
        "border-subtle": "#1e2d4a",
        "border-dim": "#253554",
        "border-bright": "#2d4470",

        // Text
        "text-primary": "#e8edf5",
        "text-secondary": "#8fa3bf",
        "text-muted": "#4a6180",
        "text-dim": "#2d4460",

        // Semantic — Allow/Secure/Healthy
        "guardian-green": "#00d68f",
        "guardian-green-dim": "#004d33",
        "guardian-green-glow": "#00d68f33",

        // Semantic — Deny/Blocked/Critical
        "guardian-red": "#ff4757",
        "guardian-red-dim": "#4d0012",
        "guardian-red-glow": "#ff475733",

        // Semantic — Human Approval / Warning
        "guardian-amber": "#ffa726",
        "guardian-amber-dim": "#4d2e00",
        "guardian-amber-glow": "#ffa72633",

        // Semantic — AI / Policy / RAG / System
        "guardian-blue": "#00b4ff",
        "guardian-blue-dim": "#003d56",
        "guardian-blue-glow": "#00b4ff33",

        // Semantic — Purple / Accent
        "guardian-purple": "#7c3aed",
        "guardian-purple-dim": "#2d0f5c",
        "guardian-purple-glow": "#7c3aed33",

        // Legacy (keep for compatibility)
        ink: "#17212b",
        steel: "#516071",
        mint: "#00d68f",
        amber: "#ffa726",
        rose: "#ff4757",
        panel: "#0a0f1e",
      },
      fontFamily: {
        sans: ["var(--font-montserrat)", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      backgroundImage: {
        "guardian-gradient": "linear-gradient(135deg, #050810 0%, #0a0f1e 50%, #050810 100%)",
        "card-gradient": "linear-gradient(135deg, #0f1629 0%, #131d35 100%)",
        "green-gradient": "linear-gradient(135deg, #00d68f22 0%, #004d3311 100%)",
        "red-gradient": "linear-gradient(135deg, #ff475722 0%, #4d001211 100%)",
        "amber-gradient": "linear-gradient(135deg, #ffa72622 0%, #4d2e0011 100%)",
        "blue-gradient": "linear-gradient(135deg, #00b4ff22 0%, #003d5611 100%)",
      },
      boxShadow: {
        "card": "0 1px 3px rgba(0,0,0,0.4), 0 0 0 1px rgba(30,45,74,0.5)",
        "card-hover": "0 4px 16px rgba(0,0,0,0.5), 0 0 0 1px rgba(45,68,112,0.6)",
        "green-glow": "0 0 20px rgba(0,214,143,0.15), 0 0 40px rgba(0,214,143,0.05)",
        "red-glow": "0 0 20px rgba(255,71,87,0.15), 0 0 40px rgba(255,71,87,0.05)",
        "amber-glow": "0 0 20px rgba(255,167,38,0.15), 0 0 40px rgba(255,167,38,0.05)",
        "blue-glow": "0 0 20px rgba(0,180,255,0.15), 0 0 40px rgba(0,180,255,0.05)",
        "guardian": "0 0 60px rgba(0,180,255,0.1), 0 0 120px rgba(124,58,237,0.05)",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "spin-slow": "spin 8s linear infinite",
        "counter": "counter 1s ease-out forwards",
        "fadeIn": "fadeIn 0.5s ease-out",
        "slideUp": "slideUp 0.4s ease-out",
        "glow-pulse": "glowPulse 3s ease-in-out infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        glowPulse: {
          "0%, 100%": { opacity: "0.6" },
          "50%": { opacity: "1" },
        },
      },
    },
  },
  plugins: [],
};

export default config;
