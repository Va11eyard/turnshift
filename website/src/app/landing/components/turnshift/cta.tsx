import { Link } from "react-router-dom"
import { ArrowRight, FileText, MonitorPlay } from "lucide-react"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"

const REPO_URL = "https://github.com/Va11eyard/turnshift"
const PAPER_URL = "https://doi.org/10.5281/zenodo.22636671"

export function TsCta() {
  return (
    <section className="py-24 sm:py-32">
      <div className="container relative mx-auto px-4 sm:px-6 lg:px-8">
        <Card className="mx-auto max-w-3xl py-0">
          <CardHeader className="space-y-6 p-8 pb-2 sm:p-14 sm:pb-4">
            <CardTitle className="text-balance text-center text-3xl font-bold tracking-tight sm:text-4xl">
              Read the preprint. Run the code. Check the limits.
            </CardTitle>
            <CardDescription className="mx-auto max-w-xl text-center text-base leading-relaxed">
              Every number on this page traces to a committed artifact. If a
              result cannot be reproduced from the repository, it does not
              belong here.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col items-center justify-center gap-4 p-8 pt-6 sm:flex-row sm:p-14 sm:pt-8">
            <Button
              size="lg"
              className="w-full sm:w-auto"
              nativeButton={false}
              render={<a href={REPO_URL} target="_blank" rel="noreferrer" />}
            >
              GitHub repository
              <ArrowRight data-icon="inline-end" />
            </Button>
            <Button
              variant="outline"
              size="lg"
              className="w-full sm:w-auto"
              nativeButton={false}
              render={<a href={PAPER_URL} target="_blank" rel="noreferrer" />}
            >
              <FileText data-icon="inline-start" />
              Paper (DOI)
            </Button>
            <Button
              variant="outline"
              size="lg"
              className="w-full sm:w-auto"
              nativeButton={false}
              render={<Link to="/demo" />}
            >
              <MonitorPlay data-icon="inline-start" />
              Watch the demo
            </Button>
          </CardContent>
        </Card>
      </div>
    </section>
  )
}
