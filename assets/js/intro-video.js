/* /about/video/ (_pages/about_video.html): the media player around the intro video. The seek bar
   sits on a filmstrip of chapters, the transcript follows the voice, and the desktop dithers
   dark while the film runs, as Win98 did on shutdown. */
(function () {
  "use strict";

  var root = document.getElementById("video98");
  if (!root) return;

  function $(sel) { return root.querySelector(sel); }
  function all(sel) { return Array.prototype.slice.call(root.querySelectorAll(sel)); }

  var video = $("video"), stage = $("[data-stage]"), start = $("[data-start]"), end = $("[data-end]");
  var seek = $("[data-seek]"), play = $("[data-play]"), mute = $("[data-mute]"), speed = $("[data-speed]");
  var now = $("[data-now]"), script = $("[data-script]");
  var chapters = all("[data-chapter]"), lines = all("[data-at]");
  var duration = +seek.max;
  var reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var SPEEDS = [1, 1.25, 1.5];
  var reading = false, line = null, frame = 0;

  video.controls = false;
  start.hidden = false;
  $("[data-deck]").hidden = false;
  $("[data-total]").textContent = clock(duration);

  function clock(s) { s = Math.floor(s); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2); }

  function run() {
    var p = video.play();
    if (p) p.catch(function () { /* the error event or the still-visible Play button covers it */ });
  }
  function toggle() { if (video.paused) run(); else video.pause(); }
  function go(t) {
    end.hidden = true;
    video.currentTime = t;
    paint();
  }

  /* ================= what follows the clock ================= */

  function paint() {
    var t = video.currentTime;
    seek.value = t;
    seek.style.setProperty("--at", t / duration);
    seek.setAttribute("aria-valuetext", clock(t) + " of " + clock(duration));
    now.textContent = clock(t);
    var begun = start.hidden;
    chapters.forEach(function (c) {
      var on = begun && t >= +c.dataset.chapter && (t < +c.dataset.until || c === chapters[chapters.length - 1]);
      if (on) c.setAttribute("aria-current", "true"); else c.removeAttribute("aria-current");
    });
    var next = null;
    if (begun) lines.forEach(function (l) { if (+l.dataset.at <= t + 0.05) next = l; });
    if (next === line) return;
    if (line) line.removeAttribute("aria-current");
    line = next;
    if (!line) return;
    line.setAttribute("aria-current", "true");
    /* Scroll the transcript only, never the page, and not under a reader's hand */
    if (!reading) {
      var y = line.getBoundingClientRect().top - script.getBoundingClientRect().top + script.scrollTop;
      script.scrollTo({ top: y - script.clientHeight * 0.4, behavior: reduced ? "auto" : "smooth" });
    }
  }
  function tick() { paint(); frame = video.paused ? 0 : requestAnimationFrame(tick); }

  function state() {
    var on = !video.paused && !video.ended;
    root.classList.toggle("is-playing", on);
    play.lastElementChild.textContent = on ? "Pause" : "Play";
    if (on && !frame) tick();
  }

  video.addEventListener("play", function () { start.hidden = true; end.hidden = true; state(); });
  video.addEventListener("pause", state);
  video.addEventListener("seeked", paint);
  video.addEventListener("ended", function () { state(); end.hidden = false; });
  video.addEventListener("error", function () {
    start.hidden = true;
    $("[data-error]").hidden = false;
  });

  /* ================= controls ================= */

  start.addEventListener("click", function () { run(); play.focus({ preventScroll: true }); });
  play.addEventListener("click", toggle);
  video.addEventListener("click", function () { if (!video.controls) toggle(); });
  $("[data-replay]").addEventListener("click", function () { go(0); run(); play.focus({ preventScroll: true }); });
  $("[data-end-close]").addEventListener("click", function () { end.hidden = true; play.focus({ preventScroll: true }); });
  seek.addEventListener("input", function () { start.hidden = true; go(+seek.value); });
  chapters.forEach(function (c) { c.addEventListener("click", function () { go(+c.dataset.chapter); run(); }); });
  script.addEventListener("click", function (e) {
    var l = e.target.closest("[data-at]");
    if (!l || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    go(+l.dataset.at);
    run();
  });
  script.addEventListener("pointerenter", function (e) { reading = e.pointerType === "mouse"; });
  script.addEventListener("pointerleave", function () { reading = false; });

  mute.addEventListener("click", function () { video.muted = !video.muted; });
  video.addEventListener("volumechange", function () { mute.setAttribute("aria-pressed", video.muted); });
  speed.addEventListener("click", function () {
    video.playbackRate = SPEEDS[(SPEEDS.indexOf(video.playbackRate) + 1) % SPEEDS.length];
  });
  video.addEventListener("ratechange", function () {
    speed.textContent = video.playbackRate + "x";
    speed.setAttribute("aria-label", "Speed: " + video.playbackRate + "x");
  });

  /* Full screen shows the stage, so the closing dialog comes along; the browser's own controls
     stand in for the deck. iPhones can only do this for the video itself. */
  $("[data-full]").addEventListener("click", function () {
    if (stage.requestFullscreen) stage.requestFullscreen().catch(function () {});
    else if (video.webkitEnterFullscreen) video.webkitEnterFullscreen();
  });
  document.addEventListener("fullscreenchange", function () { video.controls = document.fullscreenElement === stage; });

  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || video.controls) return;
    if (e.target.closest("input, textarea, select, button, a, summary, [data-script]")) return;
    if (e.key === " ") { e.preventDefault(); toggle(); }
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      start.hidden = true;
      go(Math.max(0, Math.min(duration, video.currentTime + (e.key === "ArrowLeft" ? -5 : 5))));
    }
  });

  if (video.error) video.dispatchEvent(new Event("error"));
})();
