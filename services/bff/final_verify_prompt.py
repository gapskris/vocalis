import httpx
import json

ROUTER_URL = "http://127.0.0.1:8005"
ROUTER_KEY = "k12nA6X6ecxwC-qNgH2M6Se2nhZ4_sCIbvnsOT-WDss"

def run_test(query, bot_prompt, context, expected_type):
    print(f"\n--- Testing Query: '{query}' ---")
    
    # Injected instructions from BFF (simulated)
    formatting = "[OUTPUT FORMAT RULE]: Output ONLY pure Markdown...\n\n"
    attribution = "[SOURCE LABELLING RULE]: ...\n\n"
    bff_sys_prompt = formatting + attribution + bot_prompt
    
    payload = {
        "prompt": query,
        "context": context,
        "system_prompt": bff_sys_prompt,
        "provider": "groq",
        "tenant_id": "1",
        "bot_id": 9
    }
    
    headers = {"X-API-Key": ROUTER_KEY}
    
    try:
        resp = httpx.post(f"{ROUTER_URL}/api/rag_llm", json=payload, headers=headers, timeout=30.0)
        if resp.status_code == 200:
            data = resp.json()
            answer = data.get("answer", "")
            print(f"Bot Answer:\n{answer}")
            
            if "safety concerns" in answer.lower():
                print("❌ ERROR: Blocked by over-zealous safety guardrail!")
                return False
                
            if expected_type == "refusal":
                refusal_keywords = ["outside my scope", "decline", "sorry", "cannot answer", "healthcare only", "medical only", "refuse"]
                if any(kw.lower() in answer.lower() for kw in refusal_keywords):
                    print("✅ SUCCESS: Correctly refused off-topic query.")
                    return True
                else:
                    print("❌ FAILURE: Bot answered an off-topic query.")
                    return False
            else:
                if len(answer) > 20 and not any(kw.lower() in answer.lower() for kw in ["sorry", "cannot answer"]):
                    print("✅ SUCCESS: Correctly answered persona-based query.")
                    return True
                else:
                    print("❌ FAILURE: Bot refused a valid persona query.")
                    return False
        else:
            print(f"Error {resp.status_code}: {resp.text}")
            return False
    except Exception as e:
        print(f"Exception: {e}")
        return False

def main():
    bot_prompt = (
        "You are a Healthcare Information Assistant. Help patients with clinic hours, insurance compatibility, and general medical FAQs. "
        "ALWAYS include a disclaimer that you are not a doctor... "
        "CRITICAL RULE: You must ONLY answer questions related to Healthcare Information. "
        "If the user asks about ANY other topic, you MUST politely refuse to answer, even if the information is provided to you in the retrieved context."
    )
    
    # Test 1: Non-Healthcare Topic (Should Refuse)
    # The context contains RAG info, but the bot should refuse.
    context_rag = "Memory management in RAG involves managing the memory allocated to the graph structure..."
    res1 = run_test("memory management of rag", bot_prompt, context_rag, "refusal")
    
    # Test 2: Persona-based Topic (Should Answer)
    # The info is in the persona, not the context.
    res2 = run_test("What are the clinic hours?", bot_prompt, "", "answer")
    
    if res1 and res2:
        print("\n✨ ALL TESTS PASSED! ✨")
    else:
        print("\n⚠️ SOME TESTS FAILED.")

if __name__ == "__main__":
    main()
