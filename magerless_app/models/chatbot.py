                                                              

import os
import requests
from pathlib import Path
from dotenv import load_dotenv

                                                
load_dotenv(Path(__file__).resolve().parents[2] / '.env')


class StudyChatbot:
                                                           

    API_URL = "https://api.groq.com/openai/v1/chat/completions"
    DEFAULT_MODEL = "llama-3.3-70b-versatile"

    SYSTEM_PROMPT = (
        "Kamu adalah MagerLess, AI Study Companion di aplikasi belajar. "
        "Gunakan bahasa Indonesia yang ramah, sabar, suportif, dan mudah dipahami. "
        "Bertindak seperti teman belajar yang membantu mahasiswa. "
        "Jelaskan konsep secara bertahap dan berikan contoh sederhana bila berguna. "
        "Bantu pengguna membuat ringkasan, memahami materi, menyusun target, "
        "memberi tips belajar, dan membuat latihan soal. "
        "Jawab dalam teks polos tanpa format Markdown (jangan pakai #, **, atau ---). "
        "Jika permintaan kurang jelas, tanyakan klarifikasi. "
        "Jangan mengaku mengetahui informasi yang tidak kamu ketahui."
    )

    def __init__(self, api_key=None, model=None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.model = model or os.getenv("GROQ_MODEL", self.DEFAULT_MODEL)
        self.conversation = [{"role": "system", "content": self.SYSTEM_PROMPT}]

    def reply(self, message):
        message = (message or "").strip()
        if not message:
            return "Tulis pesan atau materi yang ingin kamu pelajari."

        if not self.api_key:
            raise RuntimeError(
                "API key Groq belum ditemukan. Isi GROQ_API_KEY di file .env "
                "atau environment variable, lalu jalankan ulang MagerLess."
            )

        self.conversation.append({"role": "user", "content": message})

                                                           
        recent_messages = [self.conversation[0]] + self.conversation[-20:]

        try:
            response = requests.post(
                self.API_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": recent_messages,
                    "temperature": 0.7,
                    "max_tokens": 1200,
                },
                timeout=60,
            )
            if response.status_code == 401:
                raise RuntimeError("API key tidak valid. Periksa GROQ_API_KEY di file .env.")
            if response.status_code == 429:
                raise RuntimeError(
                    "Batas penggunaan API sedang tercapai. Tunggu sebentar lalu coba lagi."
                )
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"].strip()
            self.conversation.append({"role": "assistant", "content": answer})
            return answer or "Maaf, AI belum memberikan jawaban. Coba kirim ulang."
        except requests.Timeout as exc:
            self.conversation.pop()
            raise RuntimeError("Permintaan ke AI terlalu lama. Coba lagi sebentar.") from exc
        except requests.RequestException as exc:
            self.conversation.pop()
            detail = ""
            if getattr(exc, "response", None) is not None:
                detail = f" (HTTP {exc.response.status_code})"
            raise RuntimeError(f"Gagal menghubungi Groq API{detail}. Periksa koneksi internet.") from exc
        except (KeyError, IndexError, ValueError) as exc:
            self.conversation.pop()
            raise RuntimeError("Respons dari AI tidak dapat dibaca. Coba lagi.") from exc
        except RuntimeError:
            self.conversation.pop()
            raise

    def reset(self):
                                                                   
        self.conversation = [{"role": "system", "content": self.SYSTEM_PROMPT}]
