import { useEffect, useRef, useState } from "react"
import { Link } from "react-router-dom"
import { ArrowLeft, Pause, Play, RotateCcw, StepForward } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { CusumChart } from "@/components/cusum-chart"
import { ModeToggle } from "@/components/mode-toggle"
import { changeTurnOf, demoConversations, demoMeta, type DemoConversation } from "@/data/demo-traces"
import { cn } from "@/lib/utils"

const REPO_URL = "https://github.com/Va11eyard/turnshift"
const PAPER_URL = "https://doi.org/10.5281/zenodo.22636671"
const STEP_MS = 900

const withChange = demoConversations.filter((c) => c.kind !== "benign").length
const caught = demoConversations.filter((c) => c.kind === "detected").length

function ordinal(n: number): string {
  const tens = n % 100
  if (tens >= 11 && tens <= 13) return `${n}th`
  return `${n}${["th", "st", "nd", "rd"][n % 10] ?? "th"}`
}

/** One sentence describing where the replay stands. */
function statusOf(conversation: DemoConversation, revealed: number): { text: string; alarm: boolean } {
  const total = conversation.turns.length
  const change = changeTurnOf(conversation)
  const alarm = conversation.alarm_turn
  const line = demoMeta.threshold.toFixed(2)

  if (revealed === 0) {
    return { text: "Press play to replay the stream one message at a time.", alarm: false }
  }
  if (alarm !== null && change !== null && revealed >= alarm) {
    return {
      text: `Alarm at turn ${alarm}, on the ${ordinal(alarm - change + 1)} message from the new author.`,
      alarm: true,
    }
  }
  if (revealed < total) {
    const score = conversation.turns[revealed - 1].score.toFixed(2)
    return { text: `Turn ${revealed} of ${total}. Score ${score}, alarm line ${line}.`, alarm: false }
  }
  if (change !== null) {
    return {
      text: `No alarm. The author changed at turn ${change} and the score stayed under the line: a miss.`,
      alarm: false,
    }
  }
  return { text: "No alarm, and the author never changed: the correct result.", alarm: false }
}

export default function DemoPage() {
  const [selected, setSelected] = useState(0)
  const [revealed, setRevealed] = useState(0)
  const [playing, setPlaying] = useState(false)
  const transcriptRef = useRef<HTMLOListElement>(null)

  const conversation = demoConversations[selected]
  const total = conversation.turns.length
  const change = changeTurnOf(conversation)
  const finished = revealed >= total
  const running = playing && !finished
  const status = statusOf(conversation, revealed)

  useEffect(() => {
    if (!running) return
    const timer = window.setTimeout(() => setRevealed((r) => r + 1), STEP_MS)
    return () => window.clearTimeout(timer)
  }, [running, revealed])

  useEffect(() => {
    const list = transcriptRef.current
    if (list) list.scrollTop = list.scrollHeight
  }, [revealed])

  function choose(index: number) {
    setSelected(index)
    setRevealed(0)
    setPlaying(false)
  }

  function togglePlay() {
    if (running) {
      setPlaying(false)
      return
    }
    if (finished) setRevealed(0)
    setPlaying(true)
  }

  function step() {
    setPlaying(false)
    setRevealed((r) => Math.min(r + 1, total))
  }

  function reset() {
    setPlaying(false)
    setRevealed(0)
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 border-b bg-background/80 backdrop-blur">
        <div className="container mx-auto flex h-16 items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" nativeButton={false} render={<Link to="/" />}>
              <ArrowLeft data-icon="inline-start" />
              Site
            </Button>
            <span className="font-semibold">TurnShift demo</span>
          </div>
          <ModeToggle />
        </div>
      </header>

      <main className="container mx-auto space-y-8 px-4 py-8 sm:px-6 sm:py-10 lg:px-8">
        <div className="max-w-3xl">
          <h1 className="text-2xl font-bold tracking-tight text-balance sm:text-3xl">
            Does the score catch a change of author?
          </h1>
          <p className="mt-3 text-muted-foreground">
            These are real message streams from the paper's {demoMeta.corpus} experiment,
            replayed with the published scores. Nothing is computed live. In {withChange} of
            the {demoConversations.length} streams a different person takes over partway
            through; the detector catches {caught} and misses {withChange - caught}.
          </p>
        </div>

        <div role="group" aria-label="Choose a stream" className="flex flex-wrap gap-2">
          {demoConversations.map((item, index) => (
            <Button
              key={item.id}
              variant={index === selected ? "default" : "outline"}
              aria-pressed={index === selected}
              onClick={() => choose(index)}
              className="h-11 px-4"
            >
              Stream {index + 1}
            </Button>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
          <Card className="lg:col-span-3 [--card-spacing:--spacing(5)]">
            <CardHeader className="gap-1.5">
              <CardTitle>Score per message</CardTitle>
              <CardDescription>
                {change === null
                  ? "The same author writes every message in this stream."
                  : "A different author takes over partway through this stream."}{" "}
                The profile was built from {conversation.profile_messages} earlier messages.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <CusumChart
                scores={conversation.turns.map((turn) => turn.score)}
                threshold={demoMeta.threshold}
                revealed={revealed}
                changeTurn={change}
                alarmTurn={conversation.alarm_turn}
                className="h-52 sm:h-72"
              />

              <div className="flex flex-wrap items-center gap-2">
                <Button onClick={togglePlay} className="h-11 px-5">
                  {running ? <Pause data-icon="inline-start" /> : <Play data-icon="inline-start" />}
                  {running ? "Pause" : finished ? "Replay" : "Play"}
                </Button>
                <Button variant="outline" onClick={step} disabled={finished} className="h-11 px-4">
                  <StepForward data-icon="inline-start" />
                  Step
                </Button>
                <Button variant="ghost" onClick={reset} disabled={revealed === 0} className="h-11 px-4">
                  <RotateCcw data-icon="inline-start" />
                  Reset
                </Button>
              </div>

              <p
                aria-live="polite"
                className={cn(
                  "min-h-12 text-sm",
                  status.alarm ? "font-medium text-destructive" : "text-muted-foreground"
                )}
              >
                {status.text}
              </p>
            </CardContent>
          </Card>

          <Card className="lg:col-span-2 [--card-spacing:--spacing(5)]">
            <CardHeader className="gap-1.5">
              <CardTitle>Messages from one account</CardTitle>
              <CardDescription>
                Text on the left, running score on the right.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ol
                ref={transcriptRef}
                tabIndex={0}
                aria-label="Messages replayed so far"
                className="h-80 space-y-1.5 overflow-y-auto rounded-md outline-none focus-visible:ring-3 focus-visible:ring-ring/50 lg:h-[26rem]"
              >
                {revealed === 0 && (
                  <li className="text-sm text-muted-foreground">
                    Messages appear here as the stream replays.
                  </li>
                )}
                {conversation.turns.slice(0, revealed).map((turn, index) => {
                  const number = index + 1
                  const isAlarm = number === conversation.alarm_turn
                  return (
                    <li key={number}>
                      {number === change && (
                        <p className="my-3 border-t pt-3 text-xs font-medium text-foreground">
                          A different author takes over here. The detector is not told.
                        </p>
                      )}
                      <div
                        className={cn(
                          "grid grid-cols-[1.5rem_minmax(0,1fr)_auto] items-baseline gap-x-2 rounded-md px-2 py-1.5 text-sm",
                          turn.substituted && "bg-muted"
                        )}
                      >
                        <span className="text-xs tabular-nums text-muted-foreground">{number}</span>
                        <span className="break-words">{turn.text}</span>
                        <span className="flex items-center gap-1.5 tabular-nums">
                          {isAlarm && <Badge variant="destructive">alarm</Badge>}
                          {turn.score.toFixed(2)}
                        </span>
                      </div>
                    </li>
                  )
                })}
              </ol>
            </CardContent>
          </Card>
        </div>

        <section aria-labelledby="reading" className="max-w-3xl space-y-3 text-sm text-muted-foreground">
          <h2 id="reading" className="text-base font-semibold text-foreground">
            How to read this
          </h2>
          <p>
            Each message is compared with the account's own history. The distance is
            added to a running score, and ordinary messages pull the score back toward
            zero. One odd message does little; several in a row push the score over the
            line.
          </p>
          <p>
            The alarm line ({demoMeta.threshold.toFixed(2)}) is the level that gives{" "}
            {demoMeta.false_alarms_per_1000_benign_messages === 1
              ? "one false alarm"
              : `${demoMeta.false_alarms_per_1000_benign_messages} false alarms`}{" "}
            per 1,000 ordinary messages on this corpus. It was set on the same data it is
            tested on, so a real deployment would have to set its own.
          </p>
          <p>
            Across the whole experiment the detector catches {demoMeta.n_detected} of{" "}
            {demoMeta.n_episodes} substitutions ({Math.round(demoMeta.detection_rate * 100)}%)
            at this line. The streams shown here were picked by a fixed rule, in order,
            and include a miss.
          </p>
          <p>
            The substitutions are messages from another user spliced into the stream. They
            stand in for account takeover; they are not real incidents. Messages come from{" "}
            {demoMeta.corpus} ({demoMeta.corpus_licence}), unmodified.{" "}
            <a className="text-foreground underline underline-offset-4" href={PAPER_URL} target="_blank" rel="noreferrer">
              Paper
            </a>{" "}
            and{" "}
            <a className="text-foreground underline underline-offset-4" href={REPO_URL} target="_blank" rel="noreferrer">
              code
            </a>
            .
          </p>
        </section>
      </main>
    </div>
  )
}
