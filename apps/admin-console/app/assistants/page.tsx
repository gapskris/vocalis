'use client';
import { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { captureEvent } from '@/lib/analytics';

interface Bot {
  id: number;
  tenant_id?: number;
  name: string;
  description?: string;
}

export default function AssistantsPage() {
  const { user } = useAuth();
  const [bots, setBots] = useState<Bot[]>([]);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(false);

  const BFF = process.env.NEXT_PUBLIC_BFF_URL ?? 'http://localhost:8003';

  async function load() {
    setLoading(true);
    try {
      const res = await fetch(`${BFF}/bots`);
      if (res.ok) setBots(await res.json());
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function createBot(e: React.FormEvent) {
    e.preventDefault();
    if (!name) return;
    const res = await fetch(`${BFF}/bots`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tenant_id: 1, name, description }),
    });
    if (res.ok) {
      setName(''); setDescription('');
      await captureEvent('assistant_created', { name, by: user?.email });
      await load();
    }
  }

  async function deleteBot(id: number) {
    const res = await fetch(`${BFF}/bots/${id}`, { method: 'DELETE' });
    if (res.ok) await load();
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-semibold mb-4">Assistants</h2>
      <form onSubmit={createBot} className="space-y-2 mb-6">
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" className="border px-3 py-2 rounded w-full" />
        <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Description" className="border px-3 py-2 rounded w-full" />
        <button
          className="px-4 py-2 bg-blue-600 text-white rounded"
          type="button"
          onClick={() => window.location.href = '/assistant'}
        >
          Create Assistant
        </button>
      </form>

      <div className="space-y-3">
        {loading && <p>Loading...</p>}
        {bots.map((b) => (
          <div key={b.id} className="bg-white p-4 rounded-xl shadow-sm border border-gray-100 flex items-center justify-between hover:border-blue-300 transition-colors">
            <div>
              <div className="font-semibold text-gray-900">{b.name}</div>
              <div className="text-sm text-gray-500">{b.description || 'No description provided'}</div>
            </div>
            <div className="flex gap-2">
              <button 
                onClick={() => window.location.href = `/assistants/${b.id}`} 
                className="px-4 py-1.5 text-sm font-medium bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors"
              >
                Manage
              </button>
              <button onClick={() => deleteBot(b.id)} className="px-3 py-1.5 text-sm font-medium text-red-500 hover:text-red-700">
                Delete
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
