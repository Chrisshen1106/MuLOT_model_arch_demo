import { createApp } from 'vue'
import { createI18n } from 'vue-i18n'
import 'katex/dist/katex.min.css'
import './style.css'
import './stage-details.css'
import App from './App.vue'
import { messages } from './messages'

const saved = localStorage.getItem('mulot-locale')
const i18n = createI18n({
  legacy: false,
  locale: saved === 'en' ? 'en' : 'zh-TW',
  fallbackLocale: 'en',
  messages,
})

createApp(App).use(i18n).mount('#app')
