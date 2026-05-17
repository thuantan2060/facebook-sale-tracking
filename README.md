# [Project Name]

[Brief description of the project]

## Tech Stack

- **Runtime:** Bun
- **Backend:** NestJS
- **Frontend:** Next.js
- **Database:** PostgreSQL
- **Cache:** Redis

## Project Structure

```
.
├── .github/workflows/    # CI/CD pipelines
├── ._bmad/               # BMAD planning artifacts
├── ._bmad-output/        # BMAD generated outputs
├── .agents/              # Agent configurations
├── .claude/              # Claude-specific configs
├── .knowledge-base/      # Project knowledge base
├── docs/                 # Project documentation
└── components/           # Services/libraries
```

## Setup

### Prerequisites

- Bun >= 1.x
- Node.js >= 18.x
- Docker

### Installation

```bash
# Install dependencies
bun install

# Copy environment file
cp .env.example .env

# Run database migrations
bun run migration:run

# Start development server
bun run dev
```

## Development

### Available Scripts

| Command | Description |
|---------|-------------|
| `bun run dev` | Start development server |
| `bun run build` | Build for production |
| `bun run test` | Run tests |
| `bun run lint` | Run linter |
| `bun run format` | Format code |

## BMAD Workflow

This project follows the BMAD methodology:

1. **Intent** → Clarify what to build
2. **Research** → Propose options with trade-offs
3. **Architecture** → Design the system
4. **Timeline** → Plan milestones
5. **Implementation** → Build with agents

See [AGENTS.md](./AGENTS.md) for agent instructions.

## License

Proprietary - All rights reserved. See [LICENSE](./LICENSE).
