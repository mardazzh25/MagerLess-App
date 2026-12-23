
import requests
import html
import random


class QuestionAPI:

    def __init__(self):
        self.base_url = "https://opentdb.com/api.php"

                                                                        
                                                                            
        self.category_map = {
            "general knowledge": 9,
            "matematika": 19,
            "mathematics": 19,
            "math": 19,
            "science": 17,
            "computer science": 18,
            "computers": 18,
            "python": 18,
            "database": 18,
            "artificial intelligence": 18,
            "kecerdasan artifisial": 18,
            "ai": 18,
            "teknologi": 18,
            "geography": 22,
            "history": 23
        }

    def get_questions(self, subject, amount=10, difficulty="easy"):
        subject_key = subject.strip().casefold()
        category = self.category_map.get(subject_key)
        if category is None:
            return []

        difficulty_order = {
            "easy": ["easy"],
            "medium": ["medium", "easy"],
            "hard": ["hard", "medium", "easy"]
        }
        attempts = difficulty_order.get(difficulty, ["easy"])

        try:
            for selected_difficulty in attempts:
                params = {
                    "amount": max(1, min(int(amount), 50)),
                    "type": "multiple",
                    "difficulty": selected_difficulty,
                    "category": category,
                    "encode": "url3986"
                }
                response = requests.get(self.base_url, params=params, timeout=15)
                response.raise_for_status()
                data = response.json()
                if data.get("response_code") != 0 or not isinstance(data.get("results"), list):
                    continue

                questions = []
                for number, item in enumerate(data["results"], start=1):
                    if not item.get("correct_answer") or not item.get("incorrect_answers"):
                        continue
                    question = html.unescape(item["question"])
                    answer = html.unescape(item["correct_answer"])
                    options = [html.unescape(option) for option in item["incorrect_answers"]]
                    options.append(answer)
                    random.shuffle(options)
                    questions.append({
                        "question_id": number,
                        "subject": subject,
                        "question_text": question,
                        "correct_answer": answer,
                        "options": options,
                        "difficulty": item.get("difficulty", selected_difficulty),
                        "source": "Open Trivia Database"
                    })
                if questions:
                    return questions
            return []
        except (requests.RequestException, ValueError, KeyError, TypeError) as error:
            print("API tidak dapat diakses:", error)
            return []
