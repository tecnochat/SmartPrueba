import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          primary: "#14162B",
          secondary: "#20233C",
          tertiary: "#262A45",
          hover: "#303558",
        },
        green: {
          400: "#4ADE80",
          500: "#22C55E",
          600: "#16A34A",
          700: "#15803D",
        },
        surface: {
          card: "#262A45",
          hover: "#303558",
          border: "#3A4065",
          separator: "#2E3354",
        },
        text: {
          primary: "#FFFFFF",
          secondary: "#B8BED8",
          disabled: "#7D84A8",
        },
        input: {
          bg: "#232744",
          border: "#383F67",
          placeholder: "#7F87B2",
        },
        btn: {
          secondary: "#2D3254",
          "secondary-hover": "#383F67",
          "secondary-text": "#D5D8F3",
        },
      },
      backgroundImage: {
        "gradient-primary": "linear-gradient(90deg, #22C55E 0%, #4ADE80 100%)",
      },
      boxShadow: {
        main: "0px 8px 24px rgba(0, 0, 0, 0.35)",
      },
    },
  },
  plugins: [],
};

export default config;
