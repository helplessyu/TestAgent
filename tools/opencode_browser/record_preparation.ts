import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Confirm READY only after observing all original preconditions, or FAIL with missing conditions. Captures a fresh host-side screenshot and snapshot. Call before formal checks.",
  args: { status: tool.schema.enum(["READY","FAIL"]), observed: tool.schema.string().min(1).max(8000) },
  async execute(args) {
    const response = await fetch(process.env.OPENCODE_BROWSER_TOOL_URL!, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.OPENCODE_BROWSER_TOOL_TOKEN}` },
      body: JSON.stringify({ tool: "record_preparation", args }),
    });
    if (!response.ok) throw new Error(`Run tool HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok) throw new Error(result.error || "Tool rejected");
    return JSON.stringify(result.data);
  },
});
