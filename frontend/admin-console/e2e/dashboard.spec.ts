import { test, expect } from '@playwright/test';

test.describe('Dashboard Page', () => {
  test.beforeEach(async ({ page }) => {
    // Mock auth by setting localStorage
    await page.evaluate(() => {
      localStorage.setItem('auth_user', JSON.stringify({
        id: 1,
        email: 'test@example.com',
        name: 'Test User',
      }));
      localStorage.setItem('auth_token', 'mock-token');
    });
    await page.goto('/');
  });

  test('should display dashboard header', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Overview');
    await expect(page.locator('text=Account')).toBeVisible();
    await expect(page.locator('text=Monthly plan')).toBeVisible();
    await expect(page.locator('text=1,200 credits')).toBeVisible();
  });

  test('should display all metric cards', async ({ page }) => {
    const metrics = [
      'Daily Credits',
      'Remaining Credits',
      'Active Assistants',
      'Pending Approvals',
      'Queries (30d)',
      'Conversations',
    ];

    for (const metric of metrics) {
      await expect(page.locator(`text=${metric}`)).toBeVisible();
    }
  });

  test('should display metric values correctly', async ({ page }) => {
    await expect(page.locator('text=320')).toBeVisible(); // Daily Credits
    await expect(page.locator('text=1,200')).toBeVisible(); // Remaining Credits
    await expect(page.locator('text=12')).toBeVisible(); // Active Assistants
    await expect(page.locator('text=2')).toBeVisible(); // Pending Approvals
    await expect(page.locator('text=4,210')).toBeVisible(); // Queries
    await expect(page.locator('text=1,981')).toBeVisible(); // Conversations
  });

  test('should display credit chart', async ({ page }) => {
    await expect(page.locator('text=Credit Usage (30 days)')).toBeVisible();
    await expect(page.locator('select')).toBeVisible();
  });

  test('should display recent conversations', async ({ page }) => {
    await expect(page.locator('text=Recent Conversations')).toBeVisible();
    await expect(page.locator('text=SupportBot')).toBeVisible();
    await expect(page.locator('text=Payment not processed')).toBeVisible();
  });

  test('should display AI assistants section', async ({ page }) => {
    await expect(page.locator('text=AI Assistants')).toBeVisible();
    await expect(page.locator('text=Manage your assistants')).toBeVisible();
    await expect(page.locator('text=SupportBot')).toBeVisible();
    await expect(page.locator('text=SalesVoice')).toBeVisible();
  });

  test('should have working sidebar navigation', async ({ page }) => {
    const buildToggle = page.locator('button:has-text("Build")');
    await buildToggle.click();
    
    await expect(page.locator('text=AI Assistant')).toBeVisible();
    await expect(page.locator('text=Data Sources')).toBeVisible();
    await expect(page.locator('text=Installation')).toBeVisible();
  });

  test('should display top bar buttons', async ({ page }) => {
    await expect(page.locator('button:has-text("Create Assistant")')).toBeVisible();
    await expect(page.locator('button:has-text("Install Assistant")')).toBeVisible();
    await expect(page.locator('button:has-text("Logout")')).toBeVisible();
  });

  test('should logout and redirect to login', async ({ page }) => {
    const logoutButton = page.locator('button:has-text("Logout")');
    await logoutButton.click();
    
    // Should redirect to login page
    await expect(page).toHaveURL('/login');
  });

  test('should be responsive on mobile', async ({ page }) => {
    // Playwright automatically respects the viewport set in config
    await page.setViewportSize({ width: 375, height: 667 });
    
    await expect(page.locator('h1')).toContainText('Overview');
    await expect(page.locator('text=Daily Credits')).toBeVisible();
  });

  test('should display shortcuts panel', async ({ page }) => {
    await expect(page.locator('text=Shortcuts')).toBeVisible();
    await expect(page.locator('text=Install Assistant')).toBeVisible();
    await expect(page.locator('text=Upload Data Source')).toBeVisible();
  });

  test('should hover over assistant card', async ({ page }) => {
    const assistantCard = page.locator('text=SupportBot').first().locator('..').locator('..');
    
    // Check for shadow effect on hover
    await assistantCard.hover();
    await expect(assistantCard).toHaveClass(/hover:shadow-md/);
  });

  test('chart range selector should work', async ({ page }) => {
    const rangeSelect = page.locator('select');
    
    await expect(rangeSelect).toHaveValue('Range: 30d');
    
    await rangeSelect.selectOption('Range: 7d');
    await expect(rangeSelect).toHaveValue('Range: 7d');
  });
});
