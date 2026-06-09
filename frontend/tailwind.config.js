/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        ink: "var(--c-ink)",
        panel: "var(--c-panel)",
        line: "var(--c-line)",
        muted: "var(--c-muted)",
        fg: "var(--c-fg)",
        // 朱砂批改红 —— 全站强调色（沿用 brand 令牌名，旧用法自动换肤）
        brand: "var(--c-accent)",
        "brand-dim": "var(--c-accent-dim)",
        seal: "var(--c-accent)",
      },
      fontFamily: {
        // 衬线学术体：标题 / 数字 / 印章
        serif: [
          "Fraunces", "Noto Serif SC", "Songti SC", "STSong", "Georgia", "serif",
        ],
        // 正文 / UI
        sans: [
          "Noto Sans SC", "PingFang SC", "Hiragino Sans GB",
          "Microsoft YaHei", "system-ui", "sans-serif",
        ],
        mono: ["Fraunces", "SF Mono", "ui-monospace", "Menlo", "monospace"],
      },
      boxShadow: {
        // 纸面投影：贴近印刷品的浅而暖
        soft: "0 1px 0 rgba(60,50,40,0.04), 0 10px 30px -18px rgba(60,45,35,0.35)",
        seal: "0 1px 2px rgba(150,40,30,0.25)",
      },
      borderRadius: {
        DEFAULT: "4px",
      },
    },
  },
  plugins: [],
};
