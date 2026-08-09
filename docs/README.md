# Marey Documentation

Welcome to the Marey docs. This is the **spec library** — the docs come first, the code
implements them. Read `SKILL.md` before writing a single line of code.

| Doc | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | **Start here.** The architecture guide for coding agents — pipeline, layers, invariants, rules |
| [`types.md`](types.md) | Every shared type: dataclasses, enums, validation rules |
| [`interfaces.md`](interfaces.md) | Every ABC and method signature, module by module |
| [`dependencies.md`](dependencies.md) | The import DAG — who may import what (strict) |
| [`config.md`](config.md) | Tuning guide for every `MareyConfig` parameter |
| [`testing.md`](testing.md) | How to test each module, plus conventions |
| [`roadmap.md`](roadmap.md) | Production plan: phases, milestones, architecture decisions |
| [`vision_alignment.md`](vision_alignment.md) | Gap analysis: original design doc vs. actual code |
| [`getting-started.md`](getting-started.md) | Requirements, install, .env, first watch, SDK |
| [`development.md`](development.md) | Project layout, spec-first workflow, how to add a module |

## Quick map

```
docs/
├── SKILL.md            # architecture bible (READ FIRST)
├── types.md            # shared types + validation
├── interfaces.md       # ABCs + signatures
├── dependencies.md     # import rules (DAG)
├── config.md           # config schema + tuning
├── testing.md          # how to test
├── roadmap.md          # plan + milestones + decisions
├── vision_alignment.md # design-vs-code alignment report
├── getting-started.md  # setup + first run
└── development.md      # contributing guide
```

## One-line summary

Marey is a perceptual infrastructure layer that gives AI agents eyes and hands without
feeding full screenshots to a model — a retina→sentinel→cortex→fovea→atlas→lobe→reflex
pipeline that emits only structured deltas (~90% fewer model calls).
