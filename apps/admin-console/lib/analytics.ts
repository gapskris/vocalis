export async function captureEvent(event: string, properties: Record<string, any> = {}) {
  const key = process.env.NEXT_PUBLIC_POSTHOG_API_KEY;
  const host = process.env.NEXT_PUBLIC_POSTHOG_HOST ?? 'https://app.posthog.com';
  if (!key) return;

  try {
    await fetch(`${host}/capture/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: key, event, properties }),
    });
  } catch (e) {
    // swallow analytics errors
  }
}
