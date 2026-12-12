---
name: model-audit
description: Audit agent instructions, settings, and self-built skills for the current session model after an upgrade, across providers. Use on invocation or a request for a post-upgrade setup review. Skip ordinary model questions.
---

# Model upgrade audit

Run immediately when invoked. Default to read-only.

## Identify the change

Use the model driving this session unless the user names another target. Check runtime metadata for the model, provider, client, and available settings. Distinguish the active model from aliases, configured defaults, catalog entries, and delegated reviewers. If the version is hidden, say so and continue the applicable checks.

Compare current first-party release notes and client documentation with local versions, help, catalogs, or prompt previews. Cite sources. Separate supported client behavior from advertised model capabilities. Flag unverifiable assumptions.

## Audit the maintained setup

- Trace the active client’s instructions, relevant non-secret settings, and profiles. Follow any imports or symlinks between shared instructions such as `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md`. Check which files actually load, including any applicable `CODEX.md`.
- Inspect discovery metadata and registrations for self-built skills in the configured skill directories, including `~/.agents/skills/` where present. Search for stale pins, unsupported effort or context settings, routing and billing mismatches, and broken links. Follow affected references and launch helpers.
- Review writing, clarification, design, collaboration, and long-running guidance for conflicts, excessive process, and changed opt-in behavior. Preserve intentional pins and portable shared rules.
- Exclude vendor bundles, archives, credentials, transcripts, shared mounts, production data, and projects outside the requested scope. No paid probes or delegation.

Lead with the effective model and verdict. Separate confirmed defects from optional improvements. For each material finding give the absolute path, evidence, impact, and smallest useful change. Note what to keep and any verification gaps. A clean audit is valid.

## Apply only when requested

Preserve research, production, and authorization safeguards. A session override alone never authorizes changing defaults, providers, cost, permissions, or delegation. Back up originals in a unique timestamped directory outside the discovery paths, such as `~/.local/state/agent-instruction-backups/`, preserving paths, modes, and links. Verify the backup, review the diff, and check for concurrent edits. Apply only authorized changes. Validate syntax, discovery, effective settings, unchanged safeguards, and applicable instruction size limits. Report changes, backup path, and remaining gaps.
