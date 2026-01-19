# Contributing to StratosKit

Thank you for your interest in contributing to StratosKit! This document provides guidelines and instructions for contributing.

## Code of Conduct

By participating in this project, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md).

## How Can I Contribute?

### Reporting Bugs

Before creating a bug report, please check existing issues to avoid duplicates. When creating a bug report, include:

- **Clear title** describing the issue
- **Steps to reproduce** the behavior
- **Expected behavior** vs actual behavior
- **Environment details** (OS, Node version, Python version, etc.)
- **Screenshots or logs** if applicable

### Suggesting Features

Feature requests are welcome! Please:

1. Check if the feature has already been requested
2. Describe the problem you're trying to solve
3. Explain your proposed solution
4. Consider if this fits StratosKit's opinionated philosophy

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests and linting
5. Commit with clear messages
6. Push to your fork
7. Open a Pull Request

## Development Setup

### Prerequisites

```bash
node --version      # v22+
pnpm --version      # 9+
python --version    # 3.12+
uv --version        # latest
docker --version    # latest
```

### Getting Started

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/stratoskit.git
cd stratoskit

# Install frontend dependencies
cd front && pnpm install && cd ..

# Install backend dependencies
cd back/bff && uv sync && cd ../..

# Start development environment
docker compose up -d
```

## Coding Standards

StratosKit is strongly opinionated. Please follow these conventions:

### Frontend (TypeScript/React)

```tsx
// ALWAYS use client components
'use client'

// ALWAYS use TanStack Query for data fetching
const { data } = useQuery({ queryKey: ['key'], queryFn: fetchFn })

// NEVER use useEffect for data fetching
// NEVER use `any` type
// ALWAYS use shadcn/ui components when available
```

### Backend (Python)

```python
# ALWAYS use async functions
async def get_user(user_id: str) -> User | None:
    return await db.users.find_one({"_id": user_id})

# ALWAYS include type hints
# ALWAYS use structlog for logging
# NEVER use print statements
# NEVER use sync database calls
```

### Commit Messages

Use clear, descriptive commit messages:

```
feat: add user profile page
fix: resolve authentication redirect loop
docs: update setup instructions
refactor: simplify queue consumer logic
test: add integration tests for BFF
```

## Testing

### Frontend

```bash
cd front
pnpm lint        # ESLint
pnpm build       # Build check
```

### Backend

```bash
cd back/bff
uv run pytest              # All tests
uv run ruff check .        # Lint
uv run ruff format .       # Format
uv run mypy .              # Type check
```

## Pull Request Process

1. **Update documentation** if your changes affect it
2. **Add tests** for new functionality
3. **Ensure CI passes** (lint, tests, build)
4. **Request review** from maintainers
5. **Address feedback** promptly

### PR Title Format

```
feat: short description
fix: short description
docs: short description
refactor: short description
test: short description
chore: short description
```

## Project Structure

When adding new features, follow the existing structure:

```
front/src/
├── components/{domain}/     # Domain-specific components
├── hooks/use-{name}.ts      # Custom hooks
├── lib/{name}.ts            # Utilities
└── types/{name}.ts          # Type definitions

back/bff/
├── api/{name}.py            # API routes
├── services/{name}.py       # Business logic
└── tests/test_{name}.py     # Tests

docs/
├── architecture/            # System design docs
├── guidelines/              # Development standards
└── features/                # Feature specifications
```

## Areas for Contribution

### Good First Issues

Look for issues labeled `good first issue`:
- Documentation improvements
- Bug fixes with clear reproduction steps
- Test coverage improvements

### Larger Contributions

For larger changes, please open an issue first to discuss:
- New AI agent capabilities
- Additional infrastructure providers
- Major architectural changes
- New starter templates

## Questions?

- Open a [GitHub Discussion](https://github.com/YOUR_USERNAME/stratoskit/discussions)
- Check existing [Issues](https://github.com/YOUR_USERNAME/stratoskit/issues)

---

Thank you for contributing to StratosKit!
