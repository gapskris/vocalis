import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import List, Tuple
from loguru import logger

class VerbatimPruner:
    _instance = None
    _model = None
    _tokenizer = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VerbatimPruner, cls).__new__(cls)
        return cls._instance

    def _load_model(self, model_name: str = "gpt2"):
        """Lazy load the budget model."""
        if self._model is None:
            try:
                logger.info(f"[Pruner] Loading budget model: {model_name}...")
                self._tokenizer = AutoTokenizer.from_pretrained(model_name)
                self._model = AutoModelForCausalLM.from_pretrained(model_name)
                if torch.cuda.is_available():
                    self._model = self._model.to("cuda")
                self._model.eval()
                logger.info(f"[Pruner] Model {model_name} loaded successfully.")
            except Exception as e:
                logger.error(f"[Pruner] Failed to load model {model_name}: {e}")
                raise

    def get_token_perplexity(self, text: str) -> List[Tuple[str, float]]:
        """Calculate perplexity (negative log-likelihood) for each token in the text."""
        self._load_model()
        
        # Suppress tokenizer length warnings for chunked processing
        inputs = self._tokenizer(text, return_tensors="pt", add_special_tokens=False)
        input_ids = inputs["input_ids"]
        
        max_length = self._model.config.n_positions
        full_losses = []
        all_tokens = []
        
        # Process in chunks of max_length to avoid index-out-of-range for positional embeddings
        for i in range(0, input_ids.size(1), max_length):
            chunk = input_ids[:, i : i + max_length]
            if torch.cuda.is_available():
                chunk = chunk.to("cuda")
                
            with torch.no_grad():
                outputs = self._model(chunk, labels=chunk)
                logits = outputs.logits
            
            # Shift logits and labels for perplexity calculation
            shift_logits = logits[..., :-1, :].contiguous()
            shift_labels = chunk[..., 1:].contiguous()
            
            # Calculate loss per token
            loss_fct = torch.nn.CrossEntropyLoss(reduction="none")
            loss = loss_fct(shift_logits.view(-1, shift_logits.size(-1)), shift_labels.view(-1))
            
            # First token in chunk has no loss relative to the chunk prefix (causal simplified)
            # or we can assume it's a "start" token if we really cared about continuity.
            chunk_losses = [0.0] + loss.cpu().tolist()
            full_losses.extend(chunk_losses)
            
            chunk_tokens = self._tokenizer.convert_ids_to_tokens(chunk[0].cpu())
            all_tokens.extend(chunk_tokens)
            
        return list(zip(all_tokens, full_losses))

    def prune(self, text: str, ratio: float = 0.5) -> str:
        """
        Prune low-information tokens while maintaining verbatim integrity and word boundaries.
        """
        try:
            token_data = self.get_token_perplexity(text)
            
            # Group tokens by word. GPT-2 tokens starting with 'Ġ' indicate a new word/space.
            words = []
            current_word = []
            
            for i, (token, loss) in enumerate(token_data):
                # If it's a new word (starts with 'Ġ') and we have a current word, push it
                if (token.startswith('Ġ') or i == 0) and current_word:
                    words.append(current_word)
                    current_word = []
                current_word.append((i, (token, loss)))
            
            if current_word:
                words.append(current_word)
                
            # Calculate average loss per word
            word_data = []
            for word_tokens in words:
                avg_loss = sum(data[1] for idx, data in word_tokens) / len(word_tokens)
                word_data.append({
                    "tokens": word_tokens,
                    "avg_loss": avg_loss
                })
                
            # Determine how many words to keep
            num_to_keep = max(1, int(len(word_data) * ratio))
            
            # Sort words by their information density (avg_loss)
            sorted_words = sorted(enumerate(word_data), key=lambda x: x[1]["avg_loss"], reverse=True)
            
            keep_word_indices = {idx for idx, data in sorted_words[:num_to_keep]}
            
            # Reconstruct text
            pruned_parts = []
            for i, word in enumerate(word_data):
                if i in keep_word_indices:
                    for idx, (token, loss) in word["tokens"]:
                        clean_token = token.replace('Ġ', ' ').replace('Ċ', '\n')
                        pruned_parts.append(clean_token)
            
            return "".join(pruned_parts).strip()
            
        except Exception as e:
            logger.error(f"[Pruner] Pruning failed: {e}")
            return text

pruner = VerbatimPruner()
