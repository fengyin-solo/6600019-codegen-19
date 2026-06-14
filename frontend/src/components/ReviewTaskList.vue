<template>
  <div class="bg-gray-800 rounded-xl p-3">
    <div class="flex items-center justify-between mb-2">
      <h3 class="text-cyan-300 font-bold text-sm">复核任务列表</h3>
      <span v-if="reviewStats.pending" class="bg-orange-500 text-black text-xs px-2 py-0.5 rounded-full font-medium">
        待处理 {{ reviewStats.pending }}
      </span>
    </div>

    <div class="grid grid-cols-5 gap-1 mb-2 text-xs">
      <button @click="store.reviewFilter = 'all'"
        :class="store.reviewFilter === 'all' ? 'bg-cyan-600 text-white' : 'bg-gray-700 text-gray-400 hover:bg-gray-600'"
        class="py-1 rounded text-center transition">
        全部 {{ reviewStats.total }}
      </button>
      <button @click="store.reviewFilter = 'pending'"
        :class="store.reviewFilter === 'pending' ? 'bg-orange-500 text-black' : 'bg-gray-700 text-gray-400 hover:bg-gray-600'"
        class="py-1 rounded text-center transition">
        待处理 {{ reviewStats.pending }}
      </button>
      <button @click="store.reviewFilter = 'confirmed'"
        :class="store.reviewFilter === 'confirmed' ? 'bg-green-600 text-white' : 'bg-gray-700 text-gray-400 hover:bg-gray-600'"
        class="py-1 rounded text-center transition">
        已确认 {{ reviewStats.confirmed }}
      </button>
      <button @click="store.reviewFilter = 'modified'"
        :class="store.reviewFilter === 'modified' ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-400 hover:bg-gray-600'"
        class="py-1 rounded text-center transition">
        已修改 {{ reviewStats.modified }}
      </button>
      <button @click="store.reviewFilter = 'rejected'"
        :class="store.reviewFilter === 'rejected' ? 'bg-red-600 text-white' : 'bg-gray-700 text-gray-400 hover:bg-gray-600'"
        class="py-1 rounded text-center transition">
        已驳回 {{ reviewStats.rejected }}
      </button>
    </div>

    <div class="space-y-2 max-h-96 overflow-y-auto pr-1">
      <div v-if="!filteredReviewTasks.length" class="text-gray-600 text-xs text-center py-4">
        暂无复核任务
      </div>

      <div v-for="task in filteredReviewTasks" :key="task.id"
        class="bg-gray-700 rounded p-2 text-sm border-l-4"
        :class="statusBorderClass(task.status)">
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2">
            <span :class="task.type === 'P' ? 'text-red-400' : 'text-blue-400'" class="font-bold">
              {{ task.type }} 波
            </span>
            <span class="text-gray-200">{{ task.time.toFixed(2) }}s</span>
            <span :class="confidenceColor(task.confidence)" class="text-xs">
              {{ (task.confidence * 100).toFixed(0) }}%
            </span>
          </div>
          <span :class="statusBadgeClass(task.status)" class="text-xs px-1.5 py-0.5 rounded">
            {{ statusLabel(task.status) }}
          </span>
        </div>

        <div class="text-xs text-gray-400 mt-1">
          <span>方法: {{ task.method }}</span>
          <span v-if="task.filename" class="ml-2">文件: {{ task.filename }}</span>
        </div>

        <div v-if="task.reviewer_note" class="text-xs text-gray-300 mt-1 bg-gray-800 rounded px-2 py-1">
          备注: {{ task.reviewer_note }}
        </div>

        <div v-if="task.status === 'pending'" class="mt-2 space-y-2">
          <div class="flex gap-1">
            <button @click="confirmTask(task)"
              class="flex-1 bg-green-600 hover:bg-green-500 text-xs py-1 rounded transition">
              ✓ 确认
            </button>
            <button @click="openModify(task)"
              class="flex-1 bg-blue-600 hover:bg-blue-500 text-xs py-1 rounded transition">
              ✎ 修改
            </button>
            <button @click="rejectTask(task)"
              class="flex-1 bg-red-600 hover:bg-red-500 text-xs py-1 rounded transition">
              ✕ 驳回
            </button>
          </div>

          <div v-if="modifyingTaskId === task.id" class="bg-gray-800 rounded p-2 space-y-2">
            <div>
              <label class="text-xs text-gray-400 block mb-1">到时 (s)</label>
              <input v-model.number="modifyTime" type="number" step="0.01"
                class="w-full bg-gray-900 text-sm rounded px-2 py-1 text-gray-200 outline-none focus:ring-1 focus:ring-cyan-500" />
            </div>
            <div>
              <label class="text-xs text-gray-400 block mb-1">震相类型</label>
              <select v-model="modifyType"
                class="w-full bg-gray-900 text-sm rounded px-2 py-1 text-gray-200 outline-none focus:ring-1 focus:ring-cyan-500">
                <option value="P">P 波</option>
                <option value="S">S 波</option>
              </select>
            </div>
            <div>
              <label class="text-xs text-gray-400 block mb-1">备注</label>
              <input v-model="modifyNote" type="text" placeholder="修改说明..."
                class="w-full bg-gray-900 text-sm rounded px-2 py-1 text-gray-200 outline-none focus:ring-1 focus:ring-cyan-500" />
            </div>
            <div class="flex gap-1">
              <button @click="submitModify(task)"
                class="flex-1 bg-cyan-600 hover:bg-cyan-500 text-xs py-1 rounded transition">
                提交修改
              </button>
              <button @click="cancelModify"
                class="flex-1 bg-gray-600 hover:bg-gray-500 text-xs py-1 rounded transition">
                取消
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useSeismicStore } from '../store/seismic'
import type { ReviewTask, ReviewStatus } from '../types'

const store = useSeismicStore()

const filteredReviewTasks = computed(() => store.filteredReviewTasks)
const reviewStats = computed(() => store.reviewStats)

const modifyingTaskId = ref<string | null>(null)
const modifyTime = ref(0)
const modifyType = ref<'P' | 'S'>('P')
const modifyNote = ref('')

function statusBorderClass(status: ReviewStatus): string {
  switch (status) {
    case 'pending': return 'border-orange-500'
    case 'confirmed': return 'border-green-500'
    case 'modified': return 'border-blue-500'
    case 'rejected': return 'border-red-500'
    default: return 'border-gray-500'
  }
}

function statusBadgeClass(status: ReviewStatus): string {
  switch (status) {
    case 'pending': return 'bg-orange-500 text-black'
    case 'confirmed': return 'bg-green-600 text-white'
    case 'modified': return 'bg-blue-600 text-white'
    case 'rejected': return 'bg-red-600 text-white'
    default: return 'bg-gray-600 text-white'
  }
}

function statusLabel(status: ReviewStatus): string {
  switch (status) {
    case 'pending': return '待处理'
    case 'confirmed': return '已确认'
    case 'modified': return '已修改'
    case 'rejected': return '已驳回'
    default: return status
  }
}

function confidenceColor(c: number): string {
  if (c >= 0.75) return 'text-green-400'
  if (c >= 0.5) return 'text-yellow-400'
  return 'text-red-400'
}

function confirmTask(task: ReviewTask) {
  const note = prompt('确认备注（可选）:')
  store.reviewTask(task.id, 'confirmed', note || undefined)
}

function rejectTask(task: ReviewTask) {
  const note = prompt('驳回原因（可选）:')
  store.reviewTask(task.id, 'rejected', note || undefined)
}

function openModify(task: ReviewTask) {
  modifyingTaskId.value = task.id
  modifyTime.value = task.time
  modifyType.value = task.type
  modifyNote.value = ''
}

function cancelModify() {
  modifyingTaskId.value = null
}

function submitModify(task: ReviewTask) {
  store.reviewTask(task.id, 'modified', modifyNote.value || undefined,
    modifyTime.value, modifyType.value)
  modifyingTaskId.value = null
}
</script>
