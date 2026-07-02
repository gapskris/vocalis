import httpx
import asyncio
import os

BASE_URL = "http://127.0.0.1:8003"
BOT_ID = 1
AUDIO_FILE = "scripts/test_audio.wav"

async def parity_voice_test():
    async with httpx.AsyncClient() as client:
        if not os.path.exists(AUDIO_FILE):
            print(f"Missing test file: {AUDIO_FILE}")
            return

        with open(AUDIO_FILE, "rb") as f:
            audio_bytes = f.read()
        
        files = {"audio": ("test.wav", audio_bytes, "audio/wav")}
        data = {"session_id": "parity_test_session"}
        
        print(f"\nSending voice query to Public Voice (Widget)...")
        
        try:
            resp = await client.post(
                f"{BASE_URL}/api/public/bots/{BOT_ID}/voice",
                data=data,
                files=files,
                timeout=60.0
            )
            
            if resp.status_code == 200:
                res = resp.json()
                ai_text = res.get('ai_text', '')
                print(f"User Transcribed: '{res.get('user_text')}'")
                print(f"AI Response Snippet: '{ai_text[:100]}...'")
                
                if "Blue Elephant Synchronization" in ai_text:
                    print("\n✅ GLOBAL PROMPT DETECTED! Parity confirmed.")
                else:
                    print("\n❌ GLOBAL PROMPT MISSING. Check voice.py integration.")
            else:
                print(f"❌ Failed: {resp.text}")
                
        except Exception as e:
            print(f"Error during parity test: {e}")

if __name__ == "__main__":
    asyncio.run(parity_voice_test())
