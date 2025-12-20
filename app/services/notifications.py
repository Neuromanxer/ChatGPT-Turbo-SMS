# app/services/notifications.py
def notify_owner(phone_number, history):
    print("\n" + "!" * 40)
    print(f"🚨 NEW ORDER LEAD FROM: {phone_number}")
    print("-" * 40)
    for msg in history:
        role = "Customer" if msg["role"] == "user" else "Assistant"
        print(f"{role}: {msg['content']}")
    print("!" * 40 + "\n")
