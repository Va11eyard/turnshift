"use client"

import { AlertTriangle } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"

const limitations = [
  {
    title: "Proxy labels, not real incidents",
    body: "Episodes are synthetic donor substitutions. No validated real-world account-takeover data was available.",
  },
  {
    title: "Topic confounding (bounded)",
    body: "A donor swap changes author and topic together. A topic-matched donor control keeps detection at 62%/26% versus 63%/35% for random donors, so the signal is predominantly authorship, but the match is approximate.",
  },
  {
    title: "Cold start",
    body: "Calibrated profiling assumes at least 10 prior messages. On PersonaChat, 65% of test users fall below that.",
  },
  {
    title: "Mimicry cuts detection",
    body: "Nearest-centroid donors drop PersonaChat detection from 63% to 35% at the strict budget. Surface paraphrase does not evade (63.3%); stronger neural paraphrase is untested.",
  },
  {
    title: "Text-only, one encoder",
    body: "No voice, keystroke, or device signals. All results use the MiniLM sentence encoder.",
  },
  {
    title: "Research prototype",
    body: "Single-author preprint. Not audited, not certified, and not offered as a product.",
  },
]

export function TsLimitations() {
  return (
    <section id="limitations" className="scroll-mt-16 py-24 sm:py-32 bg-muted/30">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center mb-12">
          <Badge variant="outline" className="mb-4">
            Limitations
          </Badge>
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            What TurnShift does not show
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            The honest version of the results matters more than the headline
            numbers. These bounds are from the paper itself.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {limitations.map((item) => (
            <Card key={item.title} className="[--card-spacing:--spacing(6)] border-destructive/30">
              <CardContent className="gap-3">
                <div className="flex items-center gap-2.5 mb-1">
                  <AlertTriangle className="size-4 text-destructive" />
                  <h3 className="font-semibold">{item.title}</h3>
                </div>
                <p className="text-sm leading-relaxed text-muted-foreground">{item.body}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  )
}
