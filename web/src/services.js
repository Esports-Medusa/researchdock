import { computed, reactive } from 'vue/dist/vue.esm-bundler.js'

export const ServiceView = {
  props: ['state', 'session'],
  setup(props) {
    const form = reactive({ message: 'service-a', updateMessage: 'service-b', id: '' })
    const detail = computed(() => props.state.detail.data)
    const operations = computed(() => props.state.history.data?.operations || [])
    const current = computed(() => operations.value.find(o => o.id === detail.value?.current_operation_id))
    const active = computed(() => ['PENDING', 'RUNNING', 'UNKNOWN'].includes(current.value?.state))
    const disabled = computed(() => props.state.busy || !!props.state.serviceRequest)
    function deploy() {
      return props.session.serviceAction('deploy', { template: 'http-example', version: 'v1', project_id: 'example',
        environment: 'test', target: 'local', cpu: 1, memory_mb: 256, configuration: { message: form.message } })
    }
    return { form, detail, operations, current, active, disabled, deploy }
  },
  template: `<section class="grid" data-testid="service-view">
    <div><form class="card" @submit.prevent="deploy"><h2>部署本地 HTTP Service v1</h2>
      <p>固定 http-example · example / test / local · 1 CPU / 256 MiB</p>
      <label>合成配置 message<select v-model="form.message" data-testid="service-message" :disabled="disabled"><option>service-a</option><option>service-b</option><option>hello-service</option></select></label>
      <button type="submit" data-testid="deploy-service" :disabled="disabled">部署 v1</button>
    </form>
    <section class="card"><h2>我的 Services</h2><Meta :slot="state.list" name="service-list"/>
      <form @submit.prevent="session.select(form.id)"><label>打开已知 Service ID<input v-model="form.id" data-testid="service-id-input" autocomplete="off" spellcheck="false" required></label><button data-testid="inspect-service" :disabled="state.busy">查看此 Service</button></form>
      <p v-if="state.list.data && !state.list.data.services.length" data-testid="empty-services">暂无 Service</p>
      <ol data-testid="service-list"><li v-for="item in state.list.data?.services || []" :key="item.id"><button class="job-row" :data-testid="'service-'+item.id" :disabled="state.busy" @click="session.select(item.id)"><code>{{item.id}}</code><span>{{item.effective_state}}</span></button></li></ol>
    </section></div>
    <section v-if="state.selectedId" class="card" data-testid="service-detail-panel"><h2>Service 状态</h2>
      <code data-testid="service-selected-id">{{state.selectedId}}</code><Meta :slot="state.detail" name="service-detail"/>
      <template v-if="detail">
        <p>目标状态：<strong data-testid="service-desired-state">{{detail.desired.state}}</strong> · 目标版本：<strong data-testid="service-desired-version">{{detail.desired.version}}</strong></p>
        <p>最近观测版本：<strong data-testid="service-observed-version">{{detail.observed.version || '尚无'}}</strong> · 容器：{{detail.observed.container_state}}</p>
        <p>最近 runtime：<code data-testid="service-runtime">{{detail.observed.runtime_id || '尚无'}}</code></p>
        <p>最后稳定版本：<strong data-testid="service-last-stable-version">{{detail.stable_revisions?.last?.version || '尚无或记录不可用'}}</strong> · <code>{{detail.last_stable_revision_id || '无'}}</code></p>
        <p>previous 稳定版本：<strong data-testid="service-previous-stable-version">{{detail.stable_revisions?.previous?.version || '无'}}</strong> · <code>{{detail.previous_stable_revision_id || '无'}}</code></p>
        <p>当前健康：<strong data-testid="service-health">{{detail.health.state}}</strong> · 原始报告：{{detail.health.reported_state}} · 最近结果：{{detail.health.last_outcome}} / {{detail.health.http_status}}</p>
        <p>有效状态：<strong data-testid="service-effective">{{detail.effective_state}}</strong> · 观测过期/不适用：{{detail.stale}}</p>
        <p>容器采样：{{detail.observed.sampled_at || '尚无'}}；API 接收：{{detail.observed.received_at || '尚无'}}</p>
        <p>健康检查：{{detail.health.checked_at || '尚无'}}；详情快照：{{detail.snapshot_at}}</p>
        <p>持有预留：<strong data-testid="service-reservation">{{detail.reservation.held}} / {{detail.reservation.cpu}} CPU / {{detail.reservation.memory_mb}} MiB</strong></p>
        <p>当前操作：<strong data-testid="service-current-op-type">{{current?.type || '等待操作快照'}}</strong> · 历史结果：<strong data-testid="service-current-op-state">{{current?.state || '等待操作快照'}}</strong> · 当前有效结果：{{current?.effective_state}}</p>
        <p data-testid="service-current-op-reason">{{current?.reason || ''}}</p>
        <div class="actions">
          <button data-testid="start-service" :disabled="disabled || detail.effective_state!=='STOPPED'" @click="session.serviceAction('start')">启动已停止版本</button>
          <button data-testid="stop-service" :disabled="disabled || detail.desired.state==='DELETED' || detail.effective_state==='STOPPED' || (current?.type==='STOP' && active)" @click="session.serviceAction('stop')">停止（等待清理确认）</button>
          <button data-testid="delete-service" :disabled="disabled || detail.desired.state==='DELETED' || (current?.type==='DELETE' && active)" @click="session.serviceAction('delete')">删除（等待清理确认）</button>
        </div>
        <label>v2 合成配置 message<select v-model="form.updateMessage" data-testid="service-update-message"><option>service-b</option><option>service-a</option><option>hello-service</option></select></label>
        <button data-testid="update-service" :disabled="disabled || active || !detail.serving.enabled || detail.desired.version!=='v1'" @click="session.serviceAction('update',{version:'v2',configuration:{message:form.updateMessage}})">显式更新到 v2</button>
        <button data-testid="rollback-service" :disabled="disabled || active || !detail.serving.enabled || !detail.previous_stable_revision_id" @click="session.serviceAction('rollback')">显式回退 previous 稳定版本</button>
        <p class="note">稳定版本是历史结果，不代表当前有可访问实例。更新 / 回退先清理旧版，探测达标前入口关闭；失败不自动重试或回退。</p>
        <h3>受控入口</h3><p data-testid="service-ready">{{detail.serving.enabled ? '当前已就绪（API 判定）' : '当前未就绪'}} · {{detail.serving.reason}}</p>
        <button data-testid="read-service-entry" :disabled="state.busy" @click="session.serviceEntry()">读取受控入口</button>
        <Meta :slot="state.entry" name="service-entry"/><p v-if="state.entry.data">上次成功响应（不代表当前可用）：</p><pre v-if="state.entry.data" data-testid="service-entry-body">{{JSON.stringify(state.entry.data,null,2)}}</pre>
      </template>
      <h3>日志</h3><Meta :slot="state.logs" name="service-logs"/>
      <template v-if="state.logs.data"><p data-testid="service-log-identity">{{state.logs.data.service_id}} / {{state.logs.data.runtime_id}} · complete={{state.logs.data.complete}} · stale={{state.logs.data.stale}}</p><p>捕获：{{state.logs.data.captured_at}}；接收：{{state.logs.data.received_at}}；{{state.logs.data.error}}</p><pre data-testid="service-log-text">{{state.logs.data.text}}</pre></template>
      <h3>操作历史</h3><Meta :slot="state.history" name="service-history"/><p>操作快照：{{state.history.data?.snapshot_at || '尚无'}}</p>
      <ol><li v-for="op in operations" :key="op.id" :data-testid="'service-operation-'+op.id"><code>{{op.id}}</code> · {{op.type}} · <strong :data-testid="'service-op-state-'+op.id">{{op.state}}</strong> · 有效 {{op.effective_state}} · {{op.phase}} · {{op.reason}}<p>revision {{op.revision_id}}；受理 {{op.accepted_at}}；完成 {{op.completed_at || '尚未'}}</p></li></ol>
    </section><section v-else class="card placeholder">从列表选择 Service，查看各自状态维度。</section>
    <section v-if="state.serviceRequest" class="card"><p>待确认请求：{{state.serviceRequest.action}} / {{state.serviceRequest.service_id || '新建 Service'}}。先重发同一 key/body 核对结果。</p><button data-testid="replay-service" :disabled="state.busy" @click="session.replayService()">重发同一待确认请求</button></section>
  </section>`
}
