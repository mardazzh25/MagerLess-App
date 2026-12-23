import string
from abc import ABC, abstractmethod
from ..utils import ask, ask_yes_no

class LearningActivity(ABC):
    def __init__(self, activity_id, subject):
        self.__activity_id = activity_id
        self.__subject = subject

    @property
    def activity_id(self):
        return self.__activity_id

    def get_subject(self):
        return self.__subject

    @abstractmethod
    def start_activity(self):
        pass

class Flashcard(LearningActivity):
    def __init__(self, card_id, user_id, subject, question, answer, mastered=False):
        super().__init__(card_id, subject)
        self.__user_id = user_id
        self.__question = question
        self.__answer = answer
        self.__mastered = mastered

    @property
    def mastered(self):
        return self.__mastered

    def show_question(self):
        print(f"  Pertanyaan : {self.__question}")

    def show_answer(self):
        print(f"  Jawaban    : {self.__answer}")

    def start_activity(self):
        self.show_question()
        input("\n[Enter] Lihat jawaban")
        self.show_answer()
        print()
        self.__mastered = ask_yes_no("Sudah menguasai kartu ini? (y/n): ")
        return self.__mastered

    def to_dict(self):
        return {"card_id": self.activity_id, "user_id": self.__user_id, "subject": self.get_subject(), "question": self.__question,
                "answer": self.__answer, "mastered": self.__mastered}

    @classmethod
    def from_dict(cls, d):
        return cls(d["card_id"], d["user_id"], d["subject"], d["question"],
                   d["answer"], d.get("mastered", False))

class Quiz(LearningActivity):
    def __init__(self, quiz_id, subject, questions):
        super().__init__(quiz_id, subject)
        self.__questions = list(questions)
        self.__score = 0

    def start_quiz(self):
        return self.start_activity()

    def start_activity(self):
        total = len(self.__questions)
        number = 0
        for question in self.__questions:
            number += 1
            print(f"\nSoal {number}/{total}")
            print(question.get_question())
            letters = string.ascii_uppercase[:len(question.options)]
            for letter, option in zip(letters, question.options):
                print(f"  {letter}. {option}")
            while True:
                answer = ask(f"Jawabanmu ({letters[0]}-{letters[-1]}): ").upper()
                if len(answer) == 1 and answer in letters:
                    break
                print("Pilihan tidak valid.")
            if self.submit_answer(question, answer):
                print("Benar!")
            else:
                print(f"Salah. Jawaban yang benar: {question.correct_answer}")
        return self.get_result()

    def submit_answer(self, question, letter):
        chosen = question.options[ord(letter) - 65]
        correct = question.check_answer(chosen)
        if correct:
            self.__score += 1
        return correct

    def calculate_score(self):
        total = len(self.__questions)
        return round(self.__score / total * 100) if total else 0

    def get_result(self):
        return {"subject": self.get_subject(), "score": self.__score,
                "total": len(self.__questions), "percent": self.calculate_score()}
