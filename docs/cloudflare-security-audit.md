# Cloudflare Security Audit (optional integration)

The official [Cloudflare security-audit](https://github.com/cloudflare/security-audit-skill) skill is integrated as a separate, pinned Git submodule at `integrations/cloudflare-security-audit`. It is not an eleventh first-party skill, is not packaged in the Agentic Engineering marketplace, and does not replace [security-review](../.agents/skills/security-review/SKILL.md). This keeps automatic discovery and release governance for the ten authored skills unchanged.

## Source and installation

- Upstream: https://github.com/cloudflare/security-audit-skill
- Pinned commit: [ff8913ca900023b4b50b7d0db54fb9c321d7d29f](https://github.com/cloudflare/security-audit-skill/commit/ff8913ca900023b4b50b7d0db54fb9c321d7d29f)
- License: MIT, copyright Cloudflare, Inc.; the installer includes the upstream LICENSE with the copied skill.
- Prerequisites: Git and Python 3.11+ for the installer; Node.js 18+ and Git for upstream scripts. Use a disposable VM or container for audits. Consult the pinned upstream README and delegation guidance before enabling a harness.

From the root of this repository:

```shell
git submodule update --init -- integrations/cloudflare-security-audit
git -C integrations/cloudflare-security-audit rev-parse HEAD
```

The output must match the pin above. Inspect the upstream instructions and scripts before choosing to install. In Bash, for Codex, use an explicit skills directory (the upstream README documents this location):

```shell
mkdir -p "$HOME/.codex/skills"
python scripts/install_cloudflare_security_audit.py --skills-dir "$HOME/.codex/skills"
```

For PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
python scripts/install_cloudflare_security_audit.py --skills-dir "$HOME/.codex/skills"
```

For Copilot or Claude Code, explicitly choose the existing `~/.copilot/skills/` or `~/.claude/skills/` directory, respectively. Use a separate consumer project or isolated agent profile for trial runs; do not point the installer at this repository's canonical catalog. Native client compatibility and discovery must be checked separately. The installer reads the committed files at the pin directly from the Git tree and raw blobs (without applying export attributes), preserves the original bytes and license, rejects an existing destination, and does not run any external skill code. A fresh session is needed to verify that the agent discovers `security-audit`. To update, review upstream changes and adjust the submodule and installer pin in one PR; preserve existing installed work before moving it aside and reinstalling.

## Use and security boundaries

Use the first-party `security-review` for ordinary defensive reviews and the external skill when an authorized owner explicitly requests its specialized audit or baseline/diff workflow. Explicitly name the desired skill if both are installed. Do not run a full audit merely because the skill is installed. The upstream README provides scope, time and cost guidance. Approve scope, delegation, budget and any external advisory/dependency lookups before execution. Keep the checkout read-only, output separate and private, credentials unavailable to reviewed code, and networking restricted to approved destinations. Do not lower host sandbox protections to satisfy upstream instructions. Never publish unremediated findings or baselines.

This PR does not execute an audit, enable CI jobs or add the upstream skill to first-party distribution. The new installer has local synthetic-fixture tests; the actual upstream submodule initialization, native client discovery and behavioral evaluation require a network-enabled environment and separate verification. The external code is pinned, not independently security-certified.
