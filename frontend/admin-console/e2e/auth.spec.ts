import { test, expect } from '@playwright/test';

test.describe('Authentication Flow', () => {
  test('should redirect unauthenticated users to login', async ({ page }) => {
    // Clear localStorage to ensure no auth
    await page.evaluate(() => {
      localStorage.clear();
    });
    
    await page.goto('/');
    await expect(page).toHaveURL('/login');
  });

  test('should allow login with credentials', async ({ page }) => {
    await page.evaluate(() => {
      localStorage.clear();
    });
    
    await page.goto('/login');
    
    // Type credentials
    await page.fill('input[type="email"]', 'test@example.com');
    await page.fill('input[type="password"]', 'password123');
    
    // Click login button
    await page.click('button:has-text("Login")');
    
    // Should redirect to dashboard
    await page.waitForURL('/');
    await expect(page.locator('h1')).toContainText('Overview');
  });

  test('should persist auth after page refresh', async ({ page }) => {
    // Set auth in localStorage
    await page.evaluate(() => {
      localStorage.setItem('auth_user', JSON.stringify({
        id: 1,
        email: 'test@example.com',
        name: 'Test User',
      }));
      localStorage.setItem('auth_token', 'mock-token');
    });
    
    await page.goto('/');
    await expect(page.locator('h1')).toContainText('Overview');
    
    // Refresh page
    await page.reload();
    
    // Should still show dashboard
    await expect(page.locator('h1')).toContainText('Overview');
  });

  test('should clear auth on logout', async ({ page }) => {
    // Set auth
    await page.evaluate(() => {
      localStorage.setItem('auth_user', JSON.stringify({
        id: 1,
        email: 'test@example.com',
        name: 'Test User',
      }));
      localStorage.setItem('auth_token', 'mock-token');
    });
    
    await page.goto('/');
    
    // Logout
    await page.click('button:has-text("Logout")');
    
    // Should redirect to login
    await expect(page).toHaveURL('/login');
  });
});
