import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Read-only configured-target metadata and current-case references. Use db tables/db table with target identifiers and --json; see the project chat2db-cli skill for arguments, column omission defaults, enrichment fields and sample filters. board-list returns the case target, test-user returns public identity facts, reference-ids <table> returns up to five owned IDs. No SQL execution or runtime management.",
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
