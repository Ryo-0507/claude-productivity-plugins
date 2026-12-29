import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const TAR = process.platform === "win32" ? join(process.env.SystemRoot, "System32", "tar.exe") : "tar";
const ONE_DAY_MS = 24 * 60 * 60 * 1000;

export async function installServer(dataDir) {
  const assets = readFileSync(new URL("./bootstrap/assets.txt", import.meta.url), "utf8")
    .split(/\r?\n/)
    .map((line) => line.split(" "));
  const [, url, sha256, entryPoint] = assets.find(([name]) => name === "chatwork-mcp-server");
  const installDir = join(dataDir, sha256);
  if (!existsSync(installDir)) {
    mkdirSync(dataDir, { recursive: true });
    const workDir = mkdtempSync(join(dataDir, "download-"));
    try {
      const filesDir = join(workDir, "files");
      mkdirSync(filesDir);
      writeFileSync(join(workDir, "archive"), await download(url, sha256));
      execFileSync(TAR, ["-xf", "../archive"], { cwd: filesDir });
      moveUnlessInstalled(filesDir, installDir);
    } finally {
      rmSync(workDir, { recursive: true, force: true });
    }
  }
  removeOldInstalls(dataDir, new Set(assets.map(([, , assetSha256]) => assetSha256)));
  return join(installDir, entryPoint);
}

async function download(url, sha256) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`${url} を取得できません（HTTP ${response.status}）`);
  }
  const archive = Buffer.from(await response.arrayBuffer());
  if (createHash("sha256").update(archive).digest("hex") !== sha256) {
    throw new Error(`ハッシュが一致しません: ${url}`);
  }
  return archive;
}

function moveUnlessInstalled(source, destination) {
  try {
    renameSync(source, destination);
  } catch (error) {
    // 同時に起動した別のセッションが、先に置き終えていることがある
    if (!existsSync(destination)) {
      throw error;
    }
  }
}

function removeOldInstalls(dataDir, currentNames) {
  for (const name of readdirSync(dataDir).filter((name) => !currentNames.has(name))) {
    const path = join(dataDir, name);
    try {
      // 別のセッションがダウンロードしている途中のファイルを消さない
      if (Date.now() - statSync(path).mtimeMs > ONE_DAY_MS) {
        rmSync(path, { recursive: true, force: true });
      }
    } catch (error) {
      console.error(`古いファイルを削除できません: ${error.message}`);
    }
  }
}
