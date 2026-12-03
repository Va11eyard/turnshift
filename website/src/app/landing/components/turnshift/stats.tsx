"use client"

import { Activity, Radar, TestTube, Waves } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"
import { DotPattern } from "@/components/dot-pattern"

const stats = [
  {
    icon: Activity,
    value: "0.795 to 0.974",
    label: "Episode AUC",
    description: "Anthropic-HH organic lower bound to the PersonaChat upper bound",
  },
  {
    icon: Radar,
    value: "63 / 35 / 20%",
    label: "Detection at FA = 1/1,000",
    description: "Episode detection on PersonaChat / BST / Anthropic-HH",
  },
  {
    icon: TestTube,
    value: "0.7 / 0.1 / 1.17%",
    label: "Length-matched placebo",
    description: "Null control rules out stream length as the sole explanation",
  },
  {
    icon: Waves,
    value: "13,020",
    label: "Evaluation streams",
    description: "Across three public corpora with seeded episode construction",
  },
]

export function TsStats() {
  return (
    <section className="py-16 sm:py-20 relative">
      <div className="absolute inset-0 bg-gradient-to-r from-primary/8 via-transparent to-secondary/20" />
      <DotPattern className="opacity-75" size="md" fadeStyle="circle" />

      <div className="container mx-auto px-4 sm:px-6 lg:px-8 relative">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 md:gap-8">
          {stats.map((stat, index) => (
            <Card key={index} className="bg-background/60 backdrop-blur-sm border-border/50 [--card-spacing:--spacing(6)]">
              <CardContent>
                <div className="flex justify-center mb-5">
                  <div className="p-3 bg-primary/10 rounded-xl">
                    <stat.icon className="size-6 text-primary" />
                  </div>
                </div>
                <div className="flex flex-col gap-1 text-center">
                  <h3 className="text-xl sm:text-2xl font-bold text-foreground">
                    {stat.value}
                  </h3>
                  <p className="font-semibold text-foreground">{stat.label}</p>
                  <p className="text-sm text-muted-foreground">{stat.description}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  )
}
