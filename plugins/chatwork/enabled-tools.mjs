import { readFileSync } from "node:fs";

const readJson = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf8"));

export function enabledTools(env) {
  const { always_on: alwaysOn, ...toolsBySwitch } = readJson("./tools.json");
  const { userConfig } = readJson("./.claude-plugin/plugin.json");
  const isOn = (name) => {
    const key = name.toUpperCase();
    const values = [env[`CHATWORK_${key}`], env[`PLUGIN_SETTING_${key}`], String(userConfig[name].default)];
    return values.map((value) => value?.trim().toLowerCase()).find((value) => ["true", "false"].includes(value)) === "true";
  };
  const switchedOn = Object.entries(toolsBySwitch).filter(([name]) => isOn(name));
  return new Set([...alwaysOn, ...switchedOn.flatMap(([, tools]) => tools)]);
}
