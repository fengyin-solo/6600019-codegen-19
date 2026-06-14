export type ReviewStatus = 'pending' | 'confirmed' | 'rejected' | 'modified'

export interface WaveformData {
  time: number[]
  bhz: number[]
  bhn: number[]
  bhe: number[]
  samplingRate: number
}

export interface PhasePick {
  id: string
  type: 'P' | 'S'
  time: number
  confidence: number
  method: string
}

export interface Station {
  id: string
  name: string
  latitude: number
  longitude: number
  elevation: number
}

export interface SeismicEvent {
  id: string
  magnitude: number
  depth: number
  originTime: string
  location: string
}

export interface ReviewTask {
  id: string
  pick_id: string
  type: 'P' | 'S'
  time: number
  confidence: number
  method: string
  station_id?: string
  event_id?: string
  filename?: string
  status: ReviewStatus
  reviewer_note?: string
  reviewed_at?: string
  created_at: string
}

export interface ReviewTaskUpdate {
  status: ReviewStatus
  reviewer_note?: string
  modified_time?: number
  modified_type?: 'P' | 'S'
}

export interface ReviewStats {
  total: number
  pending: number
  confirmed: number
  rejected: number
  modified: number
}
