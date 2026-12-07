// Where the terminal server lives.
// Local: `make serve-terminal` runs it on port 7681.
// Deployed: replace the URL below with your Fly.io (or Render) app URL.
window.TERMINAL_URL =
  location.hostname === "localhost" || location.hostname === "127.0.0.1"
    ? "http://localhost:7681"
    : "https://the-forgotten-island.fly.dev";
