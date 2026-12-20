import { createRouter, createWebHashHistory } from 'vue-router'

import Ask from '../views/Ask.vue'
import Dashboard from '../views/Dashboard.vue'
import ExamReview from '../views/ExamReview.vue'
import HtmlPages from '../views/HtmlPages.vue'
import Knowledge from '../views/Knowledge.vue'
import Practice from '../views/Practice.vue'
import Review from '../views/Review.vue'
import Setup from '../views/Setup.vue'
import Tasks from '../views/Tasks.vue'

// 试用页只在演示站（VITE_DEMO=1）注册：正式包里 `import.meta.env.VITE_DEMO` 是 undefined，
// 条件恒假，Rollup 会把这条连同 Try.vue 一起摇掉 —— 桌面版没有这个页面（它本来就是真后端）。
const demoRoutes =
  import.meta.env.VITE_DEMO === '1'
    ? [{ path: '/try', name: 'try', component: () => import('../views/Try.vue'), meta: { title: '试用' } }]
    : []

// 动效组件预览页只在开发期注册（`npm run dev` 下访问 /#/motion-lab）。
// 正式构建里 DEV 恒为 false，这条连同 MotionLab.vue 一起被摇掉 —— 预览页不该进用户的包。
const labRoutes = import.meta.env.DEV
  ? [
      { path: '/motion-lab', name: 'motion-lab', component: () => import('../views/MotionLab.vue'), meta: { title: '动效' } },
      // v7：阅读记录列表的标题展示方案对比（四种方案 × 四种标题长度），正式构建不进包
      { path: '/list-lab', name: 'list-lab', component: () => import('../views/ListLab.vue'), meta: { title: '记录列表方案' } },
    ]
  : []

// hash 模式：M5 打包成 Electron 用 file:// 加载时不会 404（history 模式需要服务端兜底）
//
// `meta.title` 只给**手机档顶栏**用（≤899px 时顶栏没有那排文字导航，
// 只剩一个页面名，用户才知道自己在哪儿）。桌面不改：那排导航本身就是位置指示。
export default createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'knowledge', component: Knowledge, meta: { title: '知识库' } },
    { path: '/dashboard', name: 'dashboard', component: Dashboard, meta: { title: '仪表盘' } },
    { path: '/ask', name: 'ask', component: Ask, meta: { title: '检索' } },
    { path: '/pages', name: 'html-pages', component: HtmlPages, meta: { title: '学习页' } },
    { path: '/practice', name: 'practice', component: Practice, meta: { title: '练习' } },
    // 试卷复核（T10.3）：从原件详情进，参数是原件 id —— 复核的是「这份文件」，不是内容
    { path: '/exam/:fileId', name: 'exam-review', component: ExamReview, meta: { title: '试卷复核' } },
    { path: '/review', name: 'review', component: Review, meta: { title: '复习' } },
    { path: '/tasks', name: 'tasks', component: Tasks, meta: { title: '任务中心' } },
    // 首次引导（T5.7）：不进主导航，靠顶栏的「环境」状态点与启动时的自动跳转进入
    { path: '/setup', name: 'setup', component: Setup, meta: { title: '准备' } },
    ...demoRoutes,
    ...labRoutes,
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})
