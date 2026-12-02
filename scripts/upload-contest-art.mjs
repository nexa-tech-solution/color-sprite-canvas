// Replace contest entry images in the `submissions` bucket with the generated kid-style art.
// Usage: SUPABASE_SERVICE_ROLE_KEY=... node scripts/upload-contest-art.mjs <image_path> <file> [<image_path> <file> ...]
// image_path is submissions.image_path (e.g. <contest_id>/<device_id>.webp). Service role key never goes in .env.
import { readFile } from "node:fs/promises";

const url = process.env.VITE_SUPABASE_URL;
const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
const args = process.argv.slice(2);
if (!url || !key || args.length < 2 || args.length % 2) {
  console.error("Need VITE_SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY and <image_path> <file> pairs");
  process.exit(1);
}
for (let i = 0; i < args.length; i += 2) {
  const [path, file] = [args[i], args[i + 1]];
  const res = await fetch(`${url}/storage/v1/object/submissions/${path}`, {
    method: "POST",
    // New sb_secret_ keys are not JWTs: they go in `apikey` only. Legacy service_role JWTs also need Bearer.
    headers: { apikey: key, ...(key.startsWith("eyJ") && { Authorization: `Bearer ${key}` }), "Content-Type": "image/webp", "x-upsert": "true", "cache-control": "60" },
    body: await readFile(file),
  });
  console.log(res.ok ? "ok  " : "FAIL", path, res.ok ? "" : await res.text());
  if (!res.ok) process.exitCode = 1;
}
