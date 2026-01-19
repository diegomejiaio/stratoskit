---
description: Create a new feature specification
---

Create a feature spec in `/docs/features/{name}.md` using this structure:

## User Input

```text
$ARGUMENTS
```

## Template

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

## Instructions

1. Ask the user for the feature name if not provided in $ARGUMENTS
2. Determine the next feature number by checking existing files in `/docs/features/`
3. Create the spec file at `/docs/features/{number}-{name}.md`
4. Fill in the template based on user requirements
5. Ask clarifying questions if needed
