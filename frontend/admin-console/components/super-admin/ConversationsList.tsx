import { Conversation } from './types';

interface ConversationsListProps {
  conversations: Conversation[];
  selectedId: number | null;
  onSelectConversation: (id: number) => void;
}

const styles = {
  card: {
    backgroundColor: '#1e293b',
    border: '1px solid #334155',
    borderRadius: '12px',
    padding: '20px',
    boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)',
  },
  title: {
    fontSize: '18px',
    fontWeight: '600',
    color: '#f1f5f9',
    marginBottom: '16px',
  },
  listContainer: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '12px',
    maxHeight: '700px',
    overflowY: 'auto' as const,
  },
  conversationItem: (selected: boolean) => ({
    padding: '12px 16px',
    backgroundColor: selected ? '#3b82f6' : '#0f172a',
    border: selected ? '2px solid #3b82f6' : '1px solid #334155',
    borderRadius: '8px',
    cursor: 'pointer',
    transition: 'all 0.3s ease',
    color: selected ? '#f1f5f9' : '#e2e8f0',
  }),
  conversationName: {
    fontSize: '14px',
    fontWeight: '500',
    marginBottom: '4px',
    whiteSpace: 'nowrap' as const,
    overflow: 'hidden',
    textOverflow: 'ellipsis',
  },
  conversationMeta: {
    fontSize: '12px',
    color: 'inherit',
    opacity: 0.7,
  },
  emptyText: {
    textAlign: 'center' as const,
    color: '#94a3b8',
    padding: '40px 20px',
  },
};

export default function ConversationsList({
  conversations,
  selectedId,
  onSelectConversation,
}: ConversationsListProps) {
  return (
    <div style={styles.card as React.CSSProperties}>
      <h3 style={styles.title as React.CSSProperties}>
        💬 All Conversations ({conversations.length})
      </h3>
      {conversations.length === 0 ? (
        <div style={styles.emptyText as React.CSSProperties}>
          No conversations found
        </div>
      ) : (
        <div style={styles.listContainer as React.CSSProperties}>
          {conversations.map((conv) => (
            <div
              key={conv.id}
              onClick={() => onSelectConversation(conv.id)}
              style={styles.conversationItem(selectedId === conv.id) as React.CSSProperties}
            >
              <div style={styles.conversationName as React.CSSProperties}>
                {conv.title || `Conversation #${conv.id}`}
              </div>
              <div style={styles.conversationMeta as React.CSSProperties}>
                <img src="/bot-icon-clean.png" alt="" style={{ width: 12, height: 12, verticalAlign: 'middle', marginRight: 4 }} /> Bot {conv.bot_id} • 💬 {conv.message_count} messages
              </div>
              <div style={styles.conversationMeta as React.CSSProperties}>
                {new Date(conv.updated_at).toLocaleDateString()} at{' '}
                {new Date(conv.updated_at).toLocaleTimeString()}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
