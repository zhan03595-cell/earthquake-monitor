import requests
import json
import time
from datetime import datetime
import urllib3

# 取消 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==================== 配置資訊 ====================
API_URL = "https://twearthquake.zapto.org:30007/eew/Changhua8"
DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/1487691164986642585/ij5Y0Ex8PYLnrm-iBMyTNj7ZZFfRj4NKdSamIT7ZNJ7c2681hRLjc2x05mcqErcjyr9k"
CHECK_INTERVAL = 2  # 每 2 秒檢查一次

class EarthquakeMonitorService:
    def __init__(self):
        self.last_data_time = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0',
            'Origin': 'https://twearthquake.github.io',
            'Referer': 'https://twearthquake.github.io/'
        }

    def log(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")

    def send_discord_notification(self, data):
        """發送 Discord Webhook 通知"""
        try:
            eq = data.get('earthquake', {})
            # 嘗試獲取彰化預估資訊
            arrival = data.get('arrival', {}).get('Changhua', {})
            
            embed = {
                "title": "🚨 偵測到地震速報！",
                "description": f"**{eq.get('location', '未知')}** 發生地震",
                "color": 15158528, # 紅色
                "fields": [
                    {"name": "🕒 發生時間", "value": eq.get('time', '未知'), "inline": True},
                    {"name": "📊 地震規模", "value": f"{eq.get('magnitude', '?')} 級", "inline": True},
                    {"name": "📏 地震深度", "value": f"{eq.get('depth', '?')} km", "inline": True},
                    {"name": "⚠️ 最大震度", "value": f"{eq.get('intensity', '?')} 級", "inline": True},
                ],
                "footer": {"text": "24H 地震監控系統"},
                "timestamp": datetime.utcnow().isoformat()
            }
            
            if arrival:
                embed["fields"].append({
                    "name": "🏙️ 彰化預估", 
                    "value": f"震度 {arrival.get('intensity', '?')} 級 / {arrival.get('arrival_time', '?')} 秒後抵達", 
                    "inline": False
                })

            payload = {
                "content": "@everyone ⚠️ 地震預警通知！",
                "embeds": [embed]
            }
            
            response = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=10)
            if response.status_code == 204:
                self.log("Discord 通知發送成功")
            else:
                self.log(f"Discord 發送失敗，狀態碼: {response.status_code}")
        except Exception as e:
            self.log(f"Discord 發送異常: {e}")

    def run(self):
        self.log("地震監控服務已啟動 (24H 背景模式)")
        self.log(f"監控 API: {API_URL}")
        
        while True:
            try:
                response = requests.get(API_URL, headers=self.headers, timeout=5, verify=False)
                if response.status_code == 200:
                    data = response.json()
                    
                    # 檢查是否有地震數據
                    if 'earthquake' in data:
                        current_time = data['earthquake'].get('time', '')
                        
                        # 如果是新地震
                        if current_time and current_time != self.last_data_time:
                            self.last_data_time = current_time
                            location = data['earthquake'].get('location', '未知')
                            magnitude = data['earthquake'].get('magnitude', '?')
                            
                            self.log(f"🔔 檢測到新地震！位置: {location}, 規模: {magnitude}")
                            self.send_discord_notification(data)
                    else:
                        # 待機狀態 ({"What are u doing now": ...})
                        pass
                else:
                    self.log(f"API 請求失敗，狀態碼: {response.status_code}")
                
                time.sleep(CHECK_INTERVAL)
                
            except Exception as e:
                self.log(f"監控循環異常: {e}")
                time.sleep(5)

if __name__ == "__main__":
    service = EarthquakeMonitorService()
    service.run()
