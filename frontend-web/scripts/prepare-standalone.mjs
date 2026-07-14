import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { join } from "node:path";

const root = process.cwd();
const standaloneDir = join(root, ".next", "standalone");
const standaloneNextDir = join(standaloneDir, ".next");

function copyFresh(source, destination) {
  if (!existsSync(source)) return;
  rmSync(destination, { recursive: true, force: true });
  mkdirSync(destination, { recursive: true });
  cpSync(source, destination, { recursive: true });
}

if (existsSync(standaloneDir)) {
  copyFresh(join(root, ".next", "static"), join(standaloneNextDir, "static"));
  copyFresh(join(root, "public"), join(standaloneDir, "public"));
}
