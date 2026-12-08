import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Confirm READY once current page snapshot and test_data handoff satisfy required login/anonymous/page/UI preconditions; inspect further only when the case requires it or screen state contradicts handoff info, without deep DOM/HTML/network pre-probing or executing test steps early. Record FAIL if required conditions are missing. Captures screenshot and snapshot; host ends preparation after the tool round completes.",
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
