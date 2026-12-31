const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;
const names = ["bg", "fg", "card", "muted", "border", "primary", "accent", "sidebar", "danger"];

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: Object.fromEntries(names.map((n) => [n, token(n)])),
      fontFamily: { sans: ['"Public Sans"', "system-ui", "sans-serif"] },
    },
  },
};
