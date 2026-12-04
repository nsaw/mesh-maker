---
name: source-command-3-plan
description: Run the mesh-maker planning workflow when explicitly asked for 3-plan or an implementation plan based on confirmed findings.
---

# 3-plan

Read `.agents/skills/plan/SKILL.md` from the repository root and follow its planning workflow with the supplied findings or requirements.

The Codex steps below replace the shared workflow's plan mode, question tool, and approval steps.

Use the active Codex plan mode when available. Ask settled decisions with Codex's question tool in batches of up to three. Record the answers and recompute which decisions are settled after each batch. If the tool is unavailable, record each recommended default in the plan's Decisions section, apply it to the draft, and repeat for any decisions that become settled.

Submit the finished plan through Codex's plan approval flow when available. Otherwise, present it for approval in chat. Wait for approval before implementation.
