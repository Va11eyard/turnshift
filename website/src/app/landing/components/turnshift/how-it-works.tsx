"use client"

import {
  Fingerprint,
  Gauge,
  ListOrdered,
  DatabaseZap,
  FlaskConical,
  Plug,
} from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"

const features = [
  {
    icon: Fingerprint,
    title: "Per-user behavioral profiles",
    description:
      "An EMA embedding centroid plus online temporal statistics capture how a user usually talks and when. Raw message text is never stored.",
  },
  {
    icon: Gauge,
    title: "Calibrated deviation score",
    description:
      "A learned composite scores semantic and temporal deviation per message. The canonical configuration disables the linguistic component after cross-validation.",
  },
  {
    icon: ListOrdered,
    title: "Sequential detection, not thresholding",
    description:
      "A CUSUM statistic accumulates per-user residuals across turns. Alarms fire inside an episode at a fixed false-alarm budget of 1 per 1,000 benign messages.",
  },
  {
    icon: DatabaseZap,
    title: "Privacy-preserving by design",
    description:
      "Profiles hold aggregates only: a centroid and running statistics. Deleting a user is a single key removal.",
  },
  {
    icon: FlaskConical,
    title: "Evaluation with null controls",
    description:
      "Every sequential claim ships with a length-matched placebo, user-clustered bootstrap intervals, and committed score caches.",
  },
  {
    icon: Plug,
    title: "Model-agnostic sidecar",
    description:
      "No retraining and no autoregressive LLM calls at detection time. A sentence-embedding pass and lightweight online statistics are the whole cost.",
  },
]

export function TsHowItWorks() {
  return (
    <section id="how-it-works" className="scroll-mt-16 py-24 sm:py-32 bg-muted/30">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center mb-16">
          <Badge variant="outline" className="mb-4">
            How it works
          </Badge>
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Behavior over turns, not content per message
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Per-message moderation asks whether one request is harmful. TurnShift
            asks whether the person driving the conversation is still the same one.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {features.map((feature) => (
            <Card key={feature.title} className="[--card-spacing:--spacing(6)]">
              <CardHeader className="gap-3">
                <div className="p-3 bg-primary/10 rounded-lg w-fit">
                  <feature.icon className="size-5 text-primary" />
                </div>
                <CardTitle className="text-lg">{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-relaxed text-muted-foreground">{feature.description}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  )
}
