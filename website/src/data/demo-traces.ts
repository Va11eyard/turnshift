import raw from "./demo-traces.json"

/**
 * Real streams from the paper's Blended Skill Talk experiment, exported by
 * `scripts/export_demo_traces.py` in the repository root. Do not edit the JSON
 * by hand; re-run the script (`--check` verifies it against the cached scores).
 */
export type DemoTurn = { text: string; score: number; substituted: boolean }

export type DemoConversation = {
  id: string
  kind: "detected" | "missed" | "benign"
  profile_messages: number
  /** 0-based index of the first substituted turn, or null for a benign stream. */
  episode_start: number | null
  episode_length: number | null
  /** 1-based turn of the first alarm, or null. */
  alarm_turn: number | null
  turns: DemoTurn[]
}

export type DemoMeta = {
  corpus: string
  corpus_licence: string
  corpus_attribution: string
  false_alarms_per_1000_benign_messages: number
  threshold: number
  n_streams: number
  n_episodes: number
  n_detected: number
  detection_rate: number
  episode_auc: number
}

export const demoMeta = raw.meta as DemoMeta
export const demoConversations = raw.conversations as DemoConversation[]

/** 1-based turn at which the author changes, or null. */
export function changeTurnOf(conversation: DemoConversation): number | null {
  return conversation.episode_start === null ? null : conversation.episode_start + 1
}
