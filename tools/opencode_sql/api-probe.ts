import { tool } from "@opencode-ai/plugin";

export default tool({
  description: "Optional normal-API format probe. catalog optionally takes resource=card/list to return only that directory; omit resource for all. create uses parent list/board id; update/delete use target id; values follows catalog. Returns target identity and new records with format fields (type/scope/data) inline; observe(table,id) fetches optional detail. Use current-case IDs and follow the planning phase rules for probe lifetime and counts. PROBE_UNCERTAIN: stop all tools and return status FAIL with the observed reason.",
  args: {
    action: tool.schema.enum(["catalog", "create", "update", "delete", "observe"]),
    resource: tool.schema.enum(["card", "list"]).optional(),
    id: tool.schema.string().optional(),
    table: tool.schema.string().optional(),
    values: tool.schema.record(tool.schema.string(), tool.schema.union([
      tool.schema.string(), tool.schema.number(), tool.schema.boolean(), tool.schema.null(),
    ])).optional(),
  },
  async execute(args) {
    const response = await fetch(process.env.OPENCODE_SQL_TOOL_URL!, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.OPENCODE_SQL_TOOL_TOKEN}` },
      body: JSON.stringify({ tool: "api-probe", args }),
    });
    if (!response.ok) throw new Error(`API probe HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok) throw new Error(result.error || "Tool rejected");
    return JSON.stringify(result.data);
  },
});
