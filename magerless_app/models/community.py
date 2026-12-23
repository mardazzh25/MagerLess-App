
from abc import ABC, abstractmethod
from pathlib import Path

from ..utils import line, now_str


                                                              
                     
                                                              

class CommunityPost(ABC):
    def __init__(
        self, post_id, user_id, author, title, subject, created_at=None
    ):
        self.__post_id = post_id
        self.__user_id = user_id
        self.__author = author
        self.__title = title
        self.__subject = subject
        self.__created_at = created_at or now_str()

    @property
    def post_id(self):
        return self.__post_id

    @property
    def user_id(self):
        return self.__user_id

    @property
    def author(self):
        return self.__author

    @property
    def title(self):
        return self.__title

    @property
    def subject(self):
        return self.__subject

    @property
    def created_at(self):
        return self.__created_at

    def get_post_info(self):
        return (
            f"[{self.__post_id}] {self.__title} - "
            f"{self.__subject} (oleh {self.__author})"
        )

    def edit_post(self, title=None, subject=None):
        if title is not None:
            self.__title = title.strip()

        if subject is not None:
            self.__subject = subject.strip()

    def _base_dict(self):
        return {
            "post_id": self.__post_id,
            "user_id": self.__user_id,
            "author": self.__author,
            "title": self.__title,
            "subject": self.__subject,
            "created_at": self.__created_at
        }

    @abstractmethod
    def display_post(self):
        pass


                                                              
                  
                                                              

class CommunityAnswer:
    def __init__(
        self, answer_id, question_id, user_id,
        author, content, created_at=None
    ):
        self.__answer_id = answer_id
        self.__question_id = question_id
        self.__user_id = user_id
        self.__author = author
        self.__content = content
        self.__created_at = created_at or now_str()

    @property
    def answer_id(self):
        return self.__answer_id

    @property
    def question_id(self):
        return self.__question_id

    @property
    def user_id(self):
        return self.__user_id

    @property
    def author(self):
        return self.__author

    @property
    def content(self):
        return self.__content

    @property
    def created_at(self):
        return self.__created_at

    def create_answer(self, content):
        self.__content = content.strip()

    def edit_answer(self, content):
        self.__content = content.strip()

    def get_answer(self):
        return (
            f"{self.__author} ({self.__created_at}):\n"
            f"      {self.__content}"
        )

    def to_dict(self):
        return {
            "answer_id": self.__answer_id,
            "question_id": self.__question_id,
            "user_id": self.__user_id,
            "author": self.__author,
            "content": self.__content,
            "created_at": self.__created_at
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["answer_id"],
            data["question_id"],
            data["user_id"],
            data["author"],
            data["content"],
            data.get("created_at")
        )


                                                              
                    
                                                              

class CommunityQuestion(CommunityPost):
    def __init__(
        self, post_id, user_id, author, title, subject,
        content, answers=None, created_at=None
    ):
        super().__init__(
            post_id, user_id, author, title, subject, created_at
        )

        self.__content = content
        self.__answers = list(answers) if answers else []

    @property
    def content(self):
        return self.__content

    @property
    def answer_count(self):
        return len(self.__answers)

    @property
    def answers(self):
        return list(self.__answers)

    def add_answer(self, answer):
        self.__answers.append(answer)

    def get_answers(self):
        return self.answers

    def display_post(self):
        print(f"[Q#{self.post_id}] {self.title}")
        print(
            f"Mapel: {self.subject} | "
            f"Oleh: {self.author} | {self.created_at}"
        )
        print(f"\n{self.__content}\n")

        line()
        print(f"Jawaban ({self.answer_count}):")

        if not self.__answers:
            print("  Belum ada jawaban.")

        for number, answer in enumerate(self.__answers, start=1):
            print(f"  {number}. {answer.get_answer()}")

    def to_dict(self):
        data = self._base_dict()
        data["content"] = self.__content
        data["answers"] = [
            answer.to_dict() for answer in self.__answers
        ]
        return data

    @classmethod
    def from_dict(cls, data):
        answers = [
            CommunityAnswer.from_dict(answer)
            for answer in data.get("answers", [])
        ]

        return cls(
            data["post_id"],
            data["user_id"],
            data["author"],
            data["title"],
            data["subject"],
            data["content"],
            answers,
            data.get("created_at")
        )


                                                              
             
                                                              

class SharedNote(CommunityPost):
    def __init__(
        self, post_id, user_id, author, title, subject,
        content="", image_path="", created_at=None
    ):
        super().__init__(
            post_id, user_id, author, title, subject, created_at
        )

        self.__content = content
        self.__image_path = image_path

    @property
    def content(self):
        return self.__content

    @property
    def image_path(self):
        return self.__image_path

    def edit_content(self, content):
        self.__content = content.strip()

    def edit_image(self, image_path):
        self.__image_path = image_path

    def display_post(self):
        print(f"[N#{self.post_id}] {self.title}")
        print(
            f"Mapel: {self.subject} | "
            f"Oleh: {self.author} | {self.created_at}"
        )

        line()

        if self.__content:
            print(self.__content)

        print(f"\nGambar: {self.__image_path}")

    def to_dict(self):
        data = self._base_dict()
        data["content"] = self.__content
        data["image_path"] = self.__image_path
        return data

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["post_id"],
            data["user_id"],
            data["author"],
            data["title"],
            data["subject"],
            data.get("content", ""),
            data.get("image_path", ""),
            data.get("created_at")
        )


                                                              
                   
                                                              

class CommunityManager:
    def __init__(self, data_manager):
        self.__dm = data_manager

        data = self.__dm.load_community() or {}

        self.__questions = [
            CommunityQuestion.from_dict(item)
            for item in data.get("questions", [])
        ]

        self.__shared_notes = [
            SharedNote.from_dict(item)
            for item in data.get("shared_notes", [])
        ]

    def __save(self):
        self.__dm.save_community({
            "questions": [
                question.to_dict()
                for question in self.__questions
            ],
            "shared_notes": [
                note.to_dict()
                for note in self.__shared_notes
            ]
        })

    @staticmethod
    def __validate_jpg(image_path):
        if not image_path:
            raise ValueError("Shared Note wajib memiliki gambar JPG.")

        extension = Path(image_path).suffix.lower()

        if extension not in (".jpg", ".jpeg"):
            raise ValueError("Format gambar harus JPG atau JPEG.")

                                                              
               
                                                              

    def ask_question(self, user, title, subject, content):
        post_id = max(
            [question.post_id for question in self.__questions],
            default=0
        ) + 1

        question = CommunityQuestion(
            post_id,
            user.user_id,
            user.username,
            title,
            subject,
            content
        )

        self.__questions.append(question)
        self.__save()

        return question

    def view_questions(self):
        return list(reversed(self.__questions))

    def get_question(self, post_id):
        return next(
            (
                question for question in self.__questions
                if question.post_id == post_id
            ),
            None
        )

    def delete_question(self, post_id, user):
        question = self.get_question(post_id)

        if question is None:
            return False

        if question.user_id != user.user_id:
            return False

        self.__questions.remove(question)
        self.__save()

        return True

    def answer_question(self, post_id, user, content):
        question = self.get_question(post_id)

        if question is None:
            return None

        answer_id = 1 + max(
            [
                answer.answer_id
                for item in self.__questions
                for answer in item.answers
            ],
            default=0
        )

        answer = CommunityAnswer(
            answer_id,
            post_id,
            user.user_id,
            user.username,
            content
        )

        question.add_answer(answer)
        self.__save()

        return answer

                                                              
                  
                                                              

    def share_note(
        self, user, title, subject, content="", image_path=""
    ):
        self.__validate_jpg(image_path)

        post_id = max(
            [note.post_id for note in self.__shared_notes],
            default=0
        ) + 1

        note = SharedNote(
            post_id,
            user.user_id,
            user.username,
            title,
            subject,
            content,
            image_path
        )

        self.__shared_notes.append(note)
        self.__save()

        return note

    def view_shared_notes(self):
        return list(reversed(self.__shared_notes))

    def get_shared_note(self, post_id):
        return next(
            (
                note for note in self.__shared_notes
                if note.post_id == post_id
            ),
            None
        )

    def update_shared_note(
        self, post_id, user, title, subject,
        content, image_path=None
    ):
        note = self.get_shared_note(post_id)

        if note is None:
            return False

        if note.user_id != user.user_id:
            return False

        if image_path is not None:
            self.__validate_jpg(image_path)
            note.edit_image(image_path)

        note.edit_post(title, subject)
        note.edit_content(content)

        self.__save()

        return True

    def delete_shared_note(self, post_id, user):
        note = self.get_shared_note(post_id)

        if note is None:
            return False

        if note.user_id != user.user_id:
            return False

        self.__shared_notes.remove(note)
        self.__save()

        return True
