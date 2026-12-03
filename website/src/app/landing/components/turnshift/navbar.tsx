"use client"

import { useState } from "react"
import { Link } from "react-router-dom"
import { Menu, ShieldHalf } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet"
import { Github } from "@/components/icons/brand-icons"
import { ModeToggle } from "@/components/mode-toggle"

const PAPER_URL = "https://doi.org/10.5281/zenodo.22636671"
const REPO_URL = "https://github.com/Va11eyard/turnshift"

const navigationItems = [
  { name: "How it works", href: "#how-it-works" },
  { name: "Results", href: "#results" },
  { name: "Limitations", href: "#limitations" },
  { name: "FAQ", href: "#faq" },
  { name: "Demo", href: "/demo" },
]

function scrollTo(targetId: string) {
  if (targetId.startsWith("#")) {
    document.querySelector(targetId)?.scrollIntoView({ behavior: "smooth" })
  }
}

export function TsNavbar() {
  const [isOpen, setIsOpen] = useState(false)

  return (
    <header className="sticky top-0 z-50 w-full border-b bg-background/80 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex h-16 items-center justify-between">
          {/* Brand */}
          <a href="#hero" className="flex items-center gap-2 font-semibold text-lg">
            <ShieldHalf className="size-6 text-primary" />
            TurnShift
          </a>

          {/* Desktop nav */}
          <nav className="hidden md:flex items-center gap-6">
            {navigationItems.map((item) =>
              item.href.startsWith("#") ? (
                <button
                  key={item.name}
                  onClick={() => scrollTo(item.href)}
                  className="text-sm text-muted-foreground hover:text-foreground transition-colors cursor-pointer"
                >
                  {item.name}
                </button>
              ) : (
                <Link
                  key={item.name}
                  to={item.href}
                  className="text-sm text-muted-foreground hover:text-foreground transition-colors"
                >
                  {item.name}
                </Link>
              )
            )}
          </nav>

          <div className="hidden md:flex items-center gap-2">
            <ModeToggle />
            <Button variant="outline" size="sm" nativeButton={false} render={<a href={REPO_URL} target="_blank" rel="noreferrer" />}>
              <Github data-icon="inline-start" />
              GitHub
            </Button>
            <Button size="sm" nativeButton={false} render={<a href={PAPER_URL} target="_blank" rel="noreferrer" />}>
              Read the paper
            </Button>
          </div>

          {/* Mobile */}
          <div className="flex md:hidden items-center gap-2">
            <ModeToggle />
            <Sheet open={isOpen} onOpenChange={setIsOpen}>
              <SheetTrigger
                render={
                  <Button variant="ghost" size="icon" aria-label="Open menu">
                    <Menu />
                  </Button>
                }
              />
              <SheetContent side="right" className="w-72">
                <div className="flex items-center justify-between mb-6">
                  <span className="flex items-center gap-2 font-semibold">
                    <ShieldHalf className="size-5 text-primary" />
                    TurnShift
                  </span>
                </div>
                <nav className="flex flex-col gap-4">
                  {navigationItems.map((item) =>
                    item.href.startsWith("#") ? (
                      <button
                        key={item.name}
                        onClick={() => {
                          setIsOpen(false)
                          scrollTo(item.href)
                        }}
                        className="text-left text-sm text-muted-foreground hover:text-foreground cursor-pointer"
                      >
                        {item.name}
                      </button>
                    ) : (
                      <Link
                        key={item.name}
                        to={item.href}
                        onClick={() => setIsOpen(false)}
                        className="text-sm text-muted-foreground hover:text-foreground"
                      >
                        {item.name}
                      </Link>
                    )
                  )}
                </nav>
                <div className="flex flex-col gap-2 mt-8">
                  <Button variant="outline" nativeButton={false} render={<a href={REPO_URL} target="_blank" rel="noreferrer" />}>
                    <Github data-icon="inline-start" />
                    GitHub
                  </Button>
                  <Button nativeButton={false} render={<a href={PAPER_URL} target="_blank" rel="noreferrer" />}>
                    Read the paper
                  </Button>
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </div>
      </div>
    </header>
  )
}
