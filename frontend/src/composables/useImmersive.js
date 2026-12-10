/**
 * 沉浸模式（手机档）：答题时把底部导航收起来，把 64px 还给题目。
 *
 * 为什么不是「页面自己藏一下」：底部导航挂在外壳里（App.vue），练习页碰不到它。
 * 但「什么时候该收」只有练习页知道（相位变成 answering、交卷出结果）。
 * 于是分两边：页面调 `setImmersive(true/false)` 表达意图，外壳负责怎么收、怎么叫回来。
 *
 * 三个状态，别混：
 *   wanted —— 页面请求沉浸（答题中）。结果页必须置回 false，否则人停在结果页却没有导航。
 *   peek   —— 用户用手势临时唤出（滑上来盖住内容，几秒后自己收回）。
 *   tucked —— 真正的「收起来」= wanted 且没被唤出。外壳按它决定导航在不在屏幕外。
 *
 * 唤出是**盖上去**而不是把内容挤下去：答题时正在读题，导航一出现就重排 64px
 * 会让人丢行。所以浮起态的导航是 `position: fixed`，滑上来压在内容之上。
 */
import { computed, ref } from 'vue'

/** 唤出后多久自动收回：够点一格，又不至于一直占着 */
const PEEK_MS = 4500
/** 首次进入时那句「上滑显示导航」停留时间 */
const HINT_MS = 2800

const wanted = ref(false)
const peek = ref(false)
const hint = ref(false)

let peekTimer = null
let hintTimer = null

function clearPeekTimer() {
  if (peekTimer) {
    clearTimeout(peekTimer)
    peekTimer = null
  }
}

function clearHintTimer() {
  if (hintTimer) {
    clearTimeout(hintTimer)
    hintTimer = null
  }
}

const tucked = computed(() => wanted.value && !peek.value)

/** 页面侧：答题开始 true，交卷出结果 / 离开页面 false */
function setImmersive(on) {
  if (on === wanted.value) return
  if (on) {
    wanted.value = true
    hint.value = true
    clearHintTimer()
    hintTimer = setTimeout(() => {
      hint.value = false
      hintTimer = null
    }, HINT_MS)
    return
  }
  // 退出时三个一起复位：留着 peek 会让下次进答题直接看到导航浮在上面
  wanted.value = false
  peek.value = false
  hint.value = false
  clearPeekTimer()
  clearHintTimer()
}

/** 手势 / 点按唤出。已经浮着就不重复计时（否则每碰一下都续命，永远收不回去） */
function reveal() {
  if (!wanted.value || peek.value) return
  peek.value = true
  hint.value = false
  clearHintTimer()
  clearPeekTimer()
  peekTimer = setTimeout(() => {
    peek.value = false
    peekTimer = null
  }, PEEK_MS)
}

/** 主动收回（点导航某一格跳页时用，跳完立刻收干净） */
function conceal() {
  if (!peek.value) return
  peek.value = false
  clearPeekTimer()
}

export function useImmersive() {
  return { wanted, peek, hint, tucked, setImmersive, reveal, conceal }
}
