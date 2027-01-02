import { readFileSync } from "node:fs";

type ToolsBySwitch = Record<string, string[]>;

export function enabledTools(env: NodeJS.ProcessEnv): Set<string> {
  const toolsBySwitch: ToolsBySwitch = JSON.parse(readFileSync(new URL("./tools.json", import.meta.url), "utf8"));
  const isOn = ([name]: [string, string[]]) => name === "always_on" || env[`CHATWORK_${name.toUpperCase()}`] === "true";
  return new Set(Object.entries(toolsBySwitch).filter(isOn).flatMap(([, tools]) => tools));
}
