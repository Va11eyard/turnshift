import { TsNavbar } from "./components/turnshift/navbar"
import { TsHero } from "./components/turnshift/hero"
import { TsStats } from "./components/turnshift/stats"
import { TsHowItWorks } from "./components/turnshift/how-it-works"
import { TsResults } from "./components/turnshift/results"
import { TsLimitations } from "./components/turnshift/limitations"
import { TsFaq } from "./components/turnshift/faq"
import { TsCta } from "./components/turnshift/cta"
import { TsFooter } from "./components/turnshift/footer"

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background">
      <TsNavbar />

      <main>
        <TsHero />
        <TsStats />
        <TsHowItWorks />
        <TsResults />
        <TsLimitations />
        <TsFaq />
        <TsCta />
      </main>

      <TsFooter />
    </div>
  )
}
