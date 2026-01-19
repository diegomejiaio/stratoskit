# New Feature

Create a feature spec in `/docs/features/{name}.md` using this structure:

```markdown
# {Feature Name}

**Branch**: `{number}-{name}`
**Status**: Draft

## Problem
What problem does this solve? (1-2 sentences)

## Solution Overview

Use Mermaid diagrams to visualize the solution quickly:

```mermaid
flowchart LR
    A[Actor] -->|1. Request| B[Service]
    B -->|2. Process| C[(Database)]
    C -->|3. Result| B
    B -->|4. Response| A
```

Or sequence diagram for complex flows:

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant B as Backend
    participant D as Database
    
    U->>F: Action
    F->>B: API Call
    B->>D: Query
    D-->>B: Result
    B-->>F: Response
    F-->>U: Update UI
```

Or both if relevant and not redundant.

## User Stories (optional)

### US-1: {Title} (P1)
As a {role}, I want to {action} so that {benefit}.

**Acceptance**:
- Given {context}, when {action}, then {result}

## APIs

| Step | Endpoint | Body |
|------|----------|------|
| 1 | `METHOD /path` | `{ field }` |

## Data Changes
- `collection`: add field `name` (type)

## Done
- [ ] API implemented
- [ ] Tests passing
- [ ] Docs updated
```
