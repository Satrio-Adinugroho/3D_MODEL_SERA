# Claude Code integration

Claude Code discovers project skills from `.claude/skills/<name>/SKILL.md` and project MCP servers from `.mcp.json`. This project provides both. Claude can invoke the skill as `/fusion-cad-master`, while Codex invokes the canonical project skill as `$fusion-cad-master`.

The project MCP entry uses HTTP at `http://127.0.0.1:27182/mcp`. Claude Code asks the user to approve project-scoped MCP servers before first use. Keep that approval boundary; do not broadly auto-approve execute, save, or close operations.

Expected Claude MCP tool names are derived from the server and tool names:

- `mcp__fusion_mcp__fusion_mcp_read`
- `mcp__fusion_mcp__fusion_mcp_execute`
- `mcp__fusion_mcp__fusion_mcp_update`

If Claude does not see them:

1. Confirm Fusion and the MCP adapter are running on port 27182.
2. Start Claude Code in this project directory and approve the project MCP server.
3. Run `/mcp` or `claude mcp list` and inspect `fusion_mcp`.
4. Restart Claude Code if `.claude/skills/` did not exist when the session started.
5. Invoke `/fusion-cad-master` explicitly and ask it to run the read-only inventory first.

Official references: [Claude Code skills](https://code.claude.com/docs/en/slash-commands) and [Claude Code MCP](https://docs.anthropic.com/en/docs/claude-code/mcp).
