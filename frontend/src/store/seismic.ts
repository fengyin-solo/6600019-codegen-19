import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { WaveformData, PhasePick, Station, SeismicEvent, ReviewTask, ReviewStatus, ReviewStats } from '../types'

const LOW_CONFIDENCE_THRESHOLD = 0.75

export const useSeismicStore = defineStore('seismic', () => {
  const waveform = ref<WaveformData | null>(null)
  const picks = ref<PhasePick[]>([])
  const selectedStation = ref<Station | null>(null)
  const staWindow = ref(1.0)
  const ltaWindow = ref(10.0)
  const threshold = ref(3.5)
  const isLoading = ref(false)
  const lowConfidenceThreshold = ref(LOW_CONFIDENCE_THRESHOLD)
  const reviewTasks = ref<ReviewTask[]>([])
  const reviewFilter = ref<ReviewStatus | 'all'>('all')
  const events = ref<SeismicEvent[]>([
    { id: '1', magnitude: 4.2, depth: 12.5, originTime: '2025-01-15T08:23:41Z', location: '四川雅安' },
    { id: '2', magnitude: 3.8, depth: 8.3, originTime: '2025-01-14T14:12:05Z', location: '云南大理' },
    { id: '3', magnitude: 5.1, depth: 25.0, originTime: '2025-01-13T02:45:33Z', location: '台湾花莲' },
  ])

  const stations = ref<Station[]>([
    { id: 'STA01', name: 'BJI', latitude: 39.9, longitude: 116.4, elevation: 45 },
    { id: 'STA02', name: 'SSE', latitude: 31.2, longitude: 121.5, elevation: 10 },
    { id: 'STA03', name: 'KMI', latitude: 25.0, longitude: 102.7, elevation: 1890 },
    { id: 'STA04', name: 'HIA', latitude: 49.3, longitude: 119.7, elevation: 610 },
  ])

  const lowConfidencePicks = computed(() =>
    picks.value.filter(p => p.confidence < lowConfidenceThreshold.value)
  )

  const filteredReviewTasks = computed(() => {
    if (reviewFilter.value === 'all') return reviewTasks.value
    return reviewTasks.value.filter(t => t.status === reviewFilter.value)
  })

  const reviewStats = computed<ReviewStats>(() => ({
    total: reviewTasks.value.length,
    pending: reviewTasks.value.filter(t => t.status === 'pending').length,
    confirmed: reviewTasks.value.filter(t => t.status === 'confirmed').length,
    rejected: reviewTasks.value.filter(t => t.status === 'rejected').length,
    modified: reviewTasks.value.filter(t => t.status === 'modified').length,
  }))

  function generateMockWaveform(): WaveformData {
    const sr = 100
    const duration = 60
    const n = sr * duration
    const time = Array.from({ length: n }, (_, i) => i / sr)
    const bhz: number[] = [], bhn: number[] = [], bhe: number[] = []

    for (let i = 0; i < n; i++) {
      const t = time[i]
      let vz = (Math.random() - 0.5) * 0.02
      let ns = (Math.random() - 0.5) * 0.02
      let ew = (Math.random() - 0.5) * 0.02

      if (t > 10 && t < 18) {
        const amp = 0.8 * Math.exp(-(t - 12) * (t - 12) / 8)
        vz += amp * Math.sin(2 * Math.PI * 8 * t)
        ns += amp * 0.3 * Math.sin(2 * Math.PI * 8 * t + 0.5)
        ew += amp * 0.3 * Math.sin(2 * Math.PI * 8 * t + 1.0)
      }

      if (t > 22 && t < 40) {
        const amp = 1.5 * Math.exp(-(t - 28) * (t - 28) / 30)
        vz += amp * 0.4 * Math.sin(2 * Math.PI * 4 * t)
        ns += amp * Math.sin(2 * Math.PI * 4 * t + 0.3)
        ew += amp * Math.sin(2 * Math.PI * 4 * t + 0.8)
      }

      if (t > 35 && t < 55) {
        const amp = 2.0 * Math.exp(-(t - 42) * (t - 42) / 50)
        vz += amp * Math.sin(2 * Math.PI * 1.5 * t)
        ns += amp * Math.sin(2 * Math.PI * 1.5 * t + 0.4)
        ew += amp * Math.sin(2 * Math.PI * 1.5 * t + 0.9)
      }

      bhz.push(vz)
      bhn.push(ns)
      bhe.push(ew)
    }

    return { time, bhz, bhn, bhe, samplingRate: sr }
  }

  function createReviewTasksFromPicks(currentPicks: PhasePick[], filename?: string) {
    const existingIds = new Set(reviewTasks.value.map(t => t.pick_id))
    const now = new Date().toISOString()
    for (const pick of currentPicks) {
      if (pick.confidence < lowConfidenceThreshold.value && !existingIds.has(pick.id)) {
        reviewTasks.value.unshift({
          id: `review_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
          pick_id: pick.id,
          type: pick.type,
          time: pick.time,
          confidence: pick.confidence,
          method: pick.method,
          filename,
          status: 'pending',
          created_at: now,
        })
      }
    }
  }

  function loadMockData() {
    waveform.value = generateMockWaveform()
    picks.value = [
      { id: 'p1', type: 'P', time: 10.2, confidence: 0.92, method: 'STA/LTA' },
      { id: 'p2', type: 'S', time: 22.5, confidence: 0.65, method: 'STA/LTA' },
      { id: 'p3', type: 'P', time: 33.1, confidence: 0.45, method: 'STA/LTA' },
      { id: 'p4', type: 'S', time: 45.8, confidence: 0.70, method: 'STA/LTA' },
    ]
    createReviewTasksFromPicks(picks.value, 'mock_data.sac')
  }

  function staLtaPicking(): PhasePick[] {
    if (!waveform.value) return []
    const data = waveform.value.bhz
    const sr = waveform.value.samplingRate
    const staLen = Math.floor(staWindow.value * sr)
    const ltaLen = Math.floor(ltaWindow.value * sr)
    const newPicks: PhasePick[] = []

    let lta = 0
    for (let i = ltaLen; i < data.length - staLen; i++) {
      let sta = 0
      for (let j = 0; j < staLen; j++) sta += data[i + j] * data[i + j]
      sta /= staLen

      lta = 0
      for (let j = 0; j < ltaLen; j++) lta += data[i - j] * data[i - j]
      lta /= ltaLen

      const ratio = lta > 0 ? sta / lta : 0
      if (ratio > threshold.value) {
        const t = waveform.value.time[i]
        const existsNear = newPicks.some(p => Math.abs(p.time - t) < 2)
        if (!existsNear) {
          newPicks.push({
            id: `pick_${Date.now()}_${i}`,
            type: newPicks.length === 0 ? 'P' : 'S',
            time: t,
            confidence: Math.min(1, ratio / 10),
            method: 'STA/LTA'
          })
        }
      }
    }
    return newPicks
  }

  function reviewTask(taskId: string, status: ReviewStatus, reviewerNote?: string,
                       modifiedTime?: number, modifiedType?: 'P' | 'S') {
    const task = reviewTasks.value.find(t => t.id === taskId)
    if (!task) return
    task.status = status
    task.reviewer_note = reviewerNote
    task.reviewed_at = new Date().toISOString()
    if (modifiedTime !== undefined) task.time = modifiedTime
    if (modifiedType !== undefined) task.type = modifiedType

    if (status === 'confirmed' || status === 'modified') {
      const pick = picks.value.find(p => p.id === task.pick_id)
      if (pick) {
        if (status === 'confirmed') {
          pick.confidence = Math.max(pick.confidence, 0.9)
        } else if (modifiedTime !== undefined || modifiedType !== undefined) {
          if (modifiedTime !== undefined) pick.time = modifiedTime
          if (modifiedType !== undefined) pick.type = modifiedType
          pick.confidence = 0.85
        }
      }
    } else if (status === 'rejected') {
      picks.value = picks.value.filter(p => p.id !== task.pick_id)
    }
  }

  async function uploadAndAnalyze(file: File) {
    isLoading.value = true
    try {
      const formData = new FormData()
      formData.append('file', file)
      const resp = await fetch('/api/waveform/upload', { method: 'POST', body: formData })
      if (resp.ok) {
        const data = await resp.json()
        waveform.value = data.waveform
        picks.value = data.picks || []
        if (data.review_tasks && data.review_tasks.length) {
          for (const t of data.review_tasks) reviewTasks.value.unshift(t)
        } else {
          createReviewTasksFromPicks(picks.value, file.name)
        }
      }
    } catch {
      loadMockData()
    } finally {
      isLoading.value = false
    }
  }

  return {
    waveform, picks, selectedStation, staWindow, ltaWindow, threshold,
    isLoading, events, stations, lowConfidenceThreshold, reviewTasks,
    reviewFilter, lowConfidencePicks, filteredReviewTasks, reviewStats,
    loadMockData, staLtaPicking, uploadAndAnalyze, generateMockWaveform,
    createReviewTasksFromPicks, reviewTask,
  }
})
