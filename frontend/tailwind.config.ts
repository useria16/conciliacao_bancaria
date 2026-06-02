import type { Config } from 'tailwindcss'

export default {
  content: [
    './components/**/*.{js,vue,ts}',
    './layouts/**/*.vue',
    './pages/**/*.vue',
    './app.vue',
  ],
  theme: {
    extend: {
      colors: {
        daxx: {
          cyan:   '#00C6FF',   // brand primary — logo color
          navy:   '#021343',   // dark background sections
          mid:    '#0D1B3E',   // slightly lighter navy
          light:  '#E8F9FF',   // tint suave do cyan
        },
      },
    },
  },
} satisfies Config
