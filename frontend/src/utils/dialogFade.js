/**
 * 让原生 `<dialog>` 关闭时也走一段淡出。
 *
 * 为什么需要：`dialog.close()` 会立刻把它从 top layer 摘掉，`app.css` 里那条
 * allow-discrete 过渡只对「打开」有效 —— 同一块面板打开是 140ms 淡入、关闭是一帧消失。
 * 这里先加 `.is-closing`（`app.css` 里把 opacity 归零、遮罩变透明），
 * 等那段过渡跑完再真的 `close()`。
 *
 * 四条入口都要过这里，否则「Esc 关得慢、点按钮关得快」：
 * Esc / 点遮罩 / 点「关闭」按钮 / 父组件把 open 置 false（走 watch）。
 *
 * 兜底计时器兜住两种情况：过渡被别处的样式改掉，以及系统要求减少动效
 * （时长归零时 transitionend 不一定来）。
 */

const FALLBACK_MS = 200

/** 正在淡出的窗口：`el → 中止函数`。200ms 内被重新打开时要能掐掉。 */
const pending = new WeakMap()

export function closeDialog(el) {
  if (!el || !el.open || el.dataset.closing === '1') return
  el.dataset.closing = '1'
  el.classList.add('is-closing')

  let done = false
  let timer = 0

  /** 收摊但**不**关窗：给「关到一半又点开」用 */
  const cancel = () => {
    if (done) return
    done = true
    clearTimeout(timer)
    el.removeEventListener('transitionend', onEnd)
    pending.delete(el)
    el.classList.remove('is-closing')
    delete el.dataset.closing
  }

  const finish = () => {
    if (done) return
    cancel()
    if (el.open) el.close()
  }

  /* 子元素（按钮、主题卡）自己的过渡会冒泡上来。不判 target 的话，
     任意一颗子元素先结束就会提前 finish —— 面板还在半透明时就被 close 掉，
     退场看着像「闪一下」。只认 el 自己的那次。 */
  const onEnd = (event) => {
    if (event.target === el) finish()
  }

  el.addEventListener('transitionend', onEnd)
  timer = setTimeout(finish, FALLBACK_MS)
  pending.set(el, cancel)
}

/**
 * 重新打开前收尾：把还在淡出的窗口恢复到「关着且不透明」。
 *
 * 不这么做的话，200ms 内「关掉又点开」会出两种错：窗口带着 `.is-closing`
 * 打开（透明但仍拦截点击），以及那个兜底计时器到点后把**新开的**窗口关掉。
 */
export function settleDialog(el) {
  if (!el) return
  const cancel = pending.get(el)
  if (cancel) {
    cancel()
    return
  }
  /* 兜一次「类还在、pending 没了」的残局（例如组件被强制卸载后重建） */
  if (el.dataset.closing === '1') {
    el.classList.remove('is-closing')
    delete el.dataset.closing
  }
}
