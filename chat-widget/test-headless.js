const puppeteer = require('puppeteer');
const fs = require('fs');

(async () => {
  const browser = await puppeteer.launch({args:['--no-sandbox','--disable-setuid-sandbox']});
  const page = await browser.newPage();
  const logs = [];
  page.on('console', msg => logs.push(`${msg.type()}: ${msg.text()}`));
  try {
    await page.goto('http://localhost:8008/test.html', { waitUntil: 'networkidle2', timeout: 30000 });

    // Debug snapshot: print start of HTML in case widget didn't mount
    const snapshot = await page.content();
    console.log('PAGE_HTML_START:\n', snapshot.slice(0,1200));

    // Wait for widget root
    await page.waitForSelector('#vocalis-root', { timeout: 15000 });
    await page.waitForSelector('#vocalis-root .vocalis-widget', { timeout: 15000 });

    // Type a message and click send
    await page.type('#vocalis-root input[type="text"]', 'hello test');
    await page.click('#vocalis-root button');

    // Wait a bit for simulated streaming reply
    await page.waitForTimeout(1500);

    // Capture screenshot
    const out = 'headless-snapshot.png';
    await page.screenshot({ path: out, fullPage: false });

    // Read localStorage key
    const convos = await page.evaluate(() => localStorage.getItem('vocalis:org_demo:convos'));

    console.log('---HEADLESS-RESULTS---');
    console.log('console logs:');
    logs.forEach(l => console.log(l));
    console.log('localStorage convos:', convos ? convos.slice(0,200) + (convos.length>200? '...':'') : 'null');
    console.log('screenshot:', out);
  } catch (err) {
    console.error('ERROR', err && err.message ? err.message : err);
  } finally {
    await browser.close();
  }
})();
