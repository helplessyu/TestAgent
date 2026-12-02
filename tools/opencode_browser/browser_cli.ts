import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Run the real agent-browser CLI in the current authenticated session. Supply arguments only, e.g. [\"snapshot\",\"-i\"], [\"click\",\"@e3\"], [\"get\",\"text\",\"@e2\"]. If text does not explain a state, inspect attributes with [\"get\",\"attr\",\"@e2\",\"class\"] or local DOM with [\"get\",\"html\",\"form\"]. [\"network\",\"requests\",\"--filter\",\"api\"] returns a compact request list; use [\"network\",\"request\",\"requestId\"] for full headers, request body and response. Read [\"skills\",\"get\",\"core\"] first. Session/site and screenshot directory are host-controlled. No shell, eval, interception or response mocking.",
  args: { args: tool.schema.array(tool.schema.string()).min(1).max(30) },
  async execute(args) {
    const response = await fetch(process.env.OPENCODE_BROWSER_TOOL_URL!, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.OPENCODE_BROWSER_TOOL_TOKEN}` },
      body: JSON.stringify({ tool: "browser_cli", args }),
    });
    if (!response.ok) throw new Error(`Run tool HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok) throw new Error(result.error || "Tool rejected");
    return JSON.stringify(result.data);
  },
});
