import { Link } from "react-router-dom"
import { ShieldHalf } from "lucide-react"
import { Separator } from "@/components/ui/separator"
import { Github } from "@/components/icons/brand-icons"

const REPO_URL = "https://github.com/Va11eyard/turnshift"
const PAPER_URL = "https://doi.org/10.5281/zenodo.22636670"
const TEMPLATE_URL =
  "https://github.com/shadcnstore/shadcn-dashboard-landing-template"

export function TsFooter() {
  return (
    <footer className="border-t bg-muted/30">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div>
            <div className="flex items-center gap-2 font-semibold mb-3">
              <ShieldHalf className="size-5 text-primary" />
              TurnShift
            </div>
            <p className="text-sm text-muted-foreground max-w-xs">
              Sequential detection of mid-conversation author substitution via
              behavioral user profiling. Research preprint, not a product.
            </p>
          </div>

          <div>
            <h4 className="text-sm font-semibold mb-3">Project</h4>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li>
                <a className="hover:text-foreground" href={REPO_URL} target="_blank" rel="noreferrer">GitHub repository</a>
              </li>
              <li>
                <a className="hover:text-foreground" href={PAPER_URL} target="_blank" rel="noreferrer">Paper (DOI)</a>
              </li>
              <li>
                <Link className="hover:text-foreground" to="/demo">Demo</Link>
              </li>
              <li>
                <a className="hover:text-foreground" href={`${REPO_URL}/blob/main/docs/reproducibility.md`} target="_blank" rel="noreferrer">Reproduction guide</a>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-sm font-semibold mb-3">Licenses</h4>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li>Code: MIT (v1.0.1)</li>
              <li>Paper: CC BY 4.0</li>
              <li>UI template: MIT by ShadcnStore</li>
            </ul>
          </div>
        </div>

        <Separator className="my-8" />

        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-muted-foreground">
          <p>© 2026 Dinmukhammed Mynzhassar. Cite via DOI 10.5281/zenodo.22636670.</p>
          <a
            className="flex items-center gap-1.5 hover:text-foreground"
            href={TEMPLATE_URL}
            target="_blank"
            rel="noreferrer"
          >
            <Github className="size-4" />
            Built on the ShadcnStore dashboard template
          </a>
        </div>
      </div>
    </footer>
  )
}
