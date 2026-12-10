/**
 * 视口是不是「手机档」（≤899px）。
 *
 * 为什么要一个 JS 侧的判断，而不是全靠 CSS 媒体查询：
 * 有几件事 CSS 做不到 —— 底部导航要整块挂载/卸载（不是隐藏，否则焦点与读屏仍会撞上），
 * 知识库页要知道「现在该显示列表还是详情」，练习页要知道配置栏是不是浮起来的。
 *
 * 899 而不是 768：项目在 ≤999 已把条目列表浮层化（styles/app.css），
 * 900–999 这一段是「窄桌面窗口」，侧栏仍是可拖的列，不该换成手机形态。
 * 手机横屏（例如 844×390）落在 899 以下，同样按手机处理 —— 那时底部导航也仍然成立。
 *
 * 模块级单例（与 useLayout / useUi 同一套路，总纲 §3：不引 Pinia）：
 * 十几个组件各建一个 MediaQueryList 既浪费，也会在断点上来回抖动时各自不同步。
 */
import { readonly, ref } from 'vue'

/** 与 styles/mobile.css 里的 `@media (max-width: 899px)` 必须一致 */
export const MOBILE_QUERY = '(max-width: 899px)'

const supported =
  typeof window !== 'undefined' && typeof window.matchMedia === 'function'
const mql = supported ? window.matchMedia(MOBILE_QUERY) : null

const mobile = ref(mql ? mql.matches : false)

if (mql) {
  const sync = (event) => {
    mobile.value = event.matches
  }
  // Safari 13 只有旧的 addListener；两个都试一遍，都没有就退化成「首帧值」
  if (typeof mql.addEventListener === 'function') mql.addEventListener('change', sync)
  else if (typeof mql.addListener === 'function') mql.addListener(sync)
}

/** 只读 ref：断点由窗口决定，组件不该自己改它 */
export function useMobile() {
  return readonly(mobile)
}

/** 给事件回调/守卫用的即时值（不参与渲染依赖时用它，省一次订阅） */
export function isMobileNow() {
  return mobile.value
}
