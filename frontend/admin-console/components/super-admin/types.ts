export interface Conversation {
  id: number;
  bot_id: number;
  user_id: number;
  tenant_id: number;
  title: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: number;
  conversation_id: number;
  sender: 'user' | 'bot';
  content: string;
  created_at: string;
}

export interface User {
  id: number;
  email: string;
  name: string;
  role: 'user' | 'admin' | 'super_admin';
}

export interface Bot {
  id: number;
  name: string;
  description?: string;
}

export interface Tenant {
  id: number;
  name: string;
}

export interface ConversationFeedback {
  id: number;
  rating: number;
  comment?: string;
  quality_score: number;
  issues?: string[];
  created_at: string;
}
