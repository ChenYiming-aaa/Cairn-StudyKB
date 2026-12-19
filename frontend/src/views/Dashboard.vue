<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { api, friendlyMessage } from '../api/client'
import ContributionGraph from '../components/dashboard/ContributionGraph.vue'
import { recentLocalReading, DONE_THRESHOLD } from '../composables/useReading'
import { useUi } from '../composables/useUi'
import Button from '../ui/SpringButton.vue'
import Icon from '../ui/Icon.vue'
import Skeleton from '../ui/Loading.vue'

/**
 * 今日（/dashboard，画板 03）：知识库的「今天视图」。
 *
 * 第一屏先回答「现在做什么」—— 深绿动作横幅里两个并列任务（整理 / 复习）+
 * 右侧学习节奏；统计退到第二屏（学习记录热力图 + 分类分布 + 继续阅读）。
 * 数字全部来自 `/api/stats/today` 与 `/api/stats/heatmap`，前端不做二次统计；
 * 「继续阅读」读本机 `cairn.read.*` 的最近记录（不新增接口）。
 */
const router = useRouter()
const { openPaste, openItem } = useUi()

const loading = ref(true)
const error = ref('')
const today = ref(null)
const heatmap = ref(null)
const totalItems = ref(0)
const reading = ref([])

const dateText = computed(() => {
  const raw = today.value?.date
  if (!raw) return ''
  const d = new Date(`${raw}T12:00:00`)
  if (Number.isNaN(d.getTime())) return raw
  const wd = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][d.getDay()]
  return `${d.getMonth() + 1} 月 ${d.getDate()} 日 · ${wd}`
})

const accuracyText = computed(() => {
  const value = today.value?.accuracy_today
  return value === null || value === undefined ? '—' : `${Math.round(value * 100)}%`
})

const accuracyHint = computed(() => {
  const data = today.value
  if (!data) return ''
  if (!data.attempts_today) return '今天还没答题'
  const correct = Math.round(data.attempts_today * (data.accuracy_today || 0))
  return `今日 ${data.attempts_today} 次作答 · ${correct} 次答对`
})

const accuracyAllText = computed(() => {
  const data = today.value
  const value = data?.accuracy_all
  if (value === null || value === undefined) return '还没有作答记录'
  return `累计 ${Math.round(value * 100)}%（${data.attempts_all} 次）`
})

const streakHint = computed(() => {
  const data = today.value
  if (!data) return ''
  if (data.studied_today) return '今天已学'
  return (data.streak_days || 0) > 0 ? '今天还没动' : '今天整理或答题就记 1 天'
})

const categoryMax = computed(() =>
  Math.max(1, ...(today.value?.categories || []).map((c) => c.count))
)

/** 继续阅读只展示带标题的本机记录（旧记录没有标题时先不展示，不编一个） */
const readingItems = computed(() => reading.value.filter((r) => r?.title).slice(0, 3))

function readingMeta(item) {
  const pct = Math.round((item.progress || 0) * 100)
  const state = item.progress >= DONE_THRESHOLD ? '已读完' : `读到 ${pct}%`
  return `${item.category || '未分类'} · ${state}`
}

function openReading(item) {
  router.push('/')
  openItem(item.item_id)
}

function openCategory(name) {
  router.push({ path: '/', query: { category: name } })
}

function startPending() {
  router.push({ path: '/', query: { status: 'pending' } })
}

async function load() {
  loading.value = true
  error.value = ''
  const [main, heat, list] = await Promise.allSettled([
    api.statsToday(),
    api.statsHeatmap(),
    api.listItems({ page_size: 1 }),
  ])
  if (main.status === 'fulfilled') today.value = main.value
  else error.value = friendlyMessage(main.reason)
  heatmap.value = heat.status === 'fulfilled' ? heat.value : null
  totalItems.value = list.status === 'fulfilled' ? Number(list.value?.total || 0) : 0
  reading.value = recentLocalReading(3)
  loading.value = false
}

onMounted(load)
</script>

<template>
  <div class="dashboard">
    <header class="dash-head">
      <div class="dash-head-main">
        <p class="dash-kicker">今日 <span aria-hidden="true">/</span> {{ dateText || '今天' }}</p>
        <h1 class="dash-title">今天先做这两件事</h1>
      </div>
      <div class="dash-head-actions">
        <span class="dash-total">全库 {{ totalItems }} 条内容</span>
        <Button icon="plus" @click="openPaste()">采集内容</Button>
      </div>
    </header>

    <div v-if="loading" class="dash-loading" role="status" aria-label="正在加载今日">
      <div class="sk-hero">
        <Skeleton variant="text" width="32%" height="14px" :index="1" />
        <div class="sk-hero-cards">
          <Skeleton variant="block" height="132px" :index="1" />
          <Skeleton variant="block" height="132px" :index="2" />
        </div>
      </div>
      <div class="sk-side">
        <Skeleton variant="text" width="42%" height="14px" :index="3" />
        <Skeleton variant="text" width="62%" height="30px" :index="4" />
        <Skeleton variant="text" width="78%" height="10px" :index="5" />
      </div>
    </div>
    <p v-else-if="error" class="dash-error">{{ error }}</p>

    <template v-else-if="today">
      <!-- ① 第一屏：先回答「现在做什么」 -->
      <div class="stage-row">
        <section class="hero" aria-label="现在就可以开始">
          <div class="hero-head">
            <h2 class="hero-title">现在就可以开始</h2>
            <span class="hero-sum">
              {{ today.pending_total }} 条待整理 · {{ today.due_reviews }} 道到期
            </span>
          </div>

          <div class="hero-cards">
            <article class="hero-card">
              <div class="hero-card-top">
                <span class="hero-num">01</span>
                <h3 class="hero-name">整理</h3>
              </div>
              <p class="hero-big">
                {{ today.pending_total }} <small>条待整理</small>
              </p>
              <p class="hero-desc">把刚采集的网页和文件整理成可读的笔记</p>
              <button class="hero-btn" type="button" @click="startPending">
                {{ today.pending_total > 0 ? '开始整理' : '看全部内容' }}
              </button>
            </article>

            <article class="hero-card">
              <div class="hero-card-top">
                <span class="hero-num">02</span>
                <h3 class="hero-name">复习</h3>
              </div>
              <p class="hero-big">
                {{ today.due_reviews }} <small>道到期</small>
              </p>
              <p class="hero-desc">答错的明天回来，答对的往后推</p>
              <button class="hero-btn" type="button" @click="router.push('/review')">
                {{ today.due_reviews > 0 ? '开始复习' : '看错题本' }}
              </button>
            </article>
          </div>
        </section>

        <section class="rhythm-card" aria-label="学习节奏">
          <div class="card-head">
            <h2>学习节奏</h2>
            <span>近 7 天</span>
          </div>
          <div class="rhythm-cols">
            <div class="rhythm-col">
              <p class="rhythm-label">连续学习</p>
              <p class="rhythm-big">{{ today.streak_days }} <small>天</small></p>
              <p class="rhythm-hint">{{ streakHint }}</p>
            </div>
            <div class="rhythm-col">
              <p class="rhythm-label">今日正确率</p>
              <p class="rhythm-big">{{ accuracyText }}</p>
              <p class="rhythm-hint">{{ accuracyHint }}</p>
              <p class="rhythm-hint">{{ accuracyAllText }}</p>
            </div>
          </div>
          <p class="rhythm-note">有作答，或把一条内容整理好，都算今天学过一天。</p>
        </section>
      </div>

      <!-- ② 第二屏：学习记录 + 分类分布 -->
      <div class="board-row">
        <ContributionGraph :data="heatmap" class="dash-heat" />

        <section class="cat-card" aria-label="分类分布">
          <div class="card-head">
            <h2>分类分布</h2>
            <span>按内容条数</span>
          </div>
          <ul v-if="today.categories.length" class="cats">
            <li v-for="(cat, index) in today.categories" :key="cat.name">
              <button
                class="cat"
                type="button"
                :title="`去知识库看「${cat.name}」`"
                :aria-label="`去知识库看分类 ${cat.name}，${cat.count} 条`"
                @click="openCategory(cat.name)"
              >
                <span class="cat-name">{{ cat.name }}</span>
                <span class="cat-track">
                  <i
                    :class="`tone-${index % 5}`"
                    :style="{ width: `${Math.round((cat.count / categoryMax) * 100)}%` }"
                  />
                </span>
                <span class="cat-count">{{ cat.count }}</span>
              </button>
            </li>
          </ul>
          <p v-else class="card-note">还没有分类过的内容</p>
          <p class="card-note">分类由整理生成，可在内容详情里手改。</p>
        </section>
      </div>

      <!-- ③ 继续阅读：本机最近在读（最多 3 条），不新增接口 -->
      <section class="continue" aria-label="继续阅读">
        <div class="continue-head">
          <h2>继续阅读</h2>
          <button class="continue-all" type="button" @click="router.push('/')">
            全部内容 <span aria-hidden="true">→</span>
          </button>
        </div>
        <div v-if="readingItems.length" class="continue-cards">
          <button
            v-for="item in readingItems"
            :key="item.item_id"
            class="continue-card"
            type="button"
            @click="openReading(item)"
          >
            <span class="continue-title">{{ item.title }}</span>
            <span class="continue-meta">{{ readingMeta(item) }}</span>
            <span class="continue-bar" aria-hidden="true">
              <i :style="{ width: `${Math.max(4, Math.round((item.progress || 0) * 100))}%` }" />
            </span>
          </button>
        </div>
        <p v-else class="continue-empty">
          <Icon name="doc" :size="16" />
          还没有在读的内容。打开任意一条的「原文」读几段，这里就会记下读到哪。
        </p>
      </section>
    </template>
  </div>
</template>

<style scoped>
.dashboard {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-5) var(--space-8) var(--space-10);
  background: var(--c-bg-0);
}

/* ── 页头（画板 03）：kicker + 26px 主标题；右侧全库条数 + 采集内容 ── */
.dash-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-4);
  max-width: 1220px;
  margin: 0 auto var(--space-4);
}

.dash-kicker {
  margin: 0 0 6px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.dash-kicker span {
  margin: 0 4px;
  color: var(--c-text-3);
}

.dash-title {
  margin: 0;
  font-size: 26px;
  font-weight: 600;
  line-height: var(--lh-title);
  letter-spacing: var(--ls-title);
  color: var(--c-text-1);
}

.dash-head-actions {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  flex: none;
}

.dash-total {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.dash-error {
  max-width: 1220px;
  margin: var(--space-6) auto;
  font-size: var(--fs-sm);
  color: var(--c-danger-ink);
}

/* ── 第一屏：深绿动作横幅 + 学习节奏卡 ── */
.stage-row,
.board-row,
.continue {
  max-width: 1220px;
  margin-inline: auto;
}

.stage-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: var(--space-3);
}

.hero {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-5);
  border-radius: 20px;
  background: #23342e;
  color: #f4f1e8;
}

.hero-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-3);
}

.hero-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: var(--ls-title);
}

.hero-sum {
  font-size: var(--fs-xs);
  color: rgba(244, 241, 232, 0.72);
  font-variant-numeric: tabular-nums;
}

.hero-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}

.hero-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: var(--space-4);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(255, 255, 255, 0.09);
  min-width: 0;
}

.hero-card-top {
  display: flex;
  align-items: center;
  gap: 8px;
}

.hero-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  height: 20px;
  padding: 0 5px;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.12);
  color: rgba(244, 241, 232, 0.82);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
}

.hero-name {
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  color: rgba(244, 241, 232, 0.86);
}

.hero-big {
  margin: 4px 0 0;
  font-size: 34px;
  font-weight: 600;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}

.hero-big small {
  margin-left: 4px;
  font-size: var(--fs-sm);
  font-weight: 500;
  color: rgba(244, 241, 232, 0.78);
}

.hero-desc {
  margin: 0 0 6px;
  font-size: var(--fs-xs);
  line-height: 1.6;
  color: rgba(244, 241, 232, 0.68);
}

/* 深绿横幅里的白色动作按钮：每屏唯一的实心主按钮位置让给「开始整理 / 开始复习」 */
.hero-btn {
  align-self: flex-start;
  margin-top: auto;
  min-height: 34px;
  padding: 0 14px;
  border: 0;
  border-radius: 9px;
  background: #f6f5f1;
  color: #23342e;
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  font-weight: 600;
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}

.hero-btn:hover {
  background: #ffffff;
}

.hero-btn:focus-visible {
  outline: none;
  box-shadow: 0 0 0 2px #23342e, 0 0 0 4px #f6f5f1;
}

/* 学习节奏卡 */
.rhythm-card,
.cat-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-5);
  border: 1px solid var(--c-border);
  border-radius: 16px;
  background: var(--c-bg-1);
  min-width: 0;
}

.card-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2);
}

.card-head h2 {
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--c-text-1);
}

.card-head span {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.rhythm-cols {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
  margin-top: var(--space-1);
}

.rhythm-label {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.rhythm-big {
  margin: 4px 0;
  font-size: 32px;
  font-weight: 600;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
  color: var(--c-text-1);
}

.rhythm-big small {
  font-size: var(--fs-sm);
  font-weight: 500;
  color: var(--c-text-3);
}

.rhythm-hint {
  margin: 0;
  font-size: 11px;
  line-height: 1.55;
  color: var(--c-text-3);
}

.rhythm-note {
  margin: auto 0 0;
  padding-top: var(--space-2);
  border-top: 1px solid var(--c-border);
  font-size: var(--fs-xs);
  line-height: 1.6;
  color: var(--c-text-3);
}

/* ── 第二屏：学习记录（热力图）+ 分类分布 ── */
.board-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: var(--space-3);
  margin-top: var(--space-3);
  align-items: stretch;
}

.dash-heat {
  min-width: 0;
}

.board-row .dash-heat {
  grid-column: auto;
  height: 100%;
  border-radius: 16px;
}

.cats {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: var(--space-1) 0 0;
  padding: 0;
  list-style: none;
}

.cat {
  display: grid;
  grid-template-columns: 84px minmax(0, 1fr) 30px;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  min-height: 26px;
  padding: 0;
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  font: inherit;
  font-size: var(--fs-sm);
  text-align: left;
  cursor: pointer;
}

.cat:hover .cat-name {
  color: var(--c-primary-ink);
  text-decoration: underline;
}

.cat:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.cat-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--c-text-2);
}

.cat-track {
  height: 6px;
  border-radius: 999px;
  background: var(--c-bg-2);
  overflow: hidden;
}

.cat-track i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--c-primary);
}

.cat-track i.tone-0 { background: var(--c-warning); }
.cat-track i.tone-1 { background: var(--c-primary); }
.cat-track i.tone-2 { background: var(--c-primary); opacity: 0.72; }
.cat-track i.tone-3 { background: var(--c-primary); opacity: 0.5; }
.cat-track i.tone-4 { background: var(--c-text-3); opacity: 0.55; }

.cat-count {
  text-align: right;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.card-note {
  margin: 0;
  padding-top: var(--space-2);
  font-size: 11px;
  line-height: 1.55;
  color: var(--c-text-3);
}

.cat-card .card-note {
  margin-top: auto;
}

/* ── 第三屏：继续阅读 ── */
.continue {
  margin-top: var(--space-4);
}

.continue-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-2);
}

.continue-head h2 {
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--c-text-1);
}

.continue-all {
  border: 0;
  background: transparent;
  padding: 4px 0;
  color: var(--c-text-3);
  font-family: var(--font-ui);
  font-size: var(--fs-xs);
  cursor: pointer;
}

.continue-all:hover {
  color: var(--c-primary-ink);
}

.continue-cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
}

.continue-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
  padding: var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: 14px;
  background: var(--c-bg-1);
  text-align: left;
  font: inherit;
  cursor: pointer;
  transition:
    border-color var(--dur-fast) var(--ease-out),
    background var(--dur-fast) var(--ease-out);
}

.continue-card:hover {
  border-color: var(--c-primary-border);
}

.continue-card:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.continue-title {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: var(--fs-row-title);
  font-weight: 600;
  line-height: 1.4;
  color: var(--c-text-1);
}

.continue-meta {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.continue-bar {
  height: 3px;
  margin-top: 4px;
  border-radius: 999px;
  background: var(--c-bg-2);
  overflow: hidden;
}

.continue-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--c-primary);
}

.continue-empty {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  padding: var(--space-4);
  border: 1px dashed var(--c-border);
  border-radius: 14px;
  font-size: var(--fs-sm);
  color: var(--c-text-3);
}

/* 骨架 */
.dash-loading {
  max-width: 1220px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: var(--space-3);
}

.sk-hero,
.sk-side {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-5);
  border: 1px solid var(--c-border);
  border-radius: 18px;
  background: var(--c-bg-1);
}

.sk-hero-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}

/* ── 响应式 ── */
@media (max-width: 1180px) {
  .stage-row,
  .board-row,
  .dash-loading {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 899px) {
  .dashboard {
    padding: var(--space-3) var(--space-3) calc(var(--space-8) + var(--tabbar-h));
  }

  .dash-head {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-2);
    margin-bottom: var(--space-3);
  }

  /* 手机档不重复：顶栏已有采集（+），全库条数在下方「分类分布」里也有；
     横幅头那句「N 条待整理 · M 道到期」与两张卡的数字是同一组数，只留卡里的。 */
  .dash-head-actions,
  .hero-sum {
    display: none;
  }

  .hero {
    gap: var(--space-2);
    padding: var(--space-3);
    border-radius: 16px;
  }

  .hero-title {
    font-size: 19px;
  }

  .hero-cards {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--space-2);
  }

  .hero-card {
    gap: 4px;
    padding: var(--space-3);
  }

  .hero-big {
    margin-top: 2px;
    font-size: 28px;
  }

  .hero-desc {
    margin-bottom: 4px;
  }

  .hero-btn {
    min-height: 44px;
  }

  /* 说明句与「连续学习」下面的提示是同一句话，手机档只留一处 */
  .rhythm-note,
  .rhythm-hint + .rhythm-hint {
    display: none;
  }

  .continue-cards {
    grid-template-columns: minmax(0, 1fr);
  }

  .rhythm-card,
  .cat-card {
    padding: var(--space-4);
  }

  .cat {
    grid-template-columns: 92px minmax(0, 1fr) 30px;
    min-height: 32px;
  }
}
</style>
