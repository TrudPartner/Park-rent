"""PARK RENT demo only. Never log updates, chat IDs, credentials or URLs."""
import os, json, re, sys, urllib.request, urllib.error
from datetime import datetime, date, timedelta, timezone

BASE = "https://trudpartner.github.io/Park-rent/"
CARS = ("Kia K5", "Hyundai Solaris", "Škoda Rapid", "Toyota Camry", "Kia Rio")
TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN = os.getenv("MANAGER_ID", "")
TODAY = datetime.now(timezone(timedelta(hours=3))).date()
EXAMPLE = f"/rent 1 {TODAY + timedelta(days=7)} 3"

def api(method, **params):
    req = urllib.request.Request("https://api.telegram.org/bot" + TOKEN + "/" + method,
        data=json.dumps(params).encode(), headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=9) as res:
        return json.load(res)["result"]

def send(uid, text, rows=None):
    if rows:
        return api("sendMessage", chat_id=uid, text=text, reply_markup={"inline_keyboard":rows})
    return api("sendMessage", chat_id=uid, text=text)

def handle(update):
    cb = update.get("callback_query")
    if cb:
        msg = cb.get("message", {})
        if str(cb["from"]["id"]) != ADMIN or str(msg.get("chat", {}).get("id")) != ADMIN:
            return
        match = re.fullmatch(r"(review|reject):(\d{1,16}):(\d{1,12})", cb.get("data",""))
        if not match or not msg.get("reply_markup"):
            return
        action, dest, number = match.groups()
        status = "В работе. Бронь пока не подтверждена." if action == "review" else "Отклонена."
        try:
            send(int(dest), f"Демо · Заявка № {number}. {status}")
        except urllib.error.HTTPError as ex:
            if ex.code not in (400,403): raise
            status += " Уведомление не доставлено."
        links = [[b for row in msg["reply_markup"]["inline_keyboard"] for b in row if "url" in b]]
        api("editMessageText", chat_id=ADMIN, message_id=msg["message_id"],
            text=msg["text"]+"\n"+status, reply_markup={"inline_keyboard":links if links[0] else []})
        return
    m = update.get("message", {})
    if m.get("chat",{}).get("type") != "private": return
    uid, text = m["chat"]["id"], m.get("text","").strip()
    if text == "/id":
        return send(uid, f"Ваш числовой ID: {uid}. Не публикуйте его.")
    if text in ("/start","/help","/cars"):
        return send(uid, "PARK RENT · Тест без реальной брони. Не отправляйте документы и личные данные.\n"+
            "\n".join(f"{i}. {name}" for i,name in enumerate(CARS,1))+
            "\n\nЗаявка: /rent номер_машины ГГГГ-ММ-ДД суток (1–30). Пример:\n"+EXAMPLE+
            "\nОтвет может занять несколько минут. Для теста используйте только вымышленные сведения.",
            [[{"text":"Демо автопарка","url":BASE+"#fleet"}]])
    if not text.startswith("/rent"): return
    if not ADMIN.isdigit(): return send(uid,"Приём заявок ещё не настроен.")
    try:
        cmd, car, start, days = text.split()
        when = date.fromisoformat(start)
        if cmd!="/rent" or start!=when.isoformat() or car not in "12345" or len(car)!=1 or not re.fullmatch("[1-9]|[12][0-9]|30",days) or not TODAY<=when<=TODAY+timedelta(days=365):
            raise ValueError
    except ValueError:
        return send(uid,"Нужны номер машины 1–5, дата в ближайший год и 1–30 суток. Пример:\n"+EXAMPLE)
    number=update["update_id"]
    till=when+timedelta(days=int(days))
    note=f"Демо · Заявка № {number}\n{CARS[int(car)-1]} · {when:%d.%m.%Y} — {till:%d.%m.%Y} · {days} сут."
    send(ADMIN,note,[[{"text":"Открыть в CRM","url":BASE+f"#request/{number}/{car}/{start}/{days}"}],
        [{"text":"В работу","callback_data":f"review:{uid}:{number}"},{"text":"Отклонить","callback_data":f"reject:{uid}:{number}"}]])
    return send(uid,note+"\nПередана менеджеру. Это не бронь.")

def main():
    if not TOKEN: sys.exit("Set PARK_BOT_TOKEN in Actions secrets first.")
    if ADMIN and not re.fullmatch("[1-9][0-9]{0,15}",ADMIN): sys.exit("Invalid PARK_MANAGER_ID.")
    if api("getWebhookInfo").get("url"): sys.exit("Use a separate demo bot without a webhook.")
    params=dict(timeout=0,limit=10,allowed_updates=["message","callback_query"])
    for item in api("getUpdates", **params):
        try: handle(item)
        except urllib.error.HTTPError as e:
            if e.code not in (400,403): raise
            print("Delivery failed. Check bot access and manager setup.")
        api("getUpdates",offset=item["update_id"]+1,limit=1,timeout=0)

if __name__=="__main__":
    try: main()
    except Exception: sys.exit("Telegram request failed. Check secrets, access and connectivity.")
