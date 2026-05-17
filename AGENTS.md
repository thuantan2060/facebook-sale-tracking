# Agent Guidelines

## Table of Contents

1. [Critical Rules](#1-critical-rules) - MUST read before ANY task
2. [Skills](#2-skills) - MUST load before implement, testing, review, and bug fix tasks
3. [Workflows](#3-workflows) - Step-by-step processes
4. [Story Creation](#4-story-creation) - Templates for creating stories
5. [Quality Checks](#5-quality-checks) - Post-implementation validation
6. [Knowledge Base Reference](#6-knowledge-base-reference) - Standards documentation index

---

## 1. Critical Rules

> **STOP: Read this section before starting ANY task — including implementation, testing, code review, and bug fixing.**

### Pre-Work Requirements (MANDATORY)

Before starting ANY task (implementation, testing, review, or bug fix), you MUST:

1. **Read the Project Standards**: `.knowledge-base/technical/standards/index.md`
2. **Read the System Documentation**: `.knowledge-base/technical/application-design/index.md`
3. **Load the required skills** for the task type (see [Section 2](#2-skills))

These documents contain critical rules and context that must inform all work performed in this codebase.

> **This pre-work applies equally to: writing new code, writing tests, reviewing existing code, and fixing bugs. Skipping it for any of these stages is NOT acceptable.**

---

## 2. Skills

> **STOP: This section OVERRIDES all workflow instructions. Load skills BEFORE executing any workflow steps — this includes implementation, testing, review, and bug fix tasks.**

Using specialized skills is **MANDATORY**. You MUST call the `skill` tool to load the appropriate skill BEFORE doing related work.

### When to Load Skills

| Task Type                          | Required Skill            | Load Command                            |
| ---------------------------------- | ------------------------- | --------------------------------------- |
| Write/review unit tests            | `typescript-unit-testing` | `skill(name="typescript-unit-testing")` |
| Write/review E2E/integration tests | `typescript-e2e-testing`  | `skill(name="typescript-e2e-testing")`  |
| Debug failing tests                | Load skill matching test type | See above                           |
| Test quality review                | Load BOTH testing skills  | Load both before review                 |
| Write/review TypeScript code       | `typescript-clean-code`   | `skill(name="typescript-clean-code")` |
| Code review or refactoring         | `typescript-clean-code`   | `skill(name="typescript-clean-code")` |
| Fix bugs with test coverage        | `typescript-clean-code`   | `skill(name="typescript-clean-code")` |
| Follow TDD workflow                | `typescript-clean-code`   | `skill(name="typescript-clean-code")` |

### Skill Loading Rules

1. **Load skills FIRST** - Before reading files, before executing workflows, before any analysis
2. **Skills override workflows** - If a workflow doesn't mention skills, load them anyway
3. **When in doubt, load** - If task involves testing (`*.spec.ts`, `*.e2e-spec.ts`) or TypeScript development, load the appropriate skill
4. **Multiple skills for comprehensive reviews** - Load all relevant skills before review tasks
5. **Clean Code is foundational** - For any TypeScript/NestJS implementation, testing, review, or bug fix, use `typescript-clean-code` skill to ensure professional practices
6. **All stages are NOT exempt** - Re-entering a task for implementation, testing, review, or bug fixing requires reloading skills, because the agent has no memory of what was loaded before

### Verification Checkpoint

Before proceeding with ANY task (implementation, testing, review, or bug fix), confirm:

- [ ] Did I read `.knowledge-base/technical/standards/index.md`?
- [ ] Did I read `.knowledge-base/technical/application-design/index.md`?
- [ ] Did I load the required skill(s)?
- [ ] Did I read the skill instructions completely?
- [ ] Am I applying the skill's patterns and checklists?

**Failure to load skills and read standards will result in non-compliant work that must be redone.**

---

## 3. Workflows

### Standard Task Workflow

For every task (implementation, testing, review, OR bug fix):

1. Read both index files mentioned in [Critical Rules](#1-critical-rules)
2. Load the required skill(s) for the task type
3. Apply the standards and rules from those documents
4. Proceed with the requested task while adhering to project guidelines
5. Run [Quality Checks](#5-quality-checks) after implementation or bug fix

### Implementation Workflow

```
1. User requests: "Implement story X" or "Build this feature" or "Write this code"
2. FIRST: Read .knowledge-base/technical/standards/index.md
3. SECOND: Read .knowledge-base/technical/application-design/index.md
4. THIRD: Load skill(name="typescript-clean-code")
5. FOURTH (if writing tests): Load skill(name="typescript-unit-testing") and/or skill(name="typescript-e2e-testing")
6. THEN: Implement following loaded standards and skill checklists
7. FINALLY: Run Quality Checks
```

### Code Review Workflow

```
1. User requests: "Review code for story X" or "Review this implementation"
2. FIRST: Read .knowledge-base/technical/standards/index.md
3. SECOND: Read .knowledge-base/technical/application-design/index.md
4. THIRD: Load skill(name="typescript-clean-code")
5. FOURTH (if reviewing tests): Load skill(name="typescript-unit-testing") and/or skill(name="typescript-e2e-testing")
6. THEN: Execute the review against loaded standards and skill checklists
```

### Bug Fix Workflow

```
1. User requests: "Fix bug in X" or "This test is failing"
2. FIRST: Read .knowledge-base/technical/standards/index.md
3. SECOND: Read .knowledge-base/technical/application-design/index.md
4. THIRD: Load skill(name="typescript-clean-code")
5. FOURTH (if bug is in tests): Load skill(name="typescript-unit-testing") or skill(name="typescript-e2e-testing")
6. THEN: Diagnose and fix the bug following loaded standards
7. FINALLY: Run Quality Checks
```

### Test Review Workflow Example

```
1. User requests: "Review tests for story 4.2"
2. FIRST: Read .knowledge-base/technical/standards/index.md
3. SECOND: Read .knowledge-base/technical/application-design/index.md
4. THIRD: Load skill(name="typescript-unit-testing")
5. FOURTH: Load skill(name="typescript-e2e-testing")
6. THEN: Execute the workflow steps
```

---

## 4. Story Creation

### Pre-Work Template (MANDATORY)

Every story MUST include this as the **first task**. This task is **never marked as done** — it must be re-executed at every stage (implement, testing, review, and bug fix) because the agent has no memory of prior sessions.

```markdown
**Pre-Work: Load Standards and Skills (MANDATORY — re-execute at every stage, do NOT mark done)**
  - Read `.knowledge-base/technical/standards/index.md`
  - Read `.knowledge-base/technical/application-design/index.md`
  - Load `typescript-clean-code` skill **(always required)**
  - Load `typescript-unit-testing` skill (if task involves unit tests)
  - Load `typescript-e2e-testing` skill (if task involves E2E tests)
  - Read `.knowledge-base/technical/standards/backend/error-handling.md` - NO try-catch in use cases, errors bubble
  - Read `.knowledge-base/technical/standards/backend/coding-style.md` - Naming, SOLID, TypeScript
  - Read `.knowledge-base/technical/standards/global/commenting.md` - Zero-tolerance for obvious comments
  - Read `.knowledge-base/technical/standards/backend/logging.md` - Minimal logging only
  - Read `.knowledge-base/technical/standards/backend/validation.md` - class-validator with ErrorCode
  - Read `.knowledge-base/technical/standards/testing/unit-testing.md` - AAA pattern, @golevelup/ts-jest
  - Read `.knowledge-base/technical/standards/testing/e2e-testing.md`
  - (Add any other applicable standards for this story)
```

### Final Task Template (MANDATORY)

Every story MUST include this as the **last task**:

```markdown
- [ ] **Final Task: Quality Checks**
  - [ ] Run `npm run lint` - Fix any linting issues
  - [ ] Run `npm run format` - Verify code formatting
  - [ ] Run `npm run typecheck` - Ensure type safety
```

### Test Design References

When creating stories, reference the appropriate test design files:

| Scope  | File Location                                                    |
| ------ | ---------------------------------------------------------------- |
| EPIC   | `_bmad-output/implementation-artifacts/test-design-epic-{number}.md` |
| System | `_bmad-output/planning-artifacts/test-design-system.md`          |

---

## 5. Quality Checks

After completing ANY implementation or bug fix, run the following commands in order:

```bash
npm run lint
npm run format
npm run typecheck
```

---

## 6. Knowledge Base Reference

### Quick Lookup

| Question                           | Standard                                                             |
| ---------------------------------- | -------------------------------------------------------------------- |
| Should I log this?                 | [logging](/.knowledge-base/technical/standards/backend/logging.md)   |
| Do I need try-catch?               | [error-handling](/.knowledge-base/technical/standards/backend/error-handling.md) |
| How to name this?                  | [coding-style](/.knowledge-base/technical/standards/backend/coding-style.md) |
| How to structure tests?            | [unit-testing](/.knowledge-base/technical/standards/testing/unit-testing.md) / [e2e-testing](/.knowledge-base/technical/standards/testing/e2e-testing.md) |
| What error code?                   | [error-codes](/.knowledge-base/technical/standards/backend/error-codes.md) |
| How to validate?                   | [validation](/.knowledge-base/technical/standards/backend/validation.md) |
| Multiple strategies?               | [Factory Pattern](/.knowledge-base/technical/standards/backend/design-pattern-factory.md) |
| Need auto-discovery with decorators? | [Factory + Explorer](/.knowledge-base/technical/standards/backend/design-pattern-factory-and-explorer.md) |
| Sequential data enrichment?        | [Chain of Responsibility](/.knowledge-base/technical/standards/backend/design-pattern-chain-of-repository.md) |

### Standards Categories

#### Backend Standards

| Category         | Standards                                                                                                      |
| ---------------- | -------------------------------------------------------------------------------------------------------------- |
| **Mandatory**    | [coding-style](/.knowledge-base/technical/standards/backend/coding-style.md), [error-handling](/.knowledge-base/technical/standards/backend/error-handling.md), [logging](/.knowledge-base/technical/standards/backend/logging.md), [error-codes](/.knowledge-base/technical/standards/backend/error-codes.md), [usecases](/.knowledge-base/technical/standards/backend/usecases.md), [domain-events](/.knowledge-base/technical/standards/backend/domain-events.md), [kafka](/.knowledge-base/technical/standards/backend/kafka.md), [telemetry](/.knowledge-base/technical/standards/backend/telemetry.md), [validation](/.knowledge-base/technical/standards/backend/validation.md) |
| **Design Patterns** | [Factory Pattern](/.knowledge-base/technical/standards/backend/design-pattern-factory.md), [Factory + Explorer](/.knowledge-base/technical/standards/backend/design-pattern-factory-and-explorer.md), [Chain of Responsibility](/.knowledge-base/technical/standards/backend/design-pattern-chain-of-repository.md) |
| **Best Practices** | [api](/.knowledge-base/technical/standards/backend/api.md), [models](/.knowledge-base/technical/standards/backend/models.md), [queries](/.knowledge-base/technical/standards/backend/queries.md), [migrations](/.knowledge-base/technical/standards/backend/migrations.md) |

#### Testing Standards

| Standard                                                                    | Key Points                                           |
| --------------------------------------------------------------------------- | ---------------------------------------------------- |
| [unit-testing](/.knowledge-base/technical/standards/testing/unit-testing.md) | @golevelup/ts-jest, mongodb-memory-server, 80% coverage |
| [e2e-testing](/.knowledge-base/technical/standards/testing/e2e-testing.md)   | Replicate main.ts, --runInBand, 8s Kafka waits       |

#### Global Standards

| Standard                                                                   | Key Points                             |
| -------------------------------------------------------------------------- | -------------------------------------- |
| [commenting](/.knowledge-base/technical/standards/global/commenting.md)    | Zero-tolerance obvious comments, minimal JSDoc |
| [security](/.knowledge-base/technical/standards/global/security.md)        | No hardcoded secrets, OWASP Top 10     |
| [code-quality](/.knowledge-base/technical/standards/global/code-quality.md) | Type safety, DI, SOLID                 |
| [conventions](/.knowledge-base/technical/standards/global/conventions.md)  | Project structure, version control     |

#### Frontend Standards

| Standard                                                                       | Key Points                            |
| ------------------------------------------------------------------------------ | ------------------------------------- |
| [components](/.knowledge-base/technical/standards/frontend/components.md)      | Single responsibility, minimal props  |
| [css](/.knowledge-base/technical/standards/frontend/css.md)                    | Consistent methodology, design tokens |
| [accessibility](/.knowledge-base/technical/standards/frontend/accessibility.md) | Semantic HTML, 4.5:1 contrast         |
| [responsive](/.knowledge-base/technical/standards/frontend/responsive.md)      | Mobile-first, 44x44px touch targets   |

#### Architecture

| Document                                                                                        | Description                                          |
| ----------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| [Clean Architecture Guide](/.knowledge-base/technical/application-design/clean-architecture-nestjs.md) | NestJS implementation of Clean Architecture principles |

### Index Documents

For comprehensive documentation, refer to:

- **Standards Index**: [.knowledge-base/technical/standards/index.md](/.knowledge-base/technical/standards/index.md)
- **System Documentation Index**: [.knowledge-base/technical/application-design/index.md](/.knowledge-base/technical/application-design/index.md)
