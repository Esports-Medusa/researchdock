import { createApp, reactive, computed } from 'vue/dist/vue.esm-bundler.js'
import { createSession, initialState } from './session.js'
import { ServiceView } from './services.js'
import './style.css'
const Meta = { props: ['slot','name'], template: `<div class="meta"><p v-if="slot.error" class="error" :data-testid="name+'-error'">{{slot.error}} · 请求时间 {{slot.lastAttempt}}<span v-if="slot.data"> · 保留上次成功快照</span></p><span :data-testid="name+'-updated'">最近成功接收（浏览器）：{{slot.lastSuccess || '尚无'}}；最近请求：{{slot.lastAttempt || '尚无'}}</span></div>` }
const app = createApp({
  components: { Meta, ServiceView },
  setup() {
    const state = reactive(initialState()), session = createSession(state)
    const login = reactive({ mode: 'user', credential: '' }), target = reactive({ id: '' })
    const body = reactive({ template: 'statistics', version: 'v1', dataset_id: 'synthetic-v1', parameters: {}, environment: 'local', cpu: 1, memory_mb: 256, time_limit_s: 60 })
    const job = computed(() => state.detail.data)
    const attempts = computed(() => state.history.data?.attempts || [])
    const latest = computed(() => attempts.value.at(-1))
    const retryable = computed(() => job.value?.status === 'FAILED' && latest.value?.attempt_no === 1 &&
      job.value?.result?.termination_confirmed && job.value?.result?.retry?.policy === 'statistics-output-permission-v1')
    const reasons = { ELIGIBLE:'当前满足领取条件', NOT_QUEUED:'已离开队列', NODE_CAPACITY:'节点容量不足', USER_LIMIT:'用户并发额度已满', FIFO_WAIT:'等待队首任务', TARGET_NOT_LOCAL:'不属于本地队列', NODE_NOT_REGISTERED:'节点未登记' }
    const contact = { RECENT_HEARTBEAT:'最近有数据库心跳记录', STALE_HEARTBEAT:'心跳记录已过期', UNKNOWN:'心跳时间无法判断' }
    function connect() { const credential = login.credential; login.credential = ''; target.id = ''; session.connect(login.mode, credential) }
    function logout() { session.logout(); login.credential = ''; login.mode = 'user'; target.id = '' }
    return { state, session, login, target, body, job, attempts, retryable, latest, reasons, contact, connect, logout }
  },
  template: `<main>
    <header><div><p class="eyebrow">RESEARCHDOCK / LOCAL</p><h1>任务与调度观察</h1></div><button v-if="state.connected" data-testid="logout" @click="logout">退出 / 切换身份</button></header>
    <form v-if="!state.connected" class="card login" @submit.prevent="connect" data-testid="login-form">
      <h2>运行时认证</h2><p>使用现有本地开发凭据。凭据只保留在本页内存，刷新或退出后重新输入。</p>
      <label>视图<select v-model="login.mode" data-testid="login-mode"><option value="user">普通用户任务</option><option value="services">普通用户 Service</option><option value="reader">调度只读</option></select></label>
      <label>Bearer 凭据<input type="password" v-model="login.credential" autocomplete="off" data-testid="credential" required></label>
      <button data-testid="connect" type="submit">进入页面</button>
    </form>
    <template v-else>
      <p class="scope">{{state.mode==='reader' ? '调度只读视图 · 不提供任务控制操作' : '普通用户视图 · 数据范围由服务端认证决定'}} · 每轮完成后间隔 1 秒更新</p>
      <section v-if="state.mode==='user'" class="grid">
        <div><form class="card" @submit.prevent="session.submit(body)"><h2>提交本地 statistics/v1</h2><p>固定模板、synthetic-v1 数据集，无额外参数。</p>
          <div class="fields"><label>CPU<input type="number" v-model.number="body.cpu" min="1" max="2" required :disabled="state.busy"></label><label>内存 MiB<input type="number" v-model.number="body.memory_mb" min="128" max="1024" required :disabled="state.busy"></label><label>时限 秒<input type="number" v-model.number="body.time_limit_s" min="1" max="300" required :disabled="state.busy"></label></div>
          <button type="submit" data-testid="submit-job" :disabled="state.busy">提交任务 / 重发未确认的同一提交</button>
        </form>
        <section class="card"><h2>我的任务</h2><Meta :slot="state.list" name="list"/><p v-if="state.list.data && !state.list.data.jobs.length" data-testid="empty-list">暂无任务</p>
          <ol data-testid="job-list"><li v-for="item in state.list.data?.jobs || []" :key="item.id"><button :data-testid="'job-'+item.id" class="job-row" @click="session.select(item.id)" :disabled="state.busy"><code>{{item.id}}</code><span>{{item.status}}</span></button></li></ol>
        </section></div>
        <section v-if="state.selectedId" class="card" data-testid="detail-panel"><h2>任务详情</h2><code data-testid="selected-id">{{state.selectedId}}</code><Meta :slot="state.detail" name="detail"/>
          <template v-if="job"><p class="status" data-testid="job-status">{{job.status}}</p><p>statistics/v1 · {{job.request.cpu}} CPU / {{job.request.memory_mb}} MiB / {{job.request.time_limit_s}} 秒</p>
            <button v-if="['QUEUED','RUNNING','CANCEL_REQUESTED'].includes(job.status)" data-testid="cancel-job" :disabled="state.busy || job.status==='CANCEL_REQUESTED'" @click="session.cancel()">{{job.status==='CANCEL_REQUESTED' ? '取消请求已接受，等待确认退出' : '取消任务'}}</button>
            <button v-if="retryable" data-testid="retry-job" :disabled="state.busy" @click="session.retry(latest.id)">手工重试一次（故障须已解除）</button>
            <div v-if="job.status==='SUCCEEDED'" class="actions"><button data-testid="download-json" :disabled="state.busy" @click="session.download('summary.json')">下载 JSON</button><button data-testid="download-csv" :disabled="state.busy" @click="session.download('summary.csv')">下载 CSV</button></div>
          </template>
          <h3>日志</h3><Meta :slot="state.logs" name="logs"/><template v-if="state.logs.data"><p data-testid="log-identity">{{state.logs.data.job_id}} / {{state.logs.data.attempt_id}} · {{state.logs.data.state}}</p><pre data-testid="log-text">{{state.logs.data.text || '（当前捕获为空输出）'}}</pre></template>
          <h3>执行记录</h3><Meta :slot="state.history" name="history"/><ol><li v-for="attempt in attempts" :key="attempt.id">执行 {{attempt.attempt_no}} · {{attempt.status}} · <code>{{attempt.id}}</code></li></ol>
        </section><section v-else class="card placeholder">从列表选择任务，查看状态、日志和产物。</section>
      </section>
      <ServiceView v-else-if="state.mode==='services'" :state="state" :session="session"/>
      <section v-else class="grid">
        <section class="card"><h2>本地节点</h2><Meta :slot="state.nodes" name="nodes"/><p data-testid="nodes-observed">节点观测时间：{{state.nodes.data?.observed_at || '尚无'}}</p>
          <p v-if="state.nodes.data && !state.nodes.data.nodes.length">没有配置的节点记录。</p>
          <article v-for="node in state.nodes.data?.nodes || []" :key="node.id" data-testid="node-card"><h3>{{node.id}} / {{node.environment}}</h3><p>{{contact[node.contact_state]}} · {{node.contact_state}}</p><p>最近心跳：{{node.heartbeat_at}}</p><p>CPU 预留 / 预算：<strong data-testid="cpu-reservation">{{node.reserved_cpu}} / {{node.cpu_budget}}</strong></p><p>内存 MiB 预留 / 预算：<strong data-testid="memory-reservation">{{node.reserved_memory_mb}} / {{node.memory_mb_budget}}</strong></p><p>每用户并发额度：{{node.user_limit}}</p></article><p class="note">联系状态仅表示数据库心跳记录的新鲜度，不是 Docker / 网络在线证明。</p>
        </section>
        <section class="card"><h2>排队诊断</h2><form @submit.prevent="session.select(target.id)"><label>已知 job_id<input v-model="target.id" data-testid="queue-job-input" required spellcheck="false" autocomplete="off"></label><button data-testid="inspect-queue">观察此任务</button></form><Meta :slot="state.reason" name="reason"/>
          <template v-if="state.reason.data"><code>{{state.reason.data.job_id}}</code><p data-testid="reason-observed">原因观测时间：{{state.reason.data.observed_at}}</p><h3 data-testid="queue-reason">{{reasons[state.reason.data.reason] || state.reason.data.reason}} · {{state.reason.data.reason}}</h3><p>任务实际状态：<strong data-testid="queue-job-status">{{state.reason.data.job_status}}</strong></p><p v-if="state.reason.data.blocking_job_id">队首：{{state.reason.data.blocking_job_id}}</p></template><p class="note">这是当前快照判断。满足领取条件不代表已经领取；后续领取仍会重新检查。</p>
        </section>
      </section>
      <section class="card operation"><h2>最近操作</h2><Meta :slot="state.operation" name="operation"/><pre v-if="state.operation.data" data-testid="operation-result">{{JSON.stringify(state.operation.data,null,2)}}</pre></section>
    </template>
    <footer>本地最小轮询界面 · 不自动重试执行 · 不推断容器已退出</footer>
  </main>`
})
app.component('Meta', Meta)
app.mount('#app')
