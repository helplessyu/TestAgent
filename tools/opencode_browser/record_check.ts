import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Record the original expectation's 1-based index, verdict, and concrete observation. Host captures a fresh screenshot and snapshot. Use FAIL with confirmed=false for missing evidence. If the observation depends on a deviation from the original steps, use FAIL, confirmed=false, and basis=step_deviation. A recorded deviation invalidates any earlier pass for that expectation and cannot be overwritten.",
  args: {
    expectation_index: tool.schema.number().int().min(1),
    status: tool.schema.enum(["PASS","FAIL"]),
    observed: tool.schema.string().min(1).max(8000),
    confirmed: tool.schema.boolean().optional(),
    basis: tool.schema.enum(["original_expected","step_deviation"]).optional(),
  },
  async execute(args) {
    const response = await fetch(process.env.OPENCODE_BROWSER_TOOL_URL!, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.OPENCODE_BROWSER_TOOL_TOKEN}` },
      body: JSON.stringify({ tool: "record_check", args }),
    });
    if (!response.ok) throw new Error(`Run tool HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok) throw new Error(result.error || "Tool rejected");
    return JSON.stringify(result.data);
  },
});
