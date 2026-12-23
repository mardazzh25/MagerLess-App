                                                                      

                
                                                                             
                                                                        
                                                        
   
import json
import os
import random
import uuid
import urllib.request
import urllib.error
from abc import ABC, abstractmethod
from pathlib import Path

from dotenv import load_dotenv

                                                                           
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class QuestionProvider(ABC):
                             
                                                  
                                                                       

    @abstractmethod
    def get_questions(self, subject, level, amount=5, difficulty="easy"):
        pass


class AIQuestionGenerator(QuestionProvider):
                                                                     
    API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                                                                 
                                                                   
                                                                              
    DEFAULT_MODEL = "gemini-3.5-flash-lite"

    DIFFICULTY_TEXT = {
        "easy": "mudah (konsep dasar)",
        "medium": "sedang",
        "hard": "sulit (analisis dan penerapan)",
    }

    def __init__(self):
        self.__api_key = os.environ.get("GEMINI_API_KEY", "")
        self.model = os.environ.get("GEMINI_MODEL", self.DEFAULT_MODEL)
                                                                             
        self.last_error = ""

    def is_ready(self):
                                       
        return self.__api_key != "" and not self.__api_key.startswith("masukkan")

                                                           
                                                        
                                                           
    def _ask_ai(self, prompt):
                                                         
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                                                                  
                "responseMimeType": "application/json",
            },
        }
                                                                           
        data_bytes = json.dumps(body).encode("utf-8")

                                             
        headers = {
            "x-goog-api-key": self.__api_key,
            "Content-Type": "application/json",
        }

                                                                   
        url = self.API_URL.replace("{model}", self.model)
        request = urllib.request.Request(url, data=data_bytes, headers=headers)

                                                                                 
        with urllib.request.urlopen(request, timeout=60) as response:
            answer_bytes = response.read()

                                                                        
        answer = json.loads(answer_bytes.decode("utf-8"))
        return answer["candidates"][0]["content"]["parts"][0]["text"]

    def _text_to_list(self, text):
                                                           
        start = text.find("[")
        end = text.rfind("]")
        if start == -1 or end == -1:
            return []
        try:
            return json.loads(text[start:end + 1])                             
        except ValueError:
            return []

    def _safe_ask(self, prompt):
                                                                           
                                                   
        self.last_error = ""
        if not self.is_ready():
            self.last_error = "GEMINI_API_KEY belum diisi di file .env."
            return []
        try:
            result = self._text_to_list(self._ask_ai(prompt))
            if not result:
                self.last_error = "Jawaban AI kosong atau formatnya tidak sesuai."
            return result
        except urllib.error.HTTPError as error:
                                                                           
            if error.code in (400, 403):
                self.last_error = "API key tidak valid atau tidak punya akses (kode " + str(error.code) + ")."
            elif error.code == 404:
                self.last_error = "Model '" + self.model + "' tidak ditemukan. Ganti GEMINI_MODEL di .env."
            elif error.code == 429:
                self.last_error = "Batas penggunaan gratis tercapai. Tunggu sebentar lalu coba lagi."
            else:
                self.last_error = "Server AI menolak permintaan (kode " + str(error.code) + ")."
        except (urllib.error.URLError, OSError):
                                                 
            self.last_error = "Tidak bisa terhubung ke AI. Periksa koneksi internet."
        except (KeyError, IndexError, ValueError):
            self.last_error = "Jawaban AI tidak bisa dibaca."
        return []

                                                           
                    
                                                           
    def get_questions(self, subject, level, amount=5, difficulty="easy"):
        amount = max(1, min(int(amount), 20))
        difficulty_text = self.DIFFICULTY_TEXT.get(difficulty, "mudah (konsep dasar)")

                                                                              
                                                                     
        prompt = (
            "Kamu adalah pembuat soal ujian. Buat " + str(amount) +
            " soal pilihan ganda untuk mata pelajaran/mata kuliah '" + subject +
            "' untuk jenjang " + level + ". Tingkat kesulitan: " + difficulty_text +
            ". Gunakan Bahasa Indonesia. Setiap soal punya tepat 4 pilihan "
            "dan hanya 1 jawaban benar. Balas HANYA dengan JSON array: "
            '[{"question": "...", "options": ["...", "...", "...", "..."], '
            '"answer": "salinan persis salah satu isi options"}]'
        )

        raw_list = self._safe_ask(prompt)

        results = []
        number = 0
        for item in raw_list:
                                                                 
            if not isinstance(item, dict):
                continue
            question = item.get("question", "")
            options = item.get("options", [])
            answer = item.get("answer", "")
            if question == "" or not isinstance(options, list):
                continue
            if len(options) != 4 or answer not in options:
                continue

            random.shuffle(options)                              
            number += 1

                                                                
                                                                          
            results.append({
                "question_id": number,
                "subject": subject,
                "question_text": question,
                "correct_answer": answer,
                "options": options,
                "difficulty": difficulty,
                "source": "AI",
            })
        return results

                                                           
                         
                                                           
    def generate_flashcards(self, user_id, subject, level, amount=5):
        amount = max(1, min(int(amount), 20))

        prompt = (
            "Buat " + str(amount) + " flashcard untuk mata pelajaran/mata kuliah '" +
            subject + "' jenjang " + level + ". Gunakan Bahasa Indonesia. "
            "Pertanyaan jelas, jawaban singkat (maksimal 2 kalimat). "
            'Balas HANYA dengan JSON array: [{"question": "...", "answer": "..."}]'
        )

        raw_list = self._safe_ask(prompt)

        cards = []
        for item in raw_list:
            if not isinstance(item, dict):
                continue
            question = item.get("question", "")
            answer = item.get("answer", "")
            if question == "" or answer == "":
                continue

                                                                
            cards.append({
                "card_id": "F" + uuid.uuid4().hex[:10],
                "user_id": user_id,
                "subject": subject,
                "question": question,
                "answer": answer,
                "mastered": False,
                "correct": 0,
                "wrong": 0,
            })
        return cards
