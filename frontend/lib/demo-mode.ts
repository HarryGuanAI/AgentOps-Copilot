export const demoModeCookieName = "agentops-demo-mode";

export function demoModeQuery(includeDemo: boolean) {
  return `include_demo=${includeDemo ? "true" : "false"}`;
}
