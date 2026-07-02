'use client';

export interface AssistantCardProps {
  name: string;
  type: string;
  dataSources: number;
  conversationCount?: number;
  status?: string;
  isActive?: boolean;
}

const badgeColor = (type: string) => {
  const t = type.toLowerCase();
  if (t === 'voice') return 'bg-purple-100 text-purple-700';
  if (t === 'chat') return 'bg-blue-100 text-blue-700';
  return 'bg-gray-100 text-gray-700';
};

export default function AssistantCard({ name, type, dataSources, conversationCount, isActive }: AssistantCardProps) {
  return (
    <div className="bg-white rounded-lg shadow p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <h4 className="font-semibold text-gray-900 truncate">{name}</h4>
          <div className="flex items-center gap-2 mt-1 flex-wrap">
            <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${badgeColor(type)}`}>{type}</span>
            {isActive !== undefined && (
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${isActive ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                {isActive ? '● Active' : '○ Idle'}
              </span>
            )}
          </div>
        </div>
      </div>
      <div className="mt-3 flex gap-4 text-sm text-gray-500">
        <span>📄 {dataSources} data source{dataSources !== 1 ? 's' : ''}</span>
        {conversationCount !== undefined && (
          <span>💬 {conversationCount.toLocaleString()} conversations</span>
        )}
      </div>
    </div>
  );
}
