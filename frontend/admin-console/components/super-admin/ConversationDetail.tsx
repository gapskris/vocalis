import { useState } from 'react';

interface Message {
  id: number;
  conversation_id: number;
  sender: 'user' | 'bot';
  content: string;
  created_at: string;
}

interface ConversationDetailProps {
  detail: {
    conversation: {
      id: number;
      bot_id: number;
      user_id: number;
      tenant_id: number;
      title: string | null;
      message_count: number;
      created_at: string;
      updated_at: string;
      bot: { id: number; name: string };
      user: { id: number; email: string; name: string };
      tenant: { id: number; name: string };
      messages: Message[];
      existing_feedback?: Array<{
        id: number;
        rating: number;
        comment?: string;
        quality_score: number;
        created_at: string;
      }>;
      user_feedback?: {
        rating: number;
        comment?: string;
        created_at: string;
      };
    };
  };
  onFeedbackSubmitted: () => void;
  token: string;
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
  metaSection: {
    backgroundColor: '#0f172a',
    padding: '12px',
    borderRadius: '8px',
    marginBottom: '16px',
    fontSize: '13px',
  },
  metaRow: {
    display: 'flex',
    justifyContent: 'space-between',
    marginBottom: '8px',
    color: '#e2e8f0',
  },
  label: {
    color: '#94a3b8',
    fontWeight: '500',
  },
  messagesContainer: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '12px',
    maxHeight: '400px',
    overflowY: 'auto' as const,
    padding: '12px',
    backgroundColor: '#0f172a',
    borderRadius: '8px',
    marginBottom: '16px',
  },
  message: (sender: string) => ({
    padding: '12px',
    borderRadius: '8px',
    backgroundColor: sender === 'user' ? '#1e40af' : '#16a34a',
    color: '#f1f5f9',
    fontSize: '13px',
    lineHeight: '1.5',
    wordWrap: 'break-word' as const,
  }),
  senderLabel: {
    fontSize: '11px',
    opacity: 0.7,
    marginBottom: '4px',
  },
  feedbackSection: {
    marginTop: '16px',
    padding: '12px',
    backgroundColor: '#0f172a',
    borderRadius: '8px',
    border: '1px solid #334155',
  },
  feedbackTitle: {
    fontSize: '14px',
    fontWeight: '600',
    color: '#f1f5f9',
    marginBottom: '12px',
  },
  formGroup: {
    marginBottom: '12px',
  },
  label2: {
    display: 'block',
    fontSize: '12px',
    fontWeight: '500',
    color: '#e2e8f0',
    marginBottom: '6px',
  },
  input: {
    width: '100%',
    padding: '8px 12px',
    backgroundColor: '#1e293b',
    border: '1px solid #334155',
    borderRadius: '6px',
    color: '#e2e8f0',
    fontSize: '12px',
    boxSizing: 'border-box' as const,
  },
  textarea: {
    width: '100%',
    padding: '8px 12px',
    backgroundColor: '#1e293b',
    border: '1px solid #334155',
    borderRadius: '6px',
    color: '#e2e8f0',
    fontSize: '12px',
    fontFamily: 'inherit',
    minHeight: '80px',
    resize: 'vertical' as const,
    boxSizing: 'border-box' as const,
  },
  checkboxGroup: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '8px',
  },
  checkboxLabel: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    fontSize: '12px',
    color: '#e2e8f0',
    cursor: 'pointer',
  },
  checkbox: {
    cursor: 'pointer',
  },
  ratingContainer: {
    display: 'flex',
    gap: '8px',
  },
  starButton: (selected: boolean) => ({
    fontSize: '24px',
    padding: '8px',
    backgroundColor: selected ? '#3b82f6' : '#0f172a',
    border: '1px solid #334155',
    borderRadius: '6px',
    cursor: 'pointer',
    transition: 'all 0.3s ease',
  }),
  submitButton: {
    width: '100%',
    padding: '10px',
    backgroundColor: '#10b981',
    color: '#f1f5f9',
    border: 'none',
    borderRadius: '6px',
    fontSize: '13px',
    fontWeight: '600',
    cursor: 'pointer',
    transition: 'all 0.3s ease',
    marginTop: '12px',
  },
  existingFeedback: {
    padding: '12px',
    backgroundColor: '#064e3b',
    borderRadius: '6px',
    border: '1px solid #10b981',
    marginBottom: '12px',
    fontSize: '12px',
  },
  feedbackRating: {
    color: '#fbbf24',
    fontWeight: '600',
    marginBottom: '4px',
  },
};

export default function ConversationDetail({
  detail,
  onFeedbackSubmitted,
  token,
}: ConversationDetailProps) {
  const { conversation } = detail;
  const [rating, setRating] = useState<number>(0);
  const [comment, setComment] = useState('');
  const [issues, setIssues] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [submitMessage, setSubmitMessage] = useState('');

  const availableIssues = [
    'hallucination',
    'irrelevant',
    'incomplete',
    'inaccurate',
    'verbose',
    'unclear',
  ];

  const handleIssueToggle = (issue: string) => {
    setIssues((prev) =>
      prev.includes(issue)
        ? prev.filter((i) => i !== issue)
        : [...prev, issue]
    );
  };

  const handleSubmitFeedback = async () => {
    if (rating === 0) {
      setSubmitMessage('⚠️ Please select a rating');
      return;
    }

    try {
      setSubmitting(true);
      setSubmitMessage('');

      const response = await fetch(
        `http://localhost:8003/super-admin/conversations/${conversation.id}/feedback`,
        {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            rating,
            comment,
            issues,
          }),
        }
      );

      if (!response.ok) {
        throw new Error(`Failed to submit feedback: ${response.statusText}`);
      }

      setSubmitMessage('✅ Feedback submitted successfully!');
      setRating(0);
      setComment('');
      setIssues([]);

      // Refresh conversation detail
      setTimeout(() => {
        onFeedbackSubmitted();
      }, 1000);
    } catch (err) {
      setSubmitMessage(
        `❌ Error: ${err instanceof Error ? err.message : 'Failed to submit'}`
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={styles.card as React.CSSProperties}>
      <h3 style={styles.title as React.CSSProperties}>
        Conversation Details
      </h3>

      {/* Meta Information */}
      <div style={styles.metaSection as React.CSSProperties}>
        <div style={styles.metaRow as React.CSSProperties}>
          <span style={styles.label as React.CSSProperties}>Title:</span>
          <span>{conversation.title || 'Untitled'}</span>
        </div>
        <div style={styles.metaRow as React.CSSProperties}>
          <span style={styles.label as React.CSSProperties}>Bot:</span>
          <span>{conversation.bot.name}</span>
        </div>
        <div style={styles.metaRow as React.CSSProperties}>
          <span style={styles.label as React.CSSProperties}>User:</span>
          <span>{conversation.user.name}</span>
        </div>
        <div style={styles.metaRow as React.CSSProperties}>
          <span style={styles.label as React.CSSProperties}>Tenant:</span>
          <span>{conversation.tenant.name}</span>
        </div>
        <div style={styles.metaRow as React.CSSProperties}>
          <span style={styles.label as React.CSSProperties}>Messages:</span>
          <span>{conversation.message_count}</span>
        </div>
      </div>

      {/* Messages */}
      <h4 style={{ fontSize: '13px', color: '#e2e8f0', marginBottom: '8px' }}>
        Messages:
      </h4>
      <div style={styles.messagesContainer as React.CSSProperties}>
        {conversation.messages.map((msg) => (
          <div key={msg.id}>
            <div style={styles.senderLabel as React.CSSProperties}>
              {msg.sender === 'user' ? '👤 User' : <><img src="/bot-icon-clean.png" alt="" style={{ width: 12, height: 12, verticalAlign: 'middle', marginRight: 4 }} /> Bot</>}
            </div>
            <div
              style={styles.message(msg.sender) as React.CSSProperties}
            >
              {msg.content}
            </div>
          </div>
        ))}
      </div>

      {/* Tenant User Feedback */}
      {detail.conversation.user_feedback ? (
        <div style={{
          ...styles.existingFeedback,
          backgroundColor: '#1e3a8a',
          borderColor: '#3b82f6',
          marginBottom: '20px'
        } as React.CSSProperties}>
          <div style={{ 
            fontSize: '14px', 
            fontWeight: '700', 
            marginBottom: '8px', 
            display: 'flex', 
            alignItems: 'center', 
            gap: '8px',
            color: '#fff'
          }}>
            👤 Tenant User Review
          </div>
          <div style={styles.feedbackRating as React.CSSProperties}>
            ⭐ {detail.conversation.user_feedback.rating}/5
          </div>
          {detail.conversation.user_feedback.comment && (
            <div style={{ color: '#e2e8f0', fontStyle: 'italic', marginTop: '4px' }}>
              "{detail.conversation.user_feedback.comment}"
            </div>
          )}
          <div style={{ fontSize: '10px', color: '#94a3b8', marginTop: '8px' }}>
            Submitted: {new Date(detail.conversation.user_feedback.created_at).toLocaleString()}
          </div>
        </div>
      ) : (
        <div style={{
          padding: '12px',
          backgroundColor: '#0f172a',
          borderRadius: '6px',
          border: '1px dashed #334155',
          marginBottom: '20px',
          fontSize: '12px',
          color: '#94a3b8',
          textAlign: 'center'
        }}>
          No user feedback submitted yet
        </div>
      )}

      {/* Existing Feedback */}
      {conversation.existing_feedback && conversation.existing_feedback.length > 0 && (
        <div style={styles.existingFeedback as React.CSSProperties}>
          <div style={styles.feedbackRating as React.CSSProperties}>
            ⭐ {conversation.existing_feedback[0].rating}/5 (Quality: {(conversation.existing_feedback[0].quality_score * 100).toFixed(0)}%)
          </div>
          {conversation.existing_feedback[0].comment && (
            <div>{conversation.existing_feedback[0].comment}</div>
          )}
        </div>
      )}

      {/* Feedback Form */}
      <div style={styles.feedbackSection as React.CSSProperties}>
        <div style={styles.feedbackTitle as React.CSSProperties}>
          ✍️ Submit Feedback
        </div>

        {/* Rating */}
        <div style={styles.formGroup as React.CSSProperties}>
          <label style={styles.label2 as React.CSSProperties}>
            Rating (1-5 stars):
          </label>
          <div style={styles.ratingContainer as React.CSSProperties}>
            {[1, 2, 3, 4, 5].map((star) => (
              <button
                key={star}
                onClick={() => setRating(star)}
                style={styles.starButton(rating >= star) as React.CSSProperties}
              >
                ⭐
              </button>
            ))}
          </div>
        </div>

        {/* Comment */}
        <div style={styles.formGroup as React.CSSProperties}>
          <label style={styles.label2 as React.CSSProperties}>
            Comment (optional):
          </label>
          <textarea
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Additional feedback..."
            style={styles.textarea as React.CSSProperties}
          />
        </div>

        {/* Issues */}
        <div style={styles.formGroup as React.CSSProperties}>
          <label style={styles.label2 as React.CSSProperties}>
            Issues Found:
          </label>
          <div style={styles.checkboxGroup as React.CSSProperties}>
            {availableIssues.map((issue) => (
              <label
                key={issue}
                style={styles.checkboxLabel as React.CSSProperties}
              >
                <input
                  type="checkbox"
                  checked={issues.includes(issue)}
                  onChange={() => handleIssueToggle(issue)}
                  style={styles.checkbox as React.CSSProperties}
                />
                {issue.charAt(0).toUpperCase() + issue.slice(1)}
              </label>
            ))}
          </div>
        </div>

        {/* Submit Button */}
        <button
          onClick={handleSubmitFeedback}
          disabled={submitting}
          style={{
            ...styles.submitButton,
            opacity: submitting ? 0.6 : 1,
            cursor: submitting ? 'not-allowed' : 'pointer',
          } as React.CSSProperties}
        >
          {submitting ? 'Submitting...' : 'Submit Feedback'}
        </button>

        {/* Message */}
        {submitMessage && (
          <div
            style={{
              marginTop: '12px',
              padding: '8px',
              borderRadius: '6px',
              backgroundColor:
                submitMessage.includes('✅') ? '#064e3b' : '#7f1d1d',
              color:
                submitMessage.includes('✅') ? '#10b981' : '#ef4444',
              fontSize: '12px',
              textAlign: 'center',
            } as React.CSSProperties}
          >
            {submitMessage}
          </div>
        )}
      </div>
    </div>
  );
}
