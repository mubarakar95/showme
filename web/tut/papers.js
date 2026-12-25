// The colours a job is shown on: a sheet of paper behind it, the sleeves of the hands, the arrows, and what is written on the paper.
// The website, the phone app and its pictures all take them from here, so a job has the same colour everywhere.
export const PAPERS = {
  tangerine: { bg: "#ff6a2b", ink: "#17120e", sleeve: "#1f3fd0", arrow: "#ffffff", shadow: "#6b1400" },
  butter: { bg: "#ffc83a", ink: "#17120e", sleeve: "#e0442a", arrow: "#1f3fd0", shadow: "#6b3a00" },
  sky: { bg: "#8ec9f5", ink: "#17120e", sleeve: "#ff6a2b", arrow: "#e0442a", shadow: "#0b2f5c" },
  rose: { bg: "#f6a5c8", ink: "#17120e", sleeve: "#1f3fd0", arrow: "#1f3fd0", shadow: "#5c0f34" },
  cobalt: { bg: "#2b50e6", ink: "#ffffff", sleeve: "#ffc83a", arrow: "#ffc83a", shadow: "#060f45" },
  mint: { bg: "#8fd6a4", ink: "#17120e", sleeve: "#e0442a", arrow: "#e0442a", shadow: "#0c3d22" },
  bone: { bg: "#efe8dc", ink: "#17120e", sleeve: "#1f3fd0", arrow: "#e0442a", shadow: "#3a2a18" },
};
const NAMES = Object.keys(PAPERS);
// chosen by eye: the thing has to stand out from the paper. The rest take one by their name, always the same.
const PICKED = {
  tangerine: ["Masala chai", "Hang a picture", "Change the batteries in a remote", "Replace a leaking washing", "Change a car's cabin", "Plant a tomato", "Get an AC to turn", "Fix a dripping tap", "Tie a tie"],
  butter: ["Grow basil", "Add memory", "Unclog a shower", "Tie your shoelaces", "Fold a paper", "Hang a hammock", "Make pancakes", "Fill a small hole"],
  sky: ["Clean the outdoor unit", "Tomato mozzarella", "Oil a sewing", "Cook pasta", "Fix a loose door", "Set up a wifi", "Tie a Windsor", "Boil an egg"],
  rose: ["Fix a toilet", "Make coffee", "Replace a watch", "Descale an espresso", "Clean the filters", "Put a SIM", "Replace a skateboard", "Stop an AC", "Open a wine"],
  cobalt: ["Fix a bike", "Repot a house", "Tie a bow tie", "Clean a computer mouse", "Clean a camera", "Descale a steam", "Repot a cactus", "Change a bulb", "Fry an egg"],
  mint: ["Replace a record", "Tie a bowline", "Check a car's engine", "Refill a stapler", "Stop a door", "Cheese and tomato", "Replace a car headlight", "Braid long", "Unblock a sink"],
  bone: ["Change a flat", "Sew on", "Clean the coils", "Clean a kitchen", "Change a car wiper", "Change the batteries in an AC", "Paint a wooden"],
};
export function paperName(title) {
  for (const [n, list] of Object.entries(PICKED)) if (list.some((s) => title.startsWith(s))) return n;
  let h = 7; for (const c of title.toLowerCase()) h = (h * 31 + c.codePointAt(0)) >>> 0;
  return NAMES[h % NAMES.length];
}
export const paper = (title) => PAPERS[paperName(title)];
