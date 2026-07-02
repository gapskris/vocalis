import requests
import json
import time
from database import SessionLocal

db = SessionLocal()

from models import Bot
bot = db.query(Bot).filter(Bot.id == 1).first()
if getattr(bot, 'name', None):
    bot.is_public = True
    bot.allowed_origins = ["*"]
    db.commit()
    print(f"Set Bot 1 ({bot.name}) to public.")
else:
    print("Bot 1 not found.")
db.close()

# Give BFF a second to maybe auto-reload if it's using uvicorn --reload
time.sleep(2)

# 2. Test /config endpoint
print("\n--- Testing GET /api/public/bots/1/config ---")
try:
    res = requests.get("http://localhost:8000/api/public/bots/1/config", headers={"Origin": "http://example.com"})
    print("Status:", res.status_code)
    print("Response:", res.text)
except Exception as e:
    print("Error:", e)

# 3. Test /chat endpoint
print("\n--- Testing POST /api/public/bots/1/chat ---")
try:
    res = requests.post(
        "http://localhost:8000/api/public/bots/1/chat",
        headers={"Origin": "http://example.com", "Content-Type": "application/json"},
        json={"query": "Hello, what company are you for?"},
        stream=True
    )
    print("Status:", res.status_code)
    for line in res.iter_lines():
        if line:
            print(line.decode('utf-8'))
except Exception as e:
    print("Error:", e)

# 4. Create local test HTML
html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>Widget Test</title>
</head>
<body style="font-family: sans-serif; background: #f0f0f0; margin: 0; padding: 20px;">
    <h1>Vocalis Public Widget Test</h1>
    <p>Look at the bottom right corner for the chat widget!</p>
    
    <!-- Embed the Widget -->
    <script 
        src="http://localhost:8000/static/widget.js" 
        data-bot-id="1" 
        data-base-url="http://localhost:8000">
    </script>
</body>
</html>
"""
with open("C:/tmp/test_widget.html", "w") as f:
    f.write(html_content)
    print("\nCreated C:/tmp/test_widget.html. You can open this in your browser to playfully test the UI.")
