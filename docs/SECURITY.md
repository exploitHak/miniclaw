# Security model

`miniclaw` is designed to be useful on a real Linux machine without assuming it should control the whole system by default.

## Default behavior

- Behavior mode starts in `manual`
- Control mode starts in `safe`
- System-changing actions require confirmation
- File and shell operations stay inside the project folder
- External paths are blocked unless explicitly allowed

## Autonomous mode

`autonomous` mode is opt-in.
When enabled, it can run a bounded task loop, but it still:

- respects `safe` vs `full-control`
- respects project-folder boundaries
- stops on blocked actions
- logs each planner step and action result

## Full control

`full-control` removes confirmations, but it does not automatically remove the project-folder boundary.
That boundary is separate on purpose so you can choose:

- faster execution inside the project folder
- or wider filesystem reach only when you deliberately allow it

## Recommended setup

- Run as a normal user, not root
- Keep the project boundary enabled unless you truly need more reach
- Use small Ollama models to avoid memory pressure on 8 GB systems
- For local Ollama only, no cloud API key is required
