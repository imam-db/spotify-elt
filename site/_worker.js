// Moves visitors from the old host to listening.vvizh.com (ADR 0007), keeping path and query.
// Every other request is served from the static files in ./site.
const OLD_HOST = "spotify.vvizh.com";
const NEW_HOST = "listening.vvizh.com";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === OLD_HOST) {
      url.hostname = NEW_HOST;
      return Response.redirect(url.toString(), 301);
    }
    return env.ASSETS.fetch(request);
  },
};
