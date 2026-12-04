/**
 * 模型服务商的「官网一手信息」（2026-12-04 核对 DeepSeek 官方文档）。
 *
 * 这里只放**展示用的说明**，不放默认配置：默认值在 backend/app/services/prefs.py，
 * 因为它是真的会被调用链读到的（不是文案）。分成两处的原因是：
 * - 默认值要跟着后端一起版本化，写进 settings.json；
 * - 说明随官网变化，改文案不该动配置文件结构。
 *
 * 来源：https://api-docs.deepseek.com/zh-cn/quick_start/pricing
 *      https://api-docs.deepseek.com/zh-cn/ （base_url 两种写法）
 * 事实：deepseek-flash = DeepSeek-V4.1-Flash-1017；deepseek-v4-pro = DeepSeek-V4-Pro-0813；
 *      两者都是 1M 上下文、最大 384K 输出、默认思考模式；
 *      旧名 deepseek-chat / deepseek-reasoner 已于 2026-07-24 弃用。
 */
export const PROVIDER_FACTS = {
  deepseek: {
    keyUrl: 'https://platform.deepseek.com/api_keys',
    docsUrl: 'https://api-docs.deepseek.com/zh-cn/quick_start/pricing',
    fallbackBaseUrl: 'https://api.deepseek.com',
    placeholder: 'https://api.deepseek.com',
    models: {
      'deepseek-flash': {
        title: 'V4.1 Flash',
        tags: ['1M 上下文', '384K 输出', '思考'],
      },
      'deepseek-v4-pro': {
        title: 'V4 Pro',
        tags: ['1M 上下文', '384K 输出', '思考'],
      },
      'deepseek-chat': {
        title: '旧模型名',
        tags: ['已弃用'],
      },
      'deepseek-reasoner': {
        title: '旧模型名',
        tags: ['已弃用'],
      },
    },
  },
  custom: {
    keyUrl: '',
    docsUrl: '',
    fallbackBaseUrl: '',
    placeholder: 'https://your-gateway/v1',
    models: {},
  },
}

export function factsOf(pid) {
  return PROVIDER_FACTS[pid] || {
    keyUrl: '',
    docsUrl: '',
    fallbackBaseUrl: '',
    placeholder: 'https://your-gateway/v1',
    models: {},
  }
}

/** 某个模型名对应的说明；认不出就给空对象（不编造能力） */
export function modelFact(pid, model) {
  return factsOf(pid).models[model] || null
}
