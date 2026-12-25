// The colours a job is shown on: a sheet of paper behind it, the sleeves of the hands and the arrows. They are soft, all about as light as each
// other, and the same dark green is written on all of them, so that nothing on the page glares. The website's pictures take them from here too.
export const PAPERS = {
  peach: { bg: "#f7c8a6", sleeve: "#2b7a75", arrow: "#2a62ad", shadow: "#5a2a10" },
  butter: { bg: "#f5e1a4", sleeve: "#d4634b", arrow: "#2a62ad", shadow: "#4a3808" },
  sky: { bg: "#acd7ee", sleeve: "#e9b23c", arrow: "#c9432c", shadow: "#123a55" },
  blush: { bg: "#f1c1c6", sleeve: "#2b7a75", arrow: "#2a62ad", shadow: "#56202c" },
  dusk: { bg: "#b7c3e9", sleeve: "#dba53c", arrow: "#c9432c", shadow: "#1c2a5c" },
  sage: { bg: "#b7dec3", sleeve: "#d4634b", arrow: "#c9432c", shadow: "#15402a" },
  sand: { bg: "#dedbcb", sleeve: "#3d6fae", arrow: "#c9432c", shadow: "#33301e" },
};
for (const [n, p] of Object.entries(PAPERS)) p.name = n;
const NAMES = Object.keys(PAPERS);
// chosen by eye: the thing has to stand out from the paper. The rest take one by their name, always the same.
const PICKED = {
  peach: ["Masala chai", "Hang a picture", "Change the batteries in a remote", "Replace a leaking washing", "Change a car's cabin", "Plant a tomato", "Get an AC to turn", "Fix a dripping tap", "Tie a tie"],
  butter: ["Grow basil", "Add memory", "Unclog a shower", "Tie your shoelaces", "Fold a paper", "Hang a hammock", "Make pancakes", "Fill a small hole"],
  sky: ["Clean the outdoor unit", "Tomato mozzarella", "Oil a sewing", "Cook pasta", "Fix a loose door", "Set up a wifi", "Tie a Windsor", "Boil an egg"],
  blush: ["Fix a toilet", "Make coffee", "Replace a watch", "Descale an espresso", "Clean the filters", "Put a SIM", "Replace a skateboard", "Stop an AC", "Open a wine"],
  dusk: ["Fix a bike", "Repot a house", "Tie a bow tie", "Clean a computer mouse", "Clean a camera", "Descale a steam", "Repot a cactus", "Change a bulb", "Fry an egg"],
  sage: ["Replace a record", "Tie a bowline", "Check a car's engine", "Refill a stapler", "Stop a door", "Cheese and tomato", "Replace a car headlight", "Braid long", "Unblock a sink"],
  sand: ["Change a flat", "Sew on", "Clean the coils", "Clean a kitchen", "Change a car wiper", "Change the batteries in an AC", "Paint a wooden"],
};
export function paperName(title) {
  for (const [n, list] of Object.entries(PICKED)) if (list.some((s) => title.startsWith(s))) return n;
  let h = 7; for (const c of title.toLowerCase()) h = (h * 31 + c.codePointAt(0)) >>> 0;
  return NAMES[h % NAMES.length];
}
export const paper = (title) => PAPERS[paperName(title)];
