# Next.js Guidelines

Multi-tenant SaaS template. **Static export (SPA)**, no SSR.

## Stack
Next.js 16 (`output: 'export'`) | React 19 | TypeScript 5 strict | Tailwind 4 | shadcn/ui | TanStack Query 5 | Framer Motion 12 | Clerk | Zod 4

## Core Rules

| ALWAYS | NEVER |
|--------|-------|
| `'use client'` on pages | SSR/Server Components |
| shadcn/ui for UI | Custom UI components |
| Typed interfaces | `any` in TypeScript |
| English code/comments | Hardcode colors |

## Structure
```
src/
├── app/(public)/, (app)/, (admin)/   # Routes
├── components/ui/                     # shadcn (DO NOT TOUCH)
├── components/motion/                 # FadeIn, ScaleIn, HoverLift
├── hooks/use-*.ts                     # TanStack Query hooks
├── lib/api.ts, utils.ts
└── types/
```

---

## State Management

| Case | Use |
|------|-----|
| Local UI (modal, toggle) | `useState` |
| API data | TanStack Query |
| Cache, refetch | TanStack Query |
| Auth/user | Clerk hooks |
| Global UI (sidebar) | Zustand |

```tsx
// BAD
useEffect(() => { fetch('/api').then(setData) }, [])

// GOOD
const { data } = useQuery({ queryKey: ['key'], queryFn: fetchFn })
```

---

## Pagination and Search

### Paginated Response (type)
```tsx
interface CursorPaginatedResponse<T> {
  items: T[]
  total_count?: number           // Real total for stats
  next_cursor?: string
  has_more: boolean
}
```

### Infinite Query Hook
```tsx
useInfiniteQuery({
  queryKey: ['items', params],
  queryFn: ({ pageParam }) => api.get('/items', { cursor: pageParam, ...params }),
  getNextPageParam: (last) => last.has_more ? last.next_cursor : undefined,
})
```

### Search: Local-first → Server fallback
1. User types → filter loaded data (instant)
2. No local results → debounce 400ms → server
3. Show spinner while searching

```tsx
const [search, setSearch] = useState('')
const [debouncedSearch, setDebouncedSearch] = useState('')

const localFiltered = items.filter(i => i.name.includes(search))

useEffect(() => {
  if (localFiltered.length > 0 || !search) return setDebouncedSearch('')
  const t = setTimeout(() => setDebouncedSearch(search), 400)
  return () => clearTimeout(t)
}, [search, localFiltered.length])
```

### Filters: Backend or Frontend?

| Filter | Backend | Reason |
|--------|---------|--------|
| `is_active`, `status` | ✅ | Affects pagination |
| `search` | ✅ | Data not loaded |
| Sorting | ✅ | Page consistency |

---

## UI Patterns

### Stats from backend (DON'T count local array)
```tsx
const total = data?.pages[0]?.total_count ?? 0
```

### Filters with labels
```tsx
<div className="flex flex-col gap-1">
  <label className="text-xs text-muted-foreground">Status</label>
  <Select value={filter} onValueChange={setFilter}>...</Select>
</div>
```

### "Load more" (only without active search)
```tsx
{hasNextPage && !searchQuery && (
  <Button onClick={() => fetchNextPage()}>Load more</Button>
)}
```

---

## Animations

| Component | Usage |
|-----------|-------|
| `<FadeIn>` | Section entrance |
| `<ScaleIn>` | Modals |
| `<HoverLift>` | Interactive cards |

DON'T animate: scroll, pagination, tooltips, inputs, large tables

---

## Auth (Clerk) - Static Export

```tsx
// Client-side (Static Export)
import { useAuth } from '@clerk/nextjs'
const { isSignedIn, has } = useAuth()
if (!has?.({ permission: 'org:feature:access' })) return <AccessDenied />

// DON'T use (requires SSR)
import { auth } from '@clerk/nextjs/server'
```

**Double protection:** Frontend = UX, Backend = REAL Security

---

## Forms
```tsx
const schema = z.object({ name: z.string().min(1) })
const { register, handleSubmit, formState: { errors } } = useForm({
  resolver: zodResolver(schema)
})
```

---

## shadcn/ui
Installed: `button card input select badge table dropdown-menu dialog tooltip separator skeleton`

Add: `npx shadcn@latest add [component]`

NEVER create UI component if it exists in shadcn

---

## PR Checklist
- [ ] `'use client'` on pages
- [ ] UI = shadcn/ui
- [ ] Typed interfaces, no `any`
- [ ] FadeIn on main sections
