/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ['"Schibsted Grotesk Variable"', "system-ui", "sans-serif"] },
      colors: {
        scrub: { DEFAULT: "#0E4A4B", deep: "#0A3738", soft: "#DCEBEA" },
        porcelain: "#F3F6F5",
        ink: { DEFAULT: "#1B2626", soft: "#56625F" },
        line: "#DCE3E1",
        resin: { DEFAULT: "#D9901A", soft: "#FBEFD9", deep: "#9A6208" },
        ready: { DEFAULT: "#1F8A5B", soft: "#DDF1E7" },
        short: { DEFAULT: "#B83A4B", soft: "#F7E1E4" },
      },
    },
  },
  plugins: [],
};
