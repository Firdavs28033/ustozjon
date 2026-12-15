// @ts-check
import vueI18n from '@intlify/eslint-plugin-vue-i18n'
import withNuxt from './.nuxt/eslint.config.mjs'

export default withNuxt(
  ...vueI18n.configs.recommended,
  {
    settings: { 'vue-i18n': { localeDir: './i18n/locales/*.json', messageSyntaxVersion: '^11.0.0' } },
    rules: {
      // No user-facing literal strings in templates (CLAUDE.md, AC1-6).
      '@intlify/vue-i18n/no-raw-text': ['error', { ignorePattern: '^[\\s✓✕·:–—−↑↓▸▾⠿◆›+-]+$' }],
      '@intlify/vue-i18n/no-missing-keys': 'error',
      '@intlify/vue-i18n/no-v-html': 'error',
      // Forbid v-html everywhere (SECURITY T4).
      'vue/no-v-html': 'error',
      'vue/multi-word-component-names': 'off',
      'vue/max-attributes-per-line': 'off',
      'vue/singleline-html-element-content-newline': 'off',
      'vue/html-self-closing': 'off',
    },
  },
  { ignores: ['.nuxt/**', '.output/**', 'playwright-report/**', 'test-results/**'] },
)
