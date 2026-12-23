# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **SPU Framework**, please do **not** open a public issue with exploit details.

Instead:
- Use **GitHub Private Vulnerability Reporting** (if enabled on the repository), or
- Contact the repository maintainer directly (`Andrey Artsybashev`, `A50kv109@gmail.com`) with a description of the issue, affected component, and minimal reproduction steps.

We will acknowledge reports and coordinate remediation before public disclosure.

---

## Security Architecture & Boundaries

SPU Framework is designed around strict boundary isolation across deterministic computation, external tools, and future AI agent execution:

1. **Controlled Adapter Boundaries:**
   - Python tools and ACP primitives executed through `server.ts` / `spu/spu_workbench.py` run via explicit script entry points and registered handlers—never arbitrary shell string evaluation.
   - Future Agentic SPU external adapters (`AI_AGENT`, `PYTHON_TOOL`, `EXTERNAL_SERVICE`) must enforce allowlisted capabilities, explicit timeouts, bounded retries, and step limits (`max_steps`, `max_revisions`).
2. **Untrusted Agent & Tool Outputs:**
   - Outputs from AI agents or external services must be treated as untrusted until validated against structural contracts (`TaskStatus` cannot transition directly to `COMPLETED` solely because an adapter returned text).
   - Independent verification (`VERIFIER` role) and provenance tracking prevent unverified self-approval.
3. **Protection of API Keys & Credentials:**
   - Never commit `.env` files, API keys (e.g., `GEMINI_API_KEY`, OpenAI tokens), or service credentials into source control. Only `.env.example` placeholder templates are tracked.
   - Server-side integrations must read credentials from environment variables (`process.env`) and never expose secret keys to browser clients.
4. **Human Approval for Sensitive Operations:**
   - Destructive, external-side-effect, or high-impact transitions in multi-agent workflows must support explicit `HUMAN` checkpoint gating (`WAITING` state) via `HumanController`.
5. **Core Immutability:**
   - Runtime domain extensions and agent adapters must never modify `acp-core/` or `spu/spu-core/`.
