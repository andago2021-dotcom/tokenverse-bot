import os
import re
import requests
from google import genai

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

WHALES = {
    "고래 1호 (거시 스윙/31일)": "0x218a65e21eddeece7a9df38c6bbdd89f692b7da2",
    "고래 2호 (시스템 추세/7일)": "0xca4903c207a0df58bf37d4bc8bbc5210726f53c8",
    "고래 3호 (초안전 메이저/45일)": "0x3dc908374e11623d8eb9f07dfc7a2e5e803a54b0",
}

summary_lines = []
url = "https://api.hyperliquid.xyz/info"
headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}

for name, addr in WHALES.items():
  response = requests.post(
      url,
      headers=headers,
      json={"type": "clearinghouseState", "user": addr.lower()},
      timeout=15,
  )
  if response.status_code != 200 or not response.text.strip():
    summary_lines.append(f"[{name}]\n- 데이터 조회 실패")
    continue

  res = response.json()
  positions = res.get("assetPositions", [])
  pos_texts = []
  for p in positions:
    item = p["position"]
    coin = item["coin"]
    szi = float(item["szi"])
    side = "롱(LONG)" if szi > 0 else "숏(SHORT)"
    entry = float(item["entryPx"])
    pnl = float(item["unrealizedPnl"])
    pos_texts.append(
        f"- {coin} {side} | 진입가: ${entry:,.2f} | 미실현손익: ${pnl:,.0f}"
    )

  if pos_texts:
    summary_lines.append(f"[{name}]\n" + "\n".join(pos_texts))
  else:
    summary_lines.append(f"[{name}]\n- 현재 포지션 없음")

raw_data = "\n\n".join(summary_lines)

client = genai.Client(api_key=GEMINI_API_KEY)
prompt = f"""
너는 '토큰버스(TokenVerse)' 채널의 수석 AI 애널리스트야.
아래 하이퍼리퀴드 S급 고래 3인조의 실시간 온체인 포지션 데이터를 보고,
텔레그램 구독자들이 한눈에 보기 좋게 핵심만 요약한 브리핑을 작성해 줘.

[작성 규칙 - 반드시 지킬 것]
1. 별표(**), 샵(###), 백틱(`), 대시 세 개(---) 같은 마크다운 기호는 절대 쓰지 마.
2. 구분선은 반드시 '──────────' 만 사용하고, 항목 표시는 '•' 또는 이모지(📌, 🚨, 1️⃣, 2️⃣, 3️⃣, ⚠️)만 써.
3. 아래 양식에 맞춰서 작성해 줘.

🐋 [토큰버스] 실시간 고래 온체인 브리핑
──────────
🚨 종합 마켓 센티먼트
• 방향성: (예: 100% 숏 우세 등)
• 한 줄 요약: (핵심만 간결하게 2줄 이내)

📊 주요 메이저 코인 포지션
• BTC: (고래별 핵심 진입가 및 수익)
• ETH: (고래별 핵심 진입가 및 수익)
• SOL 및 알트: (주목할 포지션 정리)

⚠️ 토큰버스 AI 리스크 주의
• (숏 스퀴즈/롱 스퀴즈 위험, 뇌동매매 금지 등 핵심 주의사항 2줄)
──────────
본 브리핑은 온체인 데이터 기반 참고용이며 투자 책임은 본인에게 있습니다.

[실시간 데이터]
{raw_data}
"""

ai_briefing = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
).text

clean_briefing = re.sub(r"[*#`]", "", ai_briefing)
clean_briefing = re.sub(
    r"^-{3,}$", "──────────", clean_briefing, flags=re.MULTILINE
)
clean_briefing = clean_briefing.strip()

tg_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
resp = requests.post(tg_url, data={"chat_id": CHAT_ID, "text": clean_briefing})
print("Status:", resp.status_code, resp.text)
