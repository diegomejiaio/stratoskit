# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in StratosKit, please report it responsibly.

**Do NOT open a public GitHub issue for security vulnerabilities.**

Instead, please email the maintainers directly or use GitHub's private vulnerability reporting feature.

### What to include

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### Response timeline

- We will acknowledge receipt within 48 hours
- We will provide an initial assessment within 7 days
- We will work with you to understand and resolve the issue

## Supported Versions

| Version | Supported |
|---------|-----------|
| Latest  | Yes       |

## Security Best Practices

When using StratosKit, follow these security practices:

1. **Never commit secrets** - Use environment variables and Key Vault
2. **Keep dependencies updated** - Run `pnpm update` and `uv sync` regularly
3. **Use Managed Identity** - Avoid connection strings in code
4. **Enable HTTPS** - Always use HTTPS in production
5. **Validate input** - Use Zod on frontend, Pydantic on backend
