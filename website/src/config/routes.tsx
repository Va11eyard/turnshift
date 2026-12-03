import type { ComponentType } from "react"
import { Navigate, type RouteObject } from "react-router-dom"

/**
 * Both pages are code-split. With the data router, a route's code is loaded
 * *before* the navigation commits: the current page stays on screen and the
 * root layout shows a progress bar until the next page is ready.
 */
function page(load: () => Promise<{ default: ComponentType }>) {
  return async () => ({ Component: (await load()).default })
}

export const routes: RouteObject[] = [
  { path: "/", lazy: page(() => import("@/app/landing/page")) },
  { path: "/demo", lazy: page(() => import("@/app/demo/page")) },
  // Old address of the landing page, and anything unknown, go home.
  { path: "*", element: <Navigate to="/" replace /> },
]
