const puppeteer = require('puppeteer');

(async () => {
  const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox'] });
  const page = await browser.newPage();
  const logs = [];
  page.on('console', msg => logs.push(`${msg.type()}: ${msg.text()}`));
  
  try {
    console.log('--- Phase 1: Initial Chat ---');
    await page.goto('http://localhost:8003/static/widget_demo.html', { waitUntil: 'networkidle2' });
    
    // Wait for widget to mount
    await page.waitForSelector('.fixed.bg-white.shadow-2xl', { timeout: 5000 }).catch(() => {
        // If not open, click the bubble
        return page.click('button.fixed.bottom-6.right-6');
    });
    
    // Type and send a message
    await page.type('input[placeholder="Type your message..."]', 'Persistence Test Message');
    await page.keyboard.press('Enter');
    
    // Wait for message to appear
    await page.waitForFunction(() => {
        const messages = Array.from(document.querySelectorAll('.flex.flex-col.gap-1.w-full'));
        return messages.some(m => m.innerText.includes('Persistence Test Message'));
    }, { timeout: 10000 });
    
    console.log('✅ Message sent and verified in UI.');

    // Check sessionStorage
    const sessionData = await page.evaluate(() => {
        const key = 'vocalis:widget:1:convos';
        return {
            convos: sessionStorage.getItem(key),
            convId: sessionStorage.getItem('vocalis:widget:1:conv_id')
        };
    });
    
    console.log('sessionStorage (Pre-refresh):', sessionData);
    if (!sessionData.convos) throw new Error('sessionStorage "convos" is empty!');

    console.log('--- Phase 2: Page Refresh ---');
    await page.reload({ waitUntil: 'networkidle2' });
    
    // Check if message persists in UI
    const persistedMessage = await page.evaluate(() => {
        const messages = Array.from(document.querySelectorAll('.flex.flex-col.gap-1.w-full'));
        return messages.some(m => m.innerText.includes('Persistence Test Message'));
    });
    
    if (persistedMessage) {
        console.log('✅ Message persisted after refresh!');
    } else {
        console.log('❌ Message NOT found after refresh.');
        // Wait a bit more and check again
        await new Promise(r => setTimeout(r, 2000));
        const retry = await page.evaluate(() => {
            const messages = Array.from(document.querySelectorAll('.flex.flex-col.gap-1.w-full'));
            return messages.some(m => m.innerText.includes('Persistence Test Message'));
        });
        if (retry) console.log('✅ Message persisted (after delay)!');
        else throw new Error('Persistence failed in UI');
    }

    const sessionDataPost = await page.evaluate(() => {
        const key = 'vocalis:widget:1:convos';
        return {
            convos: sessionStorage.getItem(key),
            convId: sessionStorage.getItem('vocalis:widget:1:conv_id')
        };
    });
    console.log('sessionStorage (Post-refresh):', sessionDataPost);

    console.log('--- VERIFICATION SUCCESSFUL ---');
  } catch (err) {
    console.error('--- VERIFICATION FAILED ---');
    console.error(err.message);
    console.log('--- BROWSER CONSOLE LOGS ---');
    logs.forEach(l => console.log(l));
    const screenshot = 'error_verification.png';
    await page.screenshot({ path: screenshot });
    console.log('Screenshot saved to:', screenshot);
    process.exit(1);
  } finally {
    await browser.close();
  }
})();
