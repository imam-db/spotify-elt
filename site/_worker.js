// fetch: moves visitors from the old host to listening.vvizh.com (ADR 0007), keeping path and
// query. Every other request is served from the static files in ./site.
//
// scheduled: starts the hourly ingest (ADR 0012). GitHub's own cron runs late or skips slots,
// so the Worker is the main trigger:
//   "17 * * * *"   the hourly run, sent as trigger "cloudflare", unless a run is queued, running
//                  or started in the last 5 minutes (someone ran it by hand, say). Not longer:
//                  the backup often runs at :00 to :10, and a longer gap would skip every hour.
//   "*/10 * * * *" the backup (ADR 0010): only when nothing ran in the last 70 minutes, for when
//                  the hourly call itself failed.
// GitHub's schedule stays in ingest.yml every three hours, as the fallback if the token expires.
// Needs the secret GH_DISPATCH_TOKEN: a fine-grained token for imam-db/spotify-elt with
// "Actions: read and write" and nothing else.
const OLD_HOST = "spotify.vvizh.com";
const NEW_HOST = "listening.vvizh.com";

const WORKFLOW_URL =
  "https://api.github.com/repos/imam-db/spotify-elt/actions/workflows/ingest.yml";
const MINUTE = 60 * 1000;
export const HOURLY_CRON = "17 * * * *";
const HOURLY_GAP_MS = 5 * MINUTE;
const BACKUP_GAP_MS = 70 * MINUTE;

// Decides from the cron that fired and the newest workflow run (or none) whether to start the
// ingest, and with which trigger name; null means nothing to do.
export function triggerFor(cron, latestRun, now) {
  const hourly = cron === HOURLY_CRON;
  const trigger = hourly ? "cloudflare" : "backup";
  if (!latestRun) return trigger;
  if (latestRun.status !== "completed") return null; // queued or running
  const since = now - Date.parse(latestRun.created_at);
  return since >= (hourly ? HOURLY_GAP_MS : BACKUP_GAP_MS) ? trigger : null;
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

async function startIngest(env, cron, now) {
  const token = env.GH_DISPATCH_TOKEN;
  if (!token) {
    console.log(`cron ${cron}: GH_DISPATCH_TOKEN is not set, skipping`);
    return;
  }
  const res = await github("/runs?per_page=1", token);
  if (!res.ok) {
    console.log(`cron ${cron}: listing runs failed with ${res.status}`);
    return;
  }
  const latest = (await res.json()).workflow_runs?.[0];
  const trigger = triggerFor(cron, latest, now);
  if (!trigger) {
    console.log(`cron ${cron}: last run ${latest.created_at} (${latest.display_title}), nothing to do`);
    return;
  }
  const dispatch = await github("/dispatches", token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs: { trigger } }),
  });
  console.log(`cron ${cron}: workflow_dispatch (${trigger}) returned ${dispatch.status}`);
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
    ctx.waitUntil(startIngest(env, controller.cron, controller.scheduledTime));
  },
};
