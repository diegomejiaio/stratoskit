<div align="center">

# StratosKit

### The SaaS Accelerator for Spec-Driven Development

> Ship your multi-tenant SaaS in weeks, not months. Strongly opinionated. AI-ready.

[![Next.js](https://img.shields.io/badge/Next.js_16-black?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React_19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Azure](https://img.shields.io/badge/Azure-0078D4?style=for-the-badge&logo=microsoftazure&logoColor=white)](https://azure.microsoft.com/)

---

[![MIT License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)
[![OpenCode](https://img.shields.io/badge/OpenCode-ready-FF6B6B?style=flat-square&logo=anthropic&logoColor=white)](https://opencode.ai/)
[![GitHub Copilot](https://img.shields.io/badge/Copilot-ready-000?style=flat-square&logo=githubcopilot&logoColor=white)](https://github.com/features/copilot)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen?style=flat-square)](CONTRIBUTING.md)

[Get Started](#quick-start) | [Documentation](docs/) | [Contributing](CONTRIBUTING.md)

</div>

---

## What is StratosKit?

**StratosKit** is an open-source accelerator for building multi-tenant SaaS applications. It combines a modern tech stack with **spec-driven development** methodology, enabling you to go from idea to production faster with AI assistance.

```
Spec-Driven Development = Feature Specs + AI Agents + Opinionated Framework
```

Instead of starting from scratch and making hundreds of micro-decisions, StratosKit provides:

- **Pre-configured stack** - Every technology choice is made
- **AI agent guidelines** - Your AI tools understand the codebase
- **Feature spec templates** - Document before you code
- **Multi-tenant architecture** - Built-in from day one
- **Production-ready patterns** - BFF, queues, workers, logging

---

## The Spec-Driven Approach

StratosKit is designed around a simple workflow:

```
┌─────────────────────────────────────────────────────────────────┐
│  1. SPEC          2. PLAN           3. BUILD         4. SHIP   │
│                                                                 │
│  Write feature    AI breaks it      AI implements    Deploy    │
│  specification    into tasks        with guidance    to Azure  │
│                                                                 │
│  /docs/features/  TodoWrite         Code + Tests     CI/CD     │
│  *.md             Task breakdown    Review           Bicep IaC │
└─────────────────────────────────────────────────────────────────┘
```

### Why Specs First?

| Without Specs | With Specs |
|---------------|------------|
| AI guesses requirements | AI follows clear requirements |
| Inconsistent patterns | Consistent architecture |
| Rework and refactoring | Right the first time |
| "It works on my machine" | Production-ready from start |

---

## Tech Stack

Every choice has been made. No analysis paralysis.

<table>
<tr>
<td width="50%" valign="top">

### Frontend
- **Next.js 16** - Static export (no SSR complexity)
- **React 19** - Latest features
- **TypeScript 5** - Strict mode
- **Tailwind 4** - Utility-first CSS
- **shadcn/ui** - Accessible components
- **TanStack Query** - Server state
- **Zod** - Validation
- **Clerk** - Authentication

</td>
<td width="50%" valign="top">

### Backend
- **FastAPI** - Modern Python API
- **Motor** - Async MongoDB
- **structlog** - Structured logging
- **Azure Queue** - Background jobs
- **Clerk** - JWT verification

</td>
</tr>
<tr>
<td width="50%" valign="top">

### Infrastructure
- **Azure Container Apps** - Serverless containers
- **Cosmos DB** - MongoDB API
- **Azure Storage** - Queues & Blobs
- **Key Vault** - Secrets
- **Bicep** - Infrastructure as Code

</td>
<td width="50%" valign="top">

### AI Tooling
- **OpenCode agents** - Custom AI assistants
- **GitHub Copilot** - Auto-configured
- **spec-kit** - Feature planning (optional)

</td>
</tr>
</table>

---

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│     BFF     │────▶│  Cosmos DB  │
│  (Next.js)  │     │  (FastAPI)  │     │  (MongoDB)  │
└─────────────┘     └──────┬──────┘     └─────────────┘
                          │
                          ▼
                   ┌─────────────┐
                   │    Queue    │
                   │   (Azure)   │
                   └──────┬──────┘
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
   ┌───────────┐   ┌───────────┐   ┌───────────┐
   │  Worker   │   │  Worker   │   │ Scheduler │
   │     A     │   │     B     │   │   (Cron)  │
   └───────────┘   └───────────┘   └───────────┘
```

### Key Patterns

| Pattern | What it means |
|---------|---------------|
| **BFF** | Frontend only talks to BFF; BFF orchestrates everything |
| **Multi-tenant** | All queries filter by `tenant_id` automatically |
| **Queue-based** | Heavy work goes to workers via Azure Queue |
| **Soft delete** | Never hard delete; use `deleted_at` timestamp |
| **Idempotent** | Workers deduplicated by `message_id` |

---

## Quick Start

### Prerequisites

```bash
node --version      # v22+
pnpm --version      # 9+
python --version    # 3.12+
uv --version        # latest (https://astral.sh/uv)
docker --version    # latest
```

### 1. Use this template

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/stratoskit.git my-saas
cd my-saas

# Or use GitHub's template feature (recommended)
```

### 2. Install dependencies

```bash
# Frontend
cd front && pnpm install && cd ..

# Backend
cd back/bff && uv sync && cd ../..

# OpenCode plugins (optional)
cd .opencode && pnpm install && cd ..
```

### 3. Configure environment

```bash
cp front/.env.example front/.env.local
cp back/bff/.env.example back/bff/.env
```

### 4. Start development

```bash
# Option A: Docker Compose (recommended)
docker compose up -d

# Option B: Manual
docker run -d --name mongodb -p 27017:27017 mongo:7

# Terminal 1: Frontend (http://localhost:3000)
cd front && pnpm dev

# Terminal 2: Backend (http://localhost:8000)
cd back/bff && uv run uvicorn main:app --reload --port 8000
```

### 5. Start building

```bash
# Open your AI coding tool
opencode  # or cursor, windsurf, etc.

# Create your first feature spec
# See docs/features/ for templates
```

---

## AI-Ready Development

StratosKit is built to work seamlessly with AI coding tools.

### OpenCode Agents

Pre-configured agents in `.opencode/agent/`:

| Agent | Purpose |
|-------|---------|
| `reviewer` | Code review against project conventions |
| `planner` | Break down features into tasks |
| `feature` | Create and refine specs |
| `debugger` | Debug across BFF, workers, queues |
| `infra` | Azure and Bicep assistance |

### GitHub Copilot

Auto-configured via `.github/copilot-instructions.md` with:
- Code conventions and patterns
- Project-specific restrictions
- Architecture guidelines

### Any AI Tool

The `AGENTS.md` file provides context for any AI assistant:
- Project structure
- Code style guidelines
- Architecture principles
- Key documentation links

---

## Project Structure

```
.
├── .opencode/              # AI agent configuration
│   ├── agent/              # Custom agents
│   └── command/            # Custom commands
│
├── .github/                # GitHub configuration
│   ├── copilot-instructions.md
│   ├── prompts/            # Reusable prompts
│   └── workflows/          # CI/CD
│
├── front/                  # Next.js frontend
│   ├── src/
│   │   ├── app/            # App Router pages
│   │   ├── components/     # UI components
│   │   ├── hooks/          # React hooks
│   │   ├── lib/            # Utilities
│   │   ├── providers/      # Context providers
│   │   └── types/          # TypeScript types
│   └── ...
│
├── back/
│   ├── shared/             # Shared Python library
│   ├── bff/                # Backend for Frontend
│   ├── scheduler/          # Cron jobs
│   └── worker-template/    # Worker template
│
├── infra/                  # Azure Bicep IaC
│   ├── main.bicep
│   ├── modules/
│   └── deploy.sh
│
├── docs/                   # Documentation
│   ├── architecture/       # System design
│   ├── guidelines/         # Development standards
│   └── features/           # Feature specs
│
├── AGENTS.md               # AI agent guidelines
├── SETUP.md                # Detailed setup guide
└── CONTRIBUTING.md         # Contribution guide
```

---

## Strong Opinions

StratosKit makes decisions so you don't have to:

### Frontend
- `'use client'` always - No SSR complexity
- **shadcn/ui** for UI - Never custom if shadcn has it
- **TanStack Query** - Never useEffect + fetch
- **Strict TypeScript** - Never `any`

### Backend
- **Async everywhere** - Motor, httpx, never blocking
- **Type hints** - On every function
- **structlog** - Never print statements
- **tenant_id** - On all queries

### Infrastructure
- **Azure Container Apps** - No VMs, no K8s management
- **Cosmos DB serverless** - Pay per request
- **Managed Identity** - No connection strings in code
- **Bicep** - No Terraform, no ARM templates

---

## Documentation

| Document | Description |
|----------|-------------|
| [SETUP.md](SETUP.md) | Complete setup guide |
| [AGENTS.md](AGENTS.md) | AI agent guidelines |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute |
| [docs/architecture/](docs/architecture/) | System architecture |
| [docs/guidelines/](docs/guidelines/) | Development standards |
| [docs/features/](docs/features/) | Feature specs |

---

## Deployment

### Azure Infrastructure

```bash
cd infra
./deploy.sh dev myapp eastus
```

Creates: Container Apps, Cosmos DB, Storage, Key Vault, Static Web App, Container Registry.

See [docs/guidelines/infrastructure.md](docs/guidelines/infrastructure.md) for details.

---

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Ways to contribute

- Report bugs and request features
- Improve documentation
- Add new AI agent capabilities
- Enhance the starter templates
- Share your experience

---

## Community

- [GitHub Discussions](https://github.com/YOUR_USERNAME/stratoskit/discussions) - Questions and ideas
- [GitHub Issues](https://github.com/YOUR_USERNAME/stratoskit/issues) - Bug reports

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

<div align="center">

**Built for developers who want to ship, not configure.**

[Get Started](#quick-start) | [Read the Docs](docs/) | [Contribute](CONTRIBUTING.md)

</div>
