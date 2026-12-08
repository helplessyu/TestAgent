import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Run the real agent-browser CLI in the current authenticated session. Supply arguments only, e.g. [\"snapshot\",\"-i\"], [\"click\",\"@e3\"], [\"get\",\"text\",\"@e2\"]. If text does not explain a state, inspect attributes with [\"get\",\"attr\",\"@e2\",\"class\"] or local DOM with [\"get\",\"html\",\"form\"]. HTML returns at most 6000 characters within the observation budget; full output is saved as evidence_ref. If truncated, narrow the selector rather than infer absence; evidence_ref is for audit, not arbitrary file access. [\"network\",\"requests\",\"--filter\",\"api\"] returns a compact request list; use [\"network\",\"request\",\"requestId\"] for full headers, request body and response. Read [\"skills\",\"get\",\"core\"] first: the host returns a concise task guide and preserves the complete native guide with source and summary hashes. In formal execution, use download with one target instead of the export click; the host saves the original file and returns a bounded text or archive-name summary with file_ref/evidence_ref. For file inputs (including hidden inputs), formal execution also supports args=[upload, selector, JSON declaration string]. The declaration has filename and exactly one of text (<=6000 UTF-8 bytes), builtin (empty/png), or size_bytes (zero-filled, <=8 MiB). No host paths, URLs or base64. Limit: 16 files/32 MiB per case. Host saves originals/manifests as evidence; selected means file input selection only, not successful import. Failed attempts are preserved without automatic retry. Session/site and all file paths are host-controlled. No shell, eval, interception or response mocking.",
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
