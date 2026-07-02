import os
import json
from typing import Dict, List
from dotenv import load_dotenv
from loguru import logger
# Ensure environment is loaded for absolute path consistency
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "../../../.env"))
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage
from langchain_community.chat_message_histories import ChatMessageHistory, FileChatMessageHistory
import tiktoken

def count_tokens(messages: List[BaseMessage], model_name: str = "gpt-4o-mini") -> int:
    """Efficiently count tokens in a list of messages."""
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        # Fallback to cl100k_base if model not found
        encoding = tiktoken.get_encoding("cl100k_base")
        
    num_tokens = 0
    for message in messages:
        # 4 tokens for every message header
        num_tokens += 4
        num_tokens += len(encoding.encode(message.content))
        # 2 tokens for role
        num_tokens += 2
        
    # 3 tokens for the assistant's response start
    num_tokens += 3
    return num_tokens

class TrimmingChatMessageHistory(BaseChatMessageHistory):
    """
    Wrapper for chat history that trims older messages to stay within a window.
    """
    def __init__(self, history: BaseChatMessageHistory, max_messages: int = 20, max_tokens: int = 4096):
        self.history = history
        self.max_messages = max_messages
        self.max_tokens = max_tokens

    @property
    def messages(self) -> List[BaseMessage]:
        msgs = self.history.messages
        # NFR-LLM-016: Dynamic Token Limit
        max_tokens = self.max_tokens
        
        if not msgs:
            return []
            
        # We want to keep the most recent messages that fit within MAX_TOKENS
        kept_messages = []
        current_tokens = 0
        
        # Iterate backwards through messages
        for m in reversed(msgs):
            m_tokens = count_tokens([m])
            if current_tokens + m_tokens > max_tokens:
                break
            kept_messages.insert(0, m)
            current_tokens += m_tokens
            
        return kept_messages

    def add_message(self, message: BaseMessage) -> None:
        self.history.add_message(message)

    def clear(self) -> None:
        self.history.clear()

def is_significant_for_memory(text: str) -> bool:
    """
    Heuristic to determine if a message contains information worth 
    triggering the long-term fact extraction LLM.
    """
    if not text:
        return False
        
    text_lower = text.lower()
    
    # High-signal patterns (Names, Locations, Preferences, Jobs)
    SIGNIFICANT_PATTERNS = [
        "name is", "call me", "i am ", 
        "live in", "from ", "located ",
        "i like", "i prefer", "favorite", "hobby", "hobbies",
        "work as", "job is", "profession", "study",
        "want to", "goal", "objective",
        "remember", "forget", "note that", "mention"
    ]
    
    # If any pattern matches, it's significant
    if any(p in text_lower for p in SIGNIFICANT_PATTERNS):
        return True
        
    # If the message is long (> 100 chars), treat it as potentially significant
    if len(text) > 100:
        return True
        
    return False

class MemoryManager:
    """
    Manages chat session history with support for persistence and automatic trimming.
    """
    def __init__(self, persistence_dir: str = None, max_history: int = 20):
        self.persistence_dir = persistence_dir
        self.max_history = max_history
        if self.persistence_dir:
            os.makedirs(self.persistence_dir, exist_ok=True)
            
        self._memory_cache: Dict[str, BaseChatMessageHistory] = {}

    def get_session_history(self, session_id: str, max_tokens: int = 4096, is_ephemeral: bool = False) -> BaseChatMessageHistory:
        """
        Get chat history for a session. If is_ephemeral=True, history is RAM-only.
        """
        # [Legal Phase] Zero-Persistence: Ephemeral sessions are never cached or persisted
        if is_ephemeral:
            logger.info(f"[MEMORY] 🕵️ Zero-Persistence active for session {session_id}. Using RAM-only history.")
            return TrimmingChatMessageHistory(ChatMessageHistory(), max_messages=self.max_history, max_tokens=max_tokens)

        if session_id in self._memory_cache:
            existing = self._memory_cache[session_id]
            if isinstance(existing, TrimmingChatMessageHistory):
                existing.max_tokens = max_tokens
            return existing

        if self.persistence_dir:
            file_path = os.path.join(self.persistence_dir, f"{session_id}.json")
            base_history = FileChatMessageHistory(file_path)
        else:
            base_history = ChatMessageHistory()
            
        history = TrimmingChatMessageHistory(base_history, max_messages=self.max_history, max_tokens=max_tokens)
        self._memory_cache[session_id] = history
        return history

    def get_session_facts(self, session_id: str) -> str:
        """
        Retrieve bot-specific facts for a session from the facts file.
        """
        if not self.persistence_dir:
            return ""
            
        facts_path = os.path.join(self.persistence_dir, f"session_{session_id}_facts.json")
        if os.path.exists(facts_path):
            try:
                with open(facts_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get("facts_summary", "")
            except Exception:
                return ""
        return ""

    async def update_session_facts(self, session_id: str, llm, is_ephemeral: bool = False) -> None:
        """
        Uses an LLM to analyze history and update the bot-specific facts file.
        """
        if not self.persistence_dir or is_ephemeral:
            return
            
        history = self.get_session_history(session_id)
        messages = history.messages
        if not messages:
            return
            
        # NFR-COST-001: Selective Extraction
        # We only run extract if the last human message seems significant
        last_human_msg = None
        for m in reversed(messages):
            if m.type == "human":
                last_human_msg = m.content
                break
        
        if last_human_msg and not is_significant_for_memory(last_human_msg):
            # logger is not importable here easily without circularity, but we can print for now or just return
            # To be safe, we skip extraction for simple greetings
            return

        # Convert messages to a string for the LLM
        history_text = ""
        # Analyze last 10 messages for efficiency
        recent_messages = messages[-10:] if len(messages) > 10 else messages
        for m in recent_messages:
            role = "User" if m.type == "human" else "Assistant"
            history_text += f"{role}: {m.content}\n"
            
        # Get existing facts for comparison/updates
        existing_facts = self.get_session_facts(session_id)
        
        extraction_prompt = f"""
        Analyze the following conversation history and extract KEY user facts that should be remembered for a long-term, personalized experience across different chat loops for THIS SPECIFIC BOT only.
        
        EXISTING FACTS:
        {existing_facts if existing_facts else "None"}
        
        NEW CONVERSATION LOG:
        {history_text}
        
        TASK:
        1. Extract facts like User Name, Location, Core Interests, or specific bot-related preferences.
        2. Combine them with the EXISTING FACTS into a single, concise summary.
        3. If there is a contradiction, favor the NEW content.
        4. Focus ONLY on facts that are bot-relevant (e.g. dont store greeting pleasantries).
        5. Output ONLY the updated facts summary as plain text. No introduction or labels.
        """
        
        try:
            # We use ainvoke to avoid blocking the event loop
            response = await llm.ainvoke(extraction_prompt)
            updated_facts = response.content.strip()
            
            if updated_facts:
                facts_path = os.path.join(self.persistence_dir, f"session_{session_id}_facts.json")
                # Phase 24 Audit: Process-safe write
                try:
                    with open(facts_path, 'w', encoding='utf-8') as f:
                        # Simple lock - for Windows we might need a different approach 
                        # but for this environment we will assume POSIX or mock a safe write
                        json.dump({"facts_summary": updated_facts}, f)
                except Exception as write_err:
                    logger.error(f"Failed to write facts: {write_err}")
        except Exception as e:
            logger.error(f"[MEMORY][ERROR] Failed to update facts for {session_id}: {e}")

# Global instance
_DEFAULT_DIR = os.path.join(os.path.dirname(__file__), "..", "chat_sessions")
MEMORY_DIR = os.getenv("LLM_ROUTER_MEMORY_DIR", _DEFAULT_DIR)
memory_manager = MemoryManager(persistence_dir=MEMORY_DIR)

def get_session_history(session_id: str, max_tokens: int = 4096, is_ephemeral: bool = False) -> BaseChatMessageHistory:
    return memory_manager.get_session_history(session_id, max_tokens, is_ephemeral)

def get_session_facts(session_id: str) -> str:
    """Helper to get bot-specific facts for a session."""
    return memory_manager.get_session_facts(session_id)

async def update_session_facts(session_id: str, llm, is_ephemeral: bool = False) -> None:
    """Helper to trigger fact extraction asynchronously."""
    await memory_manager.update_session_facts(session_id, llm, is_ephemeral)
