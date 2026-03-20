---
name: Use mcp2cli Tool
description: Instructions for always using the mcp2cli tool when fetching or consuming data from an MCP server.
---

# mcp2cli Usage Skill

Whenever you need to interact with, fetch, or consume data from an MCP server (Model Context Protocol) or an OpenAPI spec via the command line, you MUST use the `mcp2cli` tool.

## How to use `mcp2cli`

You can use the `run_command` tool to interface with `mcp2cli`.

### Common Commands:

1. **Connecting to an MCP via HTTP/SSE:**
   ```bash
   mcp2cli --mcp <server_url> --list-resources
   ```

2. **Connecting to an MCP via STDIO:**
   ```bash
   mcp2cli --mcp-stdio "<start_server_command>" --list-prompts
   ```

3. **Reading a Specific Resource:**
   ```bash
   mcp2cli --mcp <server_url> --read-resource <resource_uri>
   ```

4. **Interacting with Prompts:**
   ```bash
   mcp2cli --mcp <server_url> --get-prompt <prompt_name> --prompt-arg key=value
   ```

### Best Practices:
- Always append the `--pretty` flag if you need the output to be easily readable JSON.
- If processing large result sets where token efficiency is important, use the `--toon` flag.
- Use `--raw` if you only need the raw output response without extra formatting.
