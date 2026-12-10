/* 首屏防白闪：在 CSS 之前把主题写到 <html>。
 *
 * 为什么必须是一个外部文件而不是 index.html 里的内联脚本：
 * 桌面壳的 CSP 是 `script-src 'self'`（desktop/main.js），内联脚本会被直接拦掉，
 * 拦掉之后刷新就白闪一帧 —— 而白闪恰恰是这行的唯一目的。
 *
 * 读的键与 composables/useTheme.js 一致；缺省值与 tokens.css 的默认主题一致。 */
(function () {
  var root = document.documentElement

  /* 字号默认按设备给：触屏 + 最短边 ≥ 600（平板）给「大」，其余「标准」。
   * 与 `src/utils/fontDefault.js` 是同一套判据 —— 这个文件在打包之外，import 不了
   * 模块（CSP 只允许外部脚本，也不能内联），所以逻辑手抄一份。**改一处就要改另一处**。
   * 注意只在**本机没存过**时才这么算：存过就是用户自己选的，不能替他改。 */
  function deviceFont() {
    try {
      if (!window.matchMedia || !window.matchMedia('(pointer: coarse)').matches) return 'md'
      var w = window.innerWidth || (window.screen && window.screen.width) || 0
      var h = window.innerHeight || (window.screen && window.screen.height) || 0
      return Math.min(w, h) >= 600 ? 'lg' : 'md'
    } catch (err) {
      return 'md'
    }
  }

  try {
    var theme = localStorage.getItem('cairn.theme') || 'paper'
    var mode = localStorage.getItem('cairn.mode') || 'system'
    var font = localStorage.getItem('cairn.fs') || deviceFont()
    if (mode === 'system') {
      var dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
      mode = dark ? 'dark' : 'light'
    }
    root.setAttribute('data-theme', theme)
    root.setAttribute('data-mode', mode)
    root.setAttribute('data-fs', font)
  } catch (err) {
    /* 隐私模式 / 存储被禁：留 index.html 上的默认属性即可 */
  }
})()
