# app/conversations/manager.py
from collections import defaultdict

class ConversationManager:
    def __init__(self, max_history=10):
        self.history = defaultdict(list)
        self.completed = set()
        self.max_history = max_history

    def add_user_message(self, phone, msg):
        self.history[phone].append({"role": "user", "content": msg})
        self._trim(phone)

    def add_assistant_message(self, phone, msg):
        self.history[phone].append({"role": "assistant", "content": msg})
        self._trim(phone)

    def _trim(self, phone):
        self.history[phone] = self.history[phone][-self.max_history:]

    def get_messages(self, phone, system_prompt):
        return [{"role": "system", "content": system_prompt}] + self.history[phone]

    def is_completed(self, phone):
        return phone in self.completed

    def mark_completed(self, phone):
        self.completed.add(phone)
