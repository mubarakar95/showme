// Records the cooking page on a video, one screenshot per analysed frame, so the result plays at the video's speed
// however slow the analysis was:
//   node tools/record_demo.js "http://localhost:8000/cook?recipe=salad&view=head&video=/media/clip.webm&step=1&fps=15&autostart=1" frames/
//   ffmpeg -framerate 15 -i frames/%06d.jpg -c:v libx264 -pix_fmt yuv420p -crf 22 demo.mp4
// Needs Playwright with Chromium (npm i playwright; npx playwright install chromium).
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [url, dir, w = '1280', h = '720'] = process.argv.slice(2);
  fs.mkdirSync(dir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') console.log('page:', m.text()); });
  let n = 0;
  await page.exposeFunction('showmeFrame', async (t) => {
    await page.screenshot({ path: `${dir}/${String(n++).padStart(6, '0')}.jpg`, type: 'jpeg', quality: 88 });
    if (n % 100 === 0) console.log('frame', n, 't', t.toFixed(1));
  });
  await page.goto(url);
  await page.waitForFunction(() => window.showmeDone === true, null, { timeout: 0, polling: 1000 });
  await page.screenshot({ path: `${dir}/final.png` });
  console.log('frames', n);
  await browser.close();
})();
