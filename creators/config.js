// One switch for the creator program pages. Flip LIVE to true on launch day
// (and PROGRAM_LIVE = "true" in the Worker). Until then /press/ and /creators/ show a holding
// note; add ?preview=1 to any of them to see the full page.
window.TW_CREATORS = {
  LIVE: false,
  API_BASE: "https://turnwater-creators.REPLACE.workers.dev", // or "https://turnwater.app" once the route is on
  CONTACT: "creators@turnwater.app",
  TRAILER_YOUTUBE_ID: "",   // add when a trailer passes the real-photo bar
  SCREENSHOTS: [],          // e.g. [{src:"/press/shots/1.jpg", alt:"..."}]; only shots that passed the checks
  TURNSTILE_SITE_KEY: ""
};
