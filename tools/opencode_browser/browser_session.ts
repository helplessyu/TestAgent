import { tool } from "@opencode-ai/plugin";
export default tool({
  description: "Explicitly start an anonymous browser or authenticate as a case-owned account. Authentication changes use a fresh browser; this tool does not navigate to a board. For an ordinary anonymous page, browser_cli open starts it directly. To type an account password without logging in, use fill_identity_secret with its user_id. Host login must not replace login/logout steps under test. No credentials are returned.",
  args: {
    mode: tool.schema.enum(["anonymous", "authenticated"]),
    user_id: tool.schema.string().regex(/^[0-9]+$/).optional(),
    use_new_password: tool.schema.boolean().optional(),
  },
  async execute(args) {
    const response = await fetch(process.env.OPENCODE_BROWSER_TOOL_URL!, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.OPENCODE_BROWSER_TOOL_TOKEN}` },
      body: JSON.stringify({ tool: "browser_session", args }),
    });
    if (!response.ok) throw new Error(`Run tool HTTP ${response.status}`);
    const result = await response.json();
    if (!result.ok) throw new Error(result.error || "Tool rejected");
    return JSON.stringify(result.data);
  },
});
