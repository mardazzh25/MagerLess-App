import json
import os
from abc import ABC, abstractmethod
from ..config import DATA_DIR

class DataStorage(ABC):
    @abstractmethod
    def load_data(self, filepath, default=None):
        pass

    @abstractmethod
    def save_data(self, filepath, data):
        pass

class DataManager(DataStorage):
    def __init__(self, data_dir=DATA_DIR):
        os.makedirs(data_dir, exist_ok=True)
        self.__users_file = os.path.join(data_dir, "users.json")
        self.__sessions_file = os.path.join(data_dir, "sessions.json")
        self.__questions_file = os.path.join(data_dir, "questions.json")
        self.__notes_file = os.path.join(data_dir, "notes.json")
        self.__community_file = os.path.join(data_dir, "community.json")
        self.__flashcards_file = os.path.join(data_dir, "flashcards.json")
        self.__quiz_file = os.path.join(data_dir, "quiz_results.json")

    def load_data(self, filepath, default=None):
        if not os.path.exists(filepath):
            return default
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default

    def save_data(self, filepath, data):
        tmp = filepath + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, filepath)

    def load_users(self):
        return self.load_data(self.__users_file, [])

    def save_users(self, users):
        self.save_data(self.__users_file, users)

    def load_sessions(self):
        return self.load_data(self.__sessions_file, [])

    def save_sessions(self, sessions):
        self.save_data(self.__sessions_file, sessions)

    def load_questions(self):
        return []

    def save_questions(self, questions):
        return None

    def load_notes(self):
        return self.load_data(self.__notes_file, [])

    def save_notes(self, notes):
        self.save_data(self.__notes_file, notes)

    def load_community(self):
        return self.load_data(self.__community_file, {"questions": [], "shared_notes": []})

    def save_community(self, data):
        self.save_data(self.__community_file, data)

    def load_flashcards(self):
        return self.load_data(self.__flashcards_file, [])

    def save_flashcards(self, cards):
        self.save_data(self.__flashcards_file, cards)

    def load_quiz_results(self):
        return self.load_data(self.__quiz_file, [])

    def save_quiz_results(self, results):
        self.save_data(self.__quiz_file, results)
