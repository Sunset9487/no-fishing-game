// 無頭瀏覽器冒煙測試：確認頁面能跑、沒有 JS 錯誤，並拍幾張截圖。
// 先安裝：npm i -D playwright && npx playwright install chromium
// 執行：  python3 build.py --debug && node test/smoke.js

const { chromium } = require('playwright');
const path = require('path');
const sleep = ms => new Promise(r => setTimeout(r, ms));

const FILE = 'file://' + path.resolve(__dirname, '..', 'debug.html');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1000, height: 640 } });

  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('ERR: ' + m.text()); });

  // 無頭瀏覽器沒有合成器，畫面不會自己更新，要靠呼叫推進
  const tick = async (n = 20) => {
    for (let i = 0; i < n; i++) { await sleep(50); await page.evaluate(() => __dbg.tick()); }
  };

  await page.goto(FILE);
  await sleep(900);
  await page.click('#bGo');            // 主畫面「開始遊戲」
  await page.click('#lvReservoir');     // 選關卡：石門水庫
  await tick(10);
  await page.screenshot({ path: 'shot-start.png' });

  // 走一段路，確認移動與碰撞沒爆
  await page.keyboard.down('w');
  await tick(20);
  await page.keyboard.up('w');

  // 第三人稱看角色動作
  await page.keyboard.press('v');
  await tick(10);
  await page.screenshot({ path: 'shot-third.png' });

  // 倒地的布娃娃物理
  await page.keyboard.press('k');
  await tick(10);
  await page.screenshot({ path: 'shot-ragdoll.png' });

  console.log('管理員:', (await page.evaluate(() => __dbg.w().length)), '位');
  console.log('AI 釣客:', (await page.evaluate(() => __dbg.ang().length)), '位');
  console.log('JS 錯誤:', errors.length);
  errors.forEach(e => console.log('  -', e));

  await browser.close();
  process.exit(errors.length ? 1 : 0);
})();
