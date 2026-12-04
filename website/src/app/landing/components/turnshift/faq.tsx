"use client"

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion"
import { Badge } from "@/components/ui/badge"

const faqs = [
  {
    question: "Is TurnShift production-ready?",
    answer:
      "No. It is a single-author research prototype described in a preprint. The detector, evaluation pipeline, and artifacts are public so others can reproduce and extend the work.",
  },
  {
    question: "Does TurnShift detect autonomous AI agents like Claude Mythos?",
    answer:
      "That is not what it was built or evaluated for. TurnShift targets mid-conversation author substitution, an account-takeover proxy. A capable agent that mimics its user's behavior is exactly the adaptive-evasion case the paper lists as unevaluated.",
  },
  {
    question: "What license is the project under?",
    answer:
      "The code is MIT (v1.1.0). The paper is CC BY 4.0 on Zenodo. Third-party datasets and model weights keep their own terms, documented in the repository's THIRD_PARTY_NOTICES.md.",
  },
  {
    question: "How do I reproduce the results?",
    answer:
      "Clone the repository, install with pip, and run the sequential study scripts against the committed score caches. The primary table is reproducible from the committed score export and the CI script. Full steps are in docs/reproducibility.md.",
  },
  {
    question: "Can I use TurnShift in a commercial product?",
    answer:
      "The MIT license permits commercial use of the code. Dataset redistribution has separate upstream terms. If you deploy it, you are responsible for privacy compliance for behavioral profiling and for the residual risks listed in the limitations.",
  },
]

export function TsFaq() {
  return (
    <section id="faq" className="scroll-mt-16 py-24 sm:py-32">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8 max-w-3xl">
        <div className="text-center mb-12">
          <Badge variant="outline" className="mb-4">
            FAQ
          </Badge>
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Questions a reviewer would ask
          </h2>
        </div>

        <Accordion defaultValue={["item-0"]} className="w-full">
          {faqs.map((faq, index) => (
            <AccordionItem key={index} value={`item-${index}`}>
              <AccordionTrigger className="py-4 text-left">
                {faq.question}
              </AccordionTrigger>
              <AccordionContent className="text-muted-foreground">
                {faq.answer}
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </div>
    </section>
  )
}
