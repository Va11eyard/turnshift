import { Link } from "react-router-dom"
import { ArrowRight, FileText, ShieldAlert } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { CusumChart } from "@/components/cusum-chart"
import { DotPattern } from "@/components/dot-pattern"
import { changeTurnOf, demoConversations, demoMeta } from "@/data/demo-traces"

const REPO_URL = "https://github.com/Va11eyard/turnshift"
const PAPER_URL = "https://doi.org/10.5281/zenodo.22636670"

// First detected stream from the paper's Blended Skill Talk scores (see /demo).
const example = demoConversations[0]

export function TsHero() {
  return (
    <section id="hero" className="relative scroll-mt-16 overflow-hidden pt-20 pb-20 sm:pt-24 sm:pb-24">
      <div className="absolute inset-0">
        <DotPattern className="opacity-100" size="md" fadeStyle="ellipse" />
      </div>

      <div className="container mx-auto px-4 sm:px-6 lg:px-8 relative">
        <div className="mx-auto max-w-4xl text-center">
          <div className="mb-8 flex justify-center">
            <Badge variant="outline" className="h-auto px-4 py-2 border-foreground rounded-2xl text-center whitespace-normal sm:whitespace-nowrap sm:rounded-4xl">
              <FileText className="size-4" />
              Research preprint with public code, data, and a placebo control
            </Badge>
          </div>

          <h1 className="mb-6 text-4xl font-bold tracking-tight sm:text-6xl lg:text-7xl">
            Detect when a conversation
            <span className="bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">
              {" "}
              changes hands
            </span>
          </h1>

          <p className="mx-auto mb-10 max-w-2xl text-lg text-muted-foreground sm:text-xl">
            TurnShift is a research prototype that detects a change of author
            in the middle of an LLM chat, a proxy for account takeover. It
            profiles each user's behavior, accumulates embedding residuals with
            CUSUM, and alarms at a fixed false-alarm budget instead of a fixed
            threshold.
          </p>

          <div className="flex flex-col gap-4 sm:flex-row sm:justify-center">
            <Button size="lg" className="text-base cursor-pointer" nativeButton={false} render={<a href={REPO_URL} target="_blank" rel="noreferrer" />}>
              Get the code
              <ArrowRight data-icon="inline-end" />
            </Button>
            <Button variant="outline" size="lg" className="text-base cursor-pointer" nativeButton={false} render={<a href={PAPER_URL} target="_blank" rel="noreferrer" />}>
              <FileText data-icon="inline-start" />
              Read the paper
            </Button>
            <Button variant="outline" size="lg" className="text-base cursor-pointer" nativeButton={false} render={<Link to="/demo" />}>
              Watch the demo
            </Button>
          </div>
        </div>

        {/* Hero visual: a real trace from the experiment */}
        <div className="mx-auto mt-20 max-w-4xl">
          <div className="relative">
            <div className="absolute top-2 lg:-top-6 left-1/2 transform -translate-x-1/2 w-[90%] h-24 lg:h-64 bg-primary/40 rounded-full blur-3xl" />
            <Card className="relative shadow-2xl [--card-spacing:--spacing(6)]">
              <CardHeader className="flex flex-row items-center justify-between gap-4">
                <div className="space-y-1.5">
                  <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                    <ShieldAlert className="size-5 text-destructive" />
                    Alarm: possible change of author
                  </CardTitle>
                  <CardDescription>
                    {example.id} · turn {example.alarm_turn} · score above the
                    line for 1 false alarm per 1,000 messages
                  </CardDescription>
                </div>
                <Badge variant="destructive">alarm</Badge>
              </CardHeader>
              <CardContent>
                <CusumChart
                  scores={example.turns.map((turn) => turn.score)}
                  threshold={demoMeta.threshold}
                  changeTurn={changeTurnOf(example)}
                  alarmTurn={example.alarm_turn}
                  className="h-48 sm:h-64"
                />
                <p className="mt-3 text-xs text-muted-foreground">
                  A real stream from the paper's {demoMeta.corpus} scores, where{" "}
                  {Math.round(demoMeta.detection_rate * 100)}% of substitutions are
                  caught.{" "}
                  <Link className="underline underline-offset-4" to="/demo">
                    Replay it message by message
                  </Link>
                  , including one the detector misses.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </section>
  )
}
