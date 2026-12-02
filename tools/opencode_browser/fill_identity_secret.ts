import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Fill a password input for the explicit case-owned user_id without login, navigation, browser restart, or exposing the secret. An unknown password may only be initialized for an owned user with prepared preferences and password=NULL. Use new_password for a host-generated replacement, reused for confirmation. Existing protected accounts are unavailable.",
  args: { selector: tool.schema.string().min(1).max(8000), user_id: tool.schema.string().regex(/^[0-9]+$/), field: tool.schema.enum(["password", "new_password"]) },
  async execute(args) {
    const response = await fetch(process.env.OPENCODE_BROWSER_TOOL_URL!, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.OPENCODE_BROWSER_TOOL_TOKEN}` },
      body: JSON.stringify({ tool: "fill_identity_secret", args }),
    });
    if (!response.ok) throw new Error(`Run tool HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok) throw new Error(result.error || "Tool rejected");
    return JSON.stringify(result.data);
  },
});
