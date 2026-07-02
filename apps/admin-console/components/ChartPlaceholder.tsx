'use client';
import { useEffect, useState } from 'react';

interface BotActivity {
  name: string;
  conversation_count: number;
}

const BFF = process.env.NEXT_PUBLIC_BFF_URL ?? 'http://localhost:8003';

export default function ChartPlaceholder() {
  const [bots, setBots] = useState<BotActivity[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setLoading(false); return; }

    fetch(`${BFF}/api/bots`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((data: { bots?: BotActivity[] } | BotActivity[]) => {
        const list = Array.isArray(data) ? data : (data.bots ?? []);
        setBots(list);
      })
      .catch(() => setBots([]))
      .finally(() => setLoading(false));
  }, []);

  const maxCount = Math.max(...bots.map((b) => b.conversation_count || 0), 1);

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h3 className="text-lg font-semibold mb-1 text-gray-900">Conversations per Bot</h3>
      <p className="text-xs text-gray-400 mb-4">Lifetime volume by assistant</p>

      {loading ? (
        <div className="h-48 flex items-center justify-center">
          <div className="text-sm text-gray-400 animate-pulse">Loading activity data…</div>
        </div>
      ) : bots.length === 0 ? (
        <div className="h-48 flex items-center justify-center border-2 border-dashed border-gray-200 rounded-lg">
          <p className="text-gray-400 text-sm">No bots found — create an assistant to see activity here.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {bots.slice(0, 8).map((bot) => {
            const pct = Math.round(((bot.conversation_count || 0) / maxCount) * 100);
            return (
              <div key={bot.name}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="font-medium text-gray-700 truncate max-w-xs">{bot.name}</span>
                  <span className="text-gray-400 text-xs ml-2 shrink-0">
                    {(bot.conversation_count || 0).toLocaleString()} convos
                  </span>
                </div>
                <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-indigo-500 rounded-full transition-all duration-700"
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
