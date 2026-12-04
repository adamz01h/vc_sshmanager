# Project purpose

Build a personal SSH connection launcher for Windows, macOS, and Linux. Make adding, finding, updating, removing, and launching saved connections pleasant and clear. Team features, cloud accounts, and embedded terminals are outside the scope.

# Technology

Use Python and PySide6. Use the standard library for configuration storage and process launching. Keep dependencies few and justified. Store connection metadata in JSON. Never store passwords or private key contents in that file.

# Human-first code standards

- Readability matters more than code length.
- Use descriptive, expanded names for variables, functions, and classes.
- Write explicit branches and ordinary loops. Avoid clever expressions, nested conditional expressions, dense comprehensions, and unnecessary shortcuts.
- Keep responsibilities separate: interface, connection data, persistence, and terminal launching.
- Use type annotations and small, clearly named functions.
- Explain reasons and platform constraints in comments; do not narrate obvious statements.
- Show actionable errors. Never silently discard user data or overwrite unreadable configuration.
- Do not invoke a shell with user-controlled command strings. Validate inputs and pass argument lists to subprocesses wherever possible.
- Never log secrets. Reference existing private key files. Password automation requires a deliberate secure design.

# Verification

Run standard-library unit tests for persistence, validation, and command construction. Smoke-test the Qt interface when available. Record platform limitations honestly. Changes to launch behavior need platform-specific review.
