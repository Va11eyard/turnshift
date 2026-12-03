"use client"

import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"

const sequentialRows = [
  {
    corpus: "PersonaChat",
    episodes: "300 / 5,000 streams",
    auc: "0.974 (0.963 to 0.983)",
    detection: "63.0% (57.7 to 68.3)",
    delay: "4",
    placebo: "0.7%",
  },
  {
    corpus: "Blended Skill Talk",
    episodes: "300 / 3,020 streams",
    auc: "0.900 (0.879 to 0.919)",
    detection: "35.0% (29.7 to 40.3)",
    delay: "5",
    placebo: "0.1%",
  },
  {
    corpus: "Anthropic-HH (organic)",
    episodes: "300 / 5,000 streams",
    auc: "0.795 (0.767 to 0.821)",
    detection: "20.0% (16.0 to 24.7)",
    delay: "5.5",
    placebo: "1.17%",
  },
]

const perMessageRows = [
  {
    dataset: "Blended Skill Talk",
    users: "453 users / 2,182 messages",
    auroc: "0.723 (0.630 to 0.813)",
    prauc: "0.495 (0.386 to 0.611)",
    r1: "0.405 (0.297 to 0.523)",
  },
  {
    dataset: "Anthropic-HH",
    users: "750 users / 4,041 messages",
    auroc: "0.740 (0.692 to 0.788)",
    prauc: "0.386 (0.309 to 0.466)",
    r1: "0.318 (0.240 to 0.399)",
  },
]

export function TsResults() {
  return (
    <section id="results" className="scroll-mt-16 py-24 sm:py-32">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center mb-12">
          <Badge variant="outline" className="mb-4">
            Results
          </Badge>
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Reported against a null control, with intervals
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Primary sequential detector: CUSUM over per-user embedding residuals.
            Intervals are 95% percentile bootstrap, 2,000 user-clustered resamples.
          </p>
        </div>

        <Card className="[--card-spacing:--spacing(6)]">
          <CardHeader className="gap-2.5">
            <CardTitle>Sequential author-substitution detection</CardTitle>
            <CardDescription>
              Detection rate within the episode at a false-alarm budget of 1 per
              1,000 benign messages. Placebo: same length, same CUSUM state,
              same-author residuals.
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Corpus</TableHead>
                  <TableHead>Episodes</TableHead>
                  <TableHead>Episode AUC (95% CI)</TableHead>
                  <TableHead>Detection @ FA 1/1,000 (95% CI)</TableHead>
                  <TableHead>Median delay</TableHead>
                  <TableHead>Placebo</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {sequentialRows.map((row) => (
                  <TableRow key={row.corpus}>
                    <TableCell className="font-medium">{row.corpus}</TableCell>
                    <TableCell>{row.episodes}</TableCell>
                    <TableCell>{row.auc}</TableCell>
                    <TableCell>{row.detection}</TableCell>
                    <TableCell>{row.delay} msgs</TableCell>
                    <TableCell>{row.placebo}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Card className="mt-10 [--card-spacing:--spacing(6)]">
          <CardHeader className="gap-2.5">
            <CardTitle>Hybrid per-message detector on the primary slices</CardTitle>
            <CardDescription>
              Learned residual scorer with heuristic overrides, on BST and
              Anthropic-HH. PersonaChat is excluded from the primary table
              (diagnostic only, 6 positives).
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Dataset</TableHead>
                  <TableHead>Users / messages</TableHead>
                  <TableHead>AUROC (95% CI)</TableHead>
                  <TableHead>PR-AUC (95% CI)</TableHead>
                  <TableHead>Recall @ 1% FPR (95% CI)</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {perMessageRows.map((row) => (
                  <TableRow key={row.dataset}>
                    <TableCell className="font-medium">{row.dataset}</TableCell>
                    <TableCell>{row.users}</TableCell>
                    <TableCell>{row.auroc}</TableCell>
                    <TableCell>{row.prauc}</TableCell>
                    <TableCell>{row.r1}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <p className="mt-4 text-sm text-muted-foreground">
              These are proxy-task estimates on public corpora, not measurements
              on real account-takeover incidents. A donor swap changes both author
              and topic, and the placebo controls stream length, not topic.
            </p>
          </CardContent>
        </Card>
        <Card className="mt-8 [--card-spacing:--spacing(6)]">
          <CardHeader>
            <CardTitle>Donor controls (cusum_embed at FA 1/1,000)</CardTitle>
            <CardDescription>
              Same stream geometry and thresholds; only the donor segment
              changes. Topic-matched donors keep detection within a point on
              PersonaChat and cost about nine points on BST, far above placebo.
              Style-matched donors (mimicry) are the real degradation.
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Corpus</TableHead>
                  <TableHead>Condition</TableHead>
                  <TableHead>Episode AUC</TableHead>
                  <TableHead>Detection @ FA 1/1,000</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow>
                  <TableCell className="font-medium">PersonaChat</TableCell>
                  <TableCell>Random donor</TableCell>
                  <TableCell>0.974</TableCell>
                  <TableCell>63.0%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell />
                  <TableCell>Topic-matched donor</TableCell>
                  <TableCell>0.969</TableCell>
                  <TableCell>62.0%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell />
                  <TableCell>Mimicry (nearest centroid)</TableCell>
                  <TableCell>0.870</TableCell>
                  <TableCell>35.0%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell />
                  <TableCell>Surface paraphrase</TableCell>
                  <TableCell>0.973</TableCell>
                  <TableCell>63.3%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell />
                  <TableCell>Length-matched placebo</TableCell>
                  <TableCell colSpan={2}>0.7%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell className="font-medium">BST</TableCell>
                  <TableCell>Random donor</TableCell>
                  <TableCell>0.900</TableCell>
                  <TableCell>35.0%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell />
                  <TableCell>Topic-matched donor</TableCell>
                  <TableCell>0.857</TableCell>
                  <TableCell>25.7%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell />
                  <TableCell>Surface paraphrase</TableCell>
                  <TableCell>0.899</TableCell>
                  <TableCell>34.7%</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell />
                  <TableCell>Length-matched placebo</TableCell>
                  <TableCell colSpan={2}>0.1%</TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </section>
  )
}
