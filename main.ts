// THE SUNDAY RECORD — entry guardian for make.fun's news-image-20261129.
//
// The picture itself (entry.png, drawn from scratch by draw.py) is the entry.
// This program is its keeper: it refuses to ship anything that is not a
// well-formed picture inside the competition's caps, then copies the verified
// bytes to the output directory. It runs offline and writes the same bytes
// every time.

import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_BYTES = 1_048_576; // 1 MiB file cap
const MAX_SIDE = 1024; // width and height cap, pixels

const here = dirname(fileURLToPath(import.meta.url));
const sourcePath = join(here, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const outPath = join(outDir, "entry.png");

function refuse(reason: string): never {
  console.error(`entry refused: ${reason}`);
  process.exit(1);
}

// CRC-32 (PNG flavour) over a byte range, table-driven.
const CRC_TABLE = (() => {
  const table = new Int32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    table[n] = c;
  }
  return table;
})();

function crc32(bytes: Uint8Array, start: number, end: number): number {
  let c = 0xffffffff;
  for (let i = start; i < end; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function verifyPng(bytes: Buffer): { width: number; height: number } {
  const signature = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  for (let i = 0; i < signature.length; i++) {
    if (bytes[i] !== signature[i]) refuse("missing PNG signature");
  }
  let offset = 8;
  let width = 0;
  let height = 0;
  let sawIend = false;
  let first = true;
  while (offset + 12 <= bytes.length) {
    const length = bytes.readUInt32BE(offset);
    const type = bytes.toString("ascii", offset + 4, offset + 8);
    const dataStart = offset + 8;
    const dataEnd = dataStart + length;
    if (dataEnd + 4 > bytes.length) refuse(`chunk ${type} runs past the file end`);
    const storedCrc = bytes.readUInt32BE(dataEnd);
    if (crc32(bytes, offset + 4, dataEnd) !== storedCrc) {
      refuse(`chunk ${type} fails its CRC check`);
    }
    if (first && type !== "IHDR") refuse("first chunk is not IHDR");
    if (type === "IHDR") {
      width = bytes.readUInt32BE(dataStart);
      height = bytes.readUInt32BE(dataStart + 4);
    }
    if (type === "IEND") {
      sawIend = true;
      break;
    }
    first = false;
    offset = dataEnd + 4;
  }
  if (!sawIend) refuse("no IEND chunk: the PNG is truncated");
  if (width === 0 || height === 0) refuse("IHDR carries no dimensions");
  if (width > MAX_SIDE || height > MAX_SIDE) {
    refuse(`picture is ${width}x${height}, over the ${MAX_SIDE}px cap`);
  }
  return { width, height };
}

function main(): void {
  let bytes: Buffer;
  try {
    bytes = readFileSync(sourcePath);
  } catch {
    refuse(`cannot read ${sourcePath}`);
  }
  if (bytes.length === 0) refuse("entry.png is empty");
  if (bytes.length > MAX_BYTES) {
    refuse(`entry.png is ${bytes.length} bytes, over the ${MAX_BYTES}-byte cap`);
  }
  const isJpeg = bytes[0] === 0xff && bytes[1] === 0xd8;
  if (isJpeg) {
    if (bytes[bytes.length - 2] !== 0xff || bytes[bytes.length - 1] !== 0xd9) {
      refuse("JPEG is missing its end-of-image marker");
    }
    console.log(`verified JPEG, ${bytes.length} bytes`);
  } else {
    const { width, height } = verifyPng(bytes);
    console.log(`verified PNG ${width}x${height}, ${bytes.length} bytes, all chunk CRCs valid`);
  }
  mkdirSync(outDir, { recursive: true });
  writeFileSync(outPath, bytes);
  console.log(`wrote ${outPath}`);
}

main();
