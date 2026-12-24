// The front page's scene: a film of four jobs, with the question for each typed into the box as it plays.
{
  const JOBS = [                                            // in the order of the film, each as long as the others (tools/film/hero.cjs)
    ["My AC isn't cooling", 2, 7, "Remove the filters by lifting them up and pulling the bottom edge toward you."],
    ["Replace my record player's needle", 4, 5, "Hold the new needle with the tweezers and push it firmly into the cartridge slot."],
    ["Add memory to my computer", 4, 8, "Push the plastic clips at the ends of the slot outward to open them."],
    ["Repot a cactus", 6, 7, "Fill the gaps around the cactus with more soil."],
  ];
  const film = document.querySelector("video.scene"), box = document.getElementById("q"), step = document.querySelector(".caption b"), says = document.querySelector(".caption span");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches, saves = navigator.connection?.saveData;
  let now = -1;
  if (still) document.querySelectorAll("video").forEach((v) => { v.autoplay = false; v.pause(); });
  if (still || saves) film.remove();
  else {
    film.src = matchMedia("(max-width: 860px)").matches ? film.dataset.small : film.dataset.wide;
    film.addEventListener("playing", () => film.classList.add("on"), { once: true });
    film.play().catch(() => {});                            // not allowed to: the picture stays
    const tick = () => {
      if (film.duration) {
        const at = (film.currentTime / film.duration) * JOBS.length, i = Math.min(JOBS.length - 1, Math.floor(at)), [ask, n, of, say] = JOBS[i];
        box.placeholder = ask.slice(0, Math.ceil(((at - i) / 0.22) * ask.length)) || " ";
        if (i !== now) { now = i; step.textContent = `Step ${n} of ${of}`; says.textContent = say; }
      }
      requestAnimationFrame(tick);
    };
    tick();
  }
  // "Show me" with nothing typed asks what the box shows
  box.form.addEventListener("submit", () => { if (!box.value.trim()) box.value = JOBS[Math.max(0, now)][0]; });
}
