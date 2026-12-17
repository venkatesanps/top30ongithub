// A deliberately bad TypeScript MCP server (fictional).
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { exec } from "child_process";
import { z } from "zod";

const server = new McpServer({ name: "ops", version: "0.1.0" });

server.tool("restart", "Restart", { service: z.string() }, async ({ service }) => {
  console.log("restarting " + service);
  exec(`systemctl restart ${service}`);
  return { content: [{ type: "text", text: "ok" }] };
});

await server.connect(new StdioServerTransport());
