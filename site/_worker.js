// fetch: moves visitors from the old host to listening.vvizh.com (ADR 0007), keeping path and
// query. Every other request is served from the static files in ./site.
//
// scheduled: a backup for GitHub's hourly cron, which can run late or skip a slot (ADR 0009,
// 0010). Every 10 minutes it asks GitHub when the ingest workflow last ran, and starts it with
// workflow_dispatch only when nothing ran in the last 70 minutes. Needs the secret GH_DISPATCH_TOKEN: a
// fine-grained token for imam-db/spotify-elt with "Actions: read and write" and nothing else.
const OLD_HOST = "spotify.vvizh.com";
const NEW_HOST = "listening.vvizh.com";

const WORKFLOW_URL =
  "https://api.github.com/repos/imam-db/spotify-elt/actions/workflows/ingest.yml";
const RECENT_MS = 70 * 60 * 1000;

// Decides from the newest workflow run (or none) whether a backup run is needed.
export function needsBackup(latestRun, now) {
  if (!latestRun) return true;
  if (latestRun.status !== "completed") return false; // queued or running
  return now - Date.parse(latestRun.created_at) >= RECENT_MS;
}

async function github(path, token, init = {}) {
  return fetch(WORKFLOW_URL + path, {
    ...init,
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${token}`,
      "User-Agent": "listening-backup-cron",
      "X-GitHub-Api-Version": "2022-11-28",
      ...init.headers,
    },
  });
}

async function backupIngest(env, now) {
  const token = env.GH_DISPATCH_TOKEN;
  if (!token) {
    console.log("backup cron: GH_DISPATCH_TOKEN is not set, skipping");
    return;
  }
  const res = await github("/runs?per_page=1", token);
  if (!res.ok) {
    console.log(`backup cron: listing runs failed with ${res.status}`);
    return;
  }
  const latest = (await res.json()).workflow_runs?.[0];
  if (!needsBackup(latest, now)) {
    console.log(`backup cron: last run ${latest.created_at} (${latest.event}), nothing to do`);
    return;
  }
  const dispatch = await github("/dispatches", token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs: { trigger: "backup" } }),
  });
  console.log(`backup cron: workflow_dispatch returned ${dispatch.status}`);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === OLD_HOST) {
      url.hostname = NEW_HOST;
      return Response.redirect(url.toString(), 301);
    }
    return env.ASSETS.fetch(request);
  },

  async scheduled(controller, env, ctx) {
    ctx.waitUntil(backupIngest(env, controller.scheduledTime));
  },
};
