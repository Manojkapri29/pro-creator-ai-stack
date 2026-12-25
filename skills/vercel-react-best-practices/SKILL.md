---
name: vercel-react-best-practices
description: React and Next.js performance optimization guidelines from Vercel Engineering. Use when writing, reviewing, or refactoring React/Next.js code, components, data fetching, bundle optimization, or rendering performance.
---
# Vercel React & Next.js Best Practices

Apply these prioritized performance & architecture rules from `vercel-labs/agent-skills` whenever writing or refactoring React / Next.js code.

## 1. Eliminating Waterfalls (CRITICAL)
- Check cheap synchronous conditions before `await`ing remote calls or flags.
- Move `await` into the specific branch where the value is actually needed.
- Parallelize independent async calls with `Promise.all()` instead of sequential `await`s.
- In API routes / Server Components, start promises early and `await` late.
- Wrap slow async subtrees in `<Suspense>` boundaries to stream UI progressively.

## 2. Bundle Size Optimization (CRITICAL)
- Import directly from modules instead of giant barrel files (`index.ts` re-exports).
- Lazy-load heavy editors, charts, or 3D components via `React.lazy()` / `next/dynamic`.
- Defer analytics and non-critical third-party scripts until after hydration.
- Preload heavy route/modal chunks on hover/focus for instant perceived speed.

## 3. Server-Side Performance (HIGH)
- Always authenticate Server Actions just like API routes.
- Use `React.cache()` for per-request deduplication; avoid shared mutable module state in SSR/RSC.
- Minimize serialized props passed from Server Components to Client Components.
- Hoist static I/O (fonts, schemas, constants) to module scope.

## 4. Re-render & Rendering Optimization (MEDIUM)
- Derive state during render instead of syncing state inside `useEffect`.
- Put interaction side effects inside event handlers, not `useEffect`.
- Never define components inline inside another component's render function.
- Use functional `setState(prev => ...)` and lazy `useState(() => compute())` for expensive initializers.
- Use `startTransition` / `useDeferredValue` to keep typing & clicks responsive during heavy updates.
- Prefer ternary (`cond ? <A /> : null`) over `count && <A />` (avoids rendering `0`).
- Use `content-visibility: auto` for long lists and animate wrapper `<div>`s instead of raw SVG paths.
- Use `Set`/`Map` for O(1) lookups inside loops and `toSorted()` for immutable sorting.