import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Configured-target metadata, case references and host-issued auxiliary IDs. Reuse preloaded schemas; query missing tables or live samples only. Reserve all auxiliary IDs in one call with args=[\"allocate-ids\", \"{\\\"project\\\":1,\\\"board\\\":2}\", \"--json\"] (1..1000 per table). Read data[table].ids or reuse_parent. Use returned IDs only for that table; unsupported columns retain default-ID fallback. revise-targets takes the ordered array without key, using numeric case_ids. split-shared trims an unsafe shared path. No SQL execution or runtime management. See chat2db-cli skill for metadata arguments.",
  args: { args: tool.schema.array(tool.schema.string()).min(1).max(30) },
  async execute(args) {
    const response = await fetch(process.env.OPENCODE_SQL_TOOL_URL!, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.OPENCODE_SQL_TOOL_TOKEN}` },
      body: JSON.stringify({ tool: "chat2db_cli", args }),
    });
    if (!response.ok) throw new Error(`Chat2DB tool HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok) throw new Error(result.error || "Tool rejected");
    return JSON.stringify(result.data);
  },
});
