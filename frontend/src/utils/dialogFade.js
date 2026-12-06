/**
 * 让原生 `<dialog>` 关闭时也走一段淡出。
 *
 * 为什么需要：`dialog.close()` 会立刻把它从 top layer 摘掉，`app.css` 里那条
 * allow-discrete 过渡只对「打开」有效 —— 同一块面板打开是 140ms 淡入、关闭是一帧消失。
 * 这里先加 `.is-closing`（`app.css` 里把 opacity 归零、遮罩变透明），
 * 等那段过渡跑完再真的 `close()`。
 *
 * 三条入口都要过这里，否则「Esc 关得慢、点关闭关得快」：
 * Esc 与点遮罩走 `@cancel.prevent`，页面状态变化（父组件把 open 置 false）走 watch。
 *
 * 兜底计时器兜住两种情况：过渡被别处的样式改掉，以及系统要求减少动效
 * （时长归零时 transitionend 不一定来）。
 */

const FALLBACK_MS = 200

export function closeDialog(el) {
  if (!el || !el.open || el.dataset.closing === '1') return
  el.dataset.closing = '1'
  el.classList.add('is-closing')

  let done = false
  const finish = () => {
    if (done) return
    done = true
    el.classList.remove('is-closing')
    delete el.dataset.closing
    if (el.open) el.close()
  }

  el.addEventListener('transitionend', finish, { once: true })
  setTimeout(finish, FALLBACK_MS)
}
