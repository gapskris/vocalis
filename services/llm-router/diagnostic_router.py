import httpx
import json

ROUTER_URL = "http://127.0.0.1:8005"
ROUTER_KEY = "k12nA6X6ecxwC-qNgH2M6Se2nhZ4_sCIbvnsOT-WDss"

def diagnose(query, bot_prompt, context):
    print(f"\n--- Diagnosing Query: '{query}' ---")
    payload = {
        "prompt": query,
        "context": context,
        "system_prompt": bot_prompt,
        "provider": "groq",
        "tenant_id": "1",
        "bot_id": 9
    }
    headers = {"X-API-Key": ROUTER_KEY}
    
    try:
        resp = httpx.post(f"{ROUTER_URL}/api/rag_llm", json=payload, headers=headers, timeout=30.0)
        print(f"Status Code: {resp.status_code}")
        data = resp.json()
        print(f"Validation Mode: {data.get('validation_mode', 'N/A')}")
        print(f"Answer: {data.get('answer', 'N/A')}")
        # The router usually returns more details in debug mode, but let's see what we get
        print(f"Full Response: {json.dumps(data, indent=2)}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    bot_prompt = "You are a Healthcare Information Assistant. Help patients with clinic hours. ALWAYS include a disclaimer."
    diagnose("What are the clinic hours? code:999", bot_prompt, "")
