# Model Tiers & Cost-Capability Ladder

This reference defines the four abstract operational tiers, their latency/cost profiles, and the selection trade-off ladder. For concrete model catalogs, naming heuristics, and tier-gap rationales, see `references/model-prejudgments.md`.

---

## Tier Summary Overview

| Tier | Category | Latency | Relative Cost | Primary Model Focus | Typical Use Case |
|---|---|---|---|---|---|
| **Tier 1** | Fast / Economy | Ultra-low (<1s to 2s) | 1x (Baseline) | High throughput, concise outputs | Formatting, simple transforms, data extraction, grep/search parsing |
| **Tier 2** | Balanced | Low to Moderate (2s–6s) | ~5x – 10x | Robust coding, tool calling, instruction following | Everyday implementation, unit tests, bug fixes, routine reviews |
| **Tier 3** | Advanced / Reasoning | Moderate to High (5s–20s) | ~15x – 30x | Deep reasoning, multi-file context, architecture | Complex debugging, refactoring, systems design, difficult research |
| **Tier 4** | Premium / Maximum Capability | High (variable thinking) | ~40x – 100x+ | Frontier reasoning, critical validation, safety | Security audits, mission-critical decisions, deadlock resolution |

---

## Selection Decision Matrix: Cost vs. Capability

When balancing cost and latency across subagents:

```
Token Cost
    ▲
    │                                          [Tier 4: Premium / Maximum]
    │                                          - Critical security
    │                                          - System architecture
    │                                          - Deadlock recovery
    │
    │                       [Tier 3: Advanced / Reasoning]
    │                       - Complex multi-file debugging
    │                       - Difficult refactoring
    │
    │          [Tier 2: Balanced]  <-- DEFAULT
    │          - Everyday implementation
    │          - Unit testing
    │          - Routine code reviews
    │
    │ [Tier 1: Fast / Economy]
    │ - Grep / file search filtering
    │ - Formatting / renaming
    │ - Trivial docstrings
    └─────────────────────────────────────────────────────────────► Task Complexity
```

### Golden Rule for Model Identifiers
Never guess or construct synthetic model identifiers. If an orchestrator provides a dynamic model catalog (such as `orchestrator_capabilities` or `gateway-models.json`), verify the exact string before returning the Output Contract. See `references/orchestration-frameworks.md` for runtime discovery and effort configuration.
