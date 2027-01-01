import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";

type Asset = { name: string; url: string; sha256: string; executable: string };

const TAR = process.platform === "win32" ? join(process.env.SystemRoot!, "System32", "tar.exe") : "tar";
const ONE_DAY_MS = 24 * 60 * 60 * 1000;

export async function installServer(dataDir: string): Promise<string> {
  const assets = readAssets();
  const { url, sha256, executable } = assets.find(({ name }) => name === "chatwork-mcp-server")!;
  const server = join(dataDir, `${sha256}.mjs`);
  if (!existsSync(server)) {
    const workDir = mkdtempSync(join(dataDir, "download-"));
    try {
      writeFileSync(join(workDir, "archive"), await download(url, sha256));
      execFileSync(TAR, ["-xf", "archive", executable], { cwd: workDir });
      moveUnlessInstalled(join(workDir, executable), server);
    } finally {
      rmSync(workDir, { recursive: true });
    }
  }
  removeOldFiles(dataDir, assets);
  return server;
}

function readAssets(): Asset[] {
  const lines = readFileSync(new URL("./bootstrap/assets.txt", import.meta.url), "utf8").trim().split(/\r?\n/);
  return lines.map((line) => {
    const [name, url, sha256, executable] = line.split(" ");
    return { name, url, sha256, executable };
  });
}

async function download(url: string, sha256: string): Promise<Buffer> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`取得できません（HTTP ${response.status}）: ${url}`);
  }
  const archive = Buffer.from(await response.arrayBuffer());
  if (createHash("sha256").update(archive).digest("hex") !== sha256) {
    throw new Error(`ハッシュが一致しません: ${url}`);
  }
  return archive;
}

function moveUnlessInstalled(source: string, destination: string): void {
  try {
    renameSync(source, destination);
  } catch (error) {
    if (!existsSync(destination)) {
      throw error;
    }
  }
}

function removeOldFiles(dataDir: string, assets: Asset[]): void {
  const isCurrent = (name: string) => assets.some(({ sha256 }) => name.startsWith(sha256));
  for (const name of readdirSync(dataDir).filter((name) => !isCurrent(name))) {
    const path = join(dataDir, name);
    try {
      if (Date.now() - statSync(path).mtimeMs > ONE_DAY_MS) {
        rmSync(path, { recursive: true });
      }
    } catch (error) {
      console.error(`古いファイルを削除できません: ${error}`);
    }
  }
}
