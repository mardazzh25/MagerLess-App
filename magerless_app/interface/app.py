import os
import random
import time
from .. import config
from ..config import EDUCATION_LEVELS, MUSIC_TRACKS, UNLOCK_THRESHOLDS, WIDTH
from ..utils import (ask, ask_password, ask_yes_no, clear, format_clock, format_duration, header, line, now_str, pause, read_multiline)
from ..services.storage import DataManager
from ..models.accounts import AccountManager
from ..models.study import (ContentQuestion, FeatureUnlock, FocusMusic, FocusSession, QuickNote,StudySessionRecord, StudyStatistics)
from ..models.learning import Flashcard, Quiz
from ..models.community import CommunityManager
from ..services.api_bank import QuestionAPI
from ..services.crud import CRUDManager
from ..models.progress import ProgressManager

class MagerLessApp:
    def __init__(self):
        self.__dm = DataManager()
        self.__accounts = AccountManager(self.__dm)
        self.__community = CommunityManager(self.__dm)
        self.__question_api = QuestionAPI()
        self.__crud = CRUDManager(self.__dm)

    def _get_stats(self, user):
        records = [StudySessionRecord.from_dict(d) for d in self.__dm.load_sessions()
                   if d["user_id"] == user.user_id]
        stats = StudyStatistics(user.user_id, records)
        unlock = FeatureUnlock()
        unlock.refresh(stats)
        return stats, unlock

    def _pick_subject(self, user, title="Pilih mata pelajaran", allowed=None):
        subjects = [s for s in user.subjects if allowed is None or s in allowed]
        if not subjects:
            return None
        print(f"\n{title}:\n")
        number = 0
        for subject in subjects:
            number += 1
            print(f"[{number}] {subject}")
        print("[0] Batal")
        while True:
            choice = ask(f"\n{title}: ")
            if choice == "0":
                return None
            if choice.isdigit() and 1 <= int(choice) <= len(subjects):
                return subjects[int(choice) - 1]
            print("Pilihan tidak valid.")

    def run(self):
        try:
            while True:
                clear()
                print("=" * WIDTH)
                print("M A G E R L E S S".center(WIDTH))
                print("Study More, Unlock More.".center(WIDTH))
                print("=" * WIDTH)
                print("\n" + "Welcome to MagerLess!".center(WIDTH) + "\n")
                print("[1] Register".center(WIDTH - 8))
                print("[2] Login".center(WIDTH - 8))
                print("[0] Exit".center(WIDTH - 8))
                if config.TIME_SCALE != 1.0:
                    print("\n(Mode demo: 1 detik nyata = 1 menit belajar)".center(WIDTH))
                print("\n" + "-" * WIDTH)
                choice = ask("Pilih menu: ")
                if choice == "1":
                    self._register()
                elif choice == "2":
                    self._login()
                elif choice == "0":
                    print("\nTerima kasih sudah memakai MagerLess. Tetap semangat belajar!")
                    return
        except (KeyboardInterrupt, EOFError):
            print("\n\nProgram dihentikan. Sampai jumpa!")

    def _register(self):
        clear()
        header("REGISTER")
        print()
        username = ask("Username : ")
        password = ask_password("Password : ")
        try:
            user = self.__accounts.register(username, password)
        except ValueError as err:
            print(f"\nRegistrasi gagal: {err}")
            pause()
            return
        print("\nRegistrasi berhasil!\n")
        self._setup_profile(user)

    def _setup_profile(self, user):
        header("SETUP PROFIL")
        print("\nJenjang pendidikan:")
        for key, label in EDUCATION_LEVELS.items():
            print(f"[{key}] {label}")
        while True:
            level = ask("\nPilih jenjang: ")
            if level in EDUCATION_LEVELS:
                break
            print("Pilihan tidak valid.")
        print("\nMata pelajaran yang ingin kamu kuasai:")
        print("Contoh: Python, Matematika, Database\n")
        subjects = []
        while True:
            subject = ask("Masukkan mata pelajaran: ")
            if subject:
                subjects.append(subject)
            elif not subjects:
                print("Minimal isi satu mata pelajaran.")
                continue
            if subjects and not ask_yes_no("Tambah mata pelajaran lain? (y/n): "):
                break
        user.set_profile(EDUCATION_LEVELS[level], subjects)
        self.__accounts.save()
        print("\nProfil berhasil dibuat!")
        print("Silakan login untuk melanjutkan.")
        pause("[Enter] Lanjut")

    def _login(self):
        clear()
        header("LOGIN")
        print()
        username = ask("Username : ")
        password = ask_password("Password : ")
        user = self.__accounts.login(username, password)
        if user is None:
            print("\nUsername atau password salah.")
            pause()
            return
        self._dashboard_loop(user)

    def _dashboard_loop(self, user):
        while True:
            stats, unlock = self._get_stats(user)
            clear()
            header("DASHBOARD")
            print(f"\n  Halo, {user.username}! Selamat datang kembali.\n")
            print(f"  {'Total waktu belajar'.ljust(19)}: {format_duration(stats.get_total_minutes())}")
            print(f"  {'Mata pelajaran'.ljust(19)}: {', '.join(user.subjects)}")
            for feature in UNLOCK_THRESHOLDS:
                status = "UNLOCKED" if unlock.check_unlock(feature) else "LOCKED"
                print(f"  {feature.ljust(19)}: {status}")
            print("\n" + "-" * WIDTH)
            print("  [1] Start Studying")
            print("  [2] Learning Features")
            print("  [3] Community")
            print("  [4] My Statistics")
            print("  [5] Logout")
            print("-" * WIDTH)
            choice = ask("\nPilih menu: ")
            if choice == "1":
                self._start_studying(user)
            elif choice == "2":
                self._learning_features(user)
            elif choice == "3":
                self._community_menu(user)
            elif choice == "4":
                self._statistics(user)
            elif choice == "5":
                self.__accounts.logout()
                print("\nKamu berhasil logout. Sampai jumpa!")
                pause("[Enter] Lanjut")
                return

    def _start_studying(self, user):
        while True:
            clear()
            header("START STUDYING")
            print("\nPilih mata pelajaran:\n")
            subjects = user.subjects
            number = 0
            for subject in subjects:
                number += 1
                print(f"[{number}] {subject}")
            print("[A] Tambah mata pelajaran baru")
            print("[0] Kembali")
            choice = ask("\nPilih mata pelajaran: ")
            if choice == "0":
                return
            if choice.upper() == "A":
                name = ask("Nama mata pelajaran baru: ")
                if name and user.add_subject(name):
                    self.__accounts.save()
                elif name:
                    print("Mata pelajaran sudah ada.")
                    pause("[Enter] Lanjut")
                continue
            if choice.isdigit() and 1 <= int(choice) <= len(subjects):
                subject = subjects[int(choice) - 1]
                break
            print("Pilihan tidak valid.")
            pause("[Enter] Lanjut")

        while True:
            duration = ask("\nDurasi belajar (menit): ")
            if duration.isdigit() and 1 <= int(duration) <= 720:
                duration = int(duration)
                break
            print("Masukkan angka 1 - 720.")

        music = FocusMusic()
        print("\nAktifkan Focus Music?\n[1] Ya\n[2] Tidak")
        while True:
            pick = ask("\nPilihan: ")
            if pick in ("1", "2"):
                break
            print("Pilihan tidak valid.")
        if pick == "1":
            music.enable_music()
            print("\nPilih lagu:")
            number = 0
            for track in MUSIC_TRACKS:
                number += 1
                print(f"[{number}] {track}")
            while True:
                track = ask("\nPilihan lagu: ")
                if track.isdigit() and 1 <= int(track) <= len(MUSIC_TRACKS):
                    music.select_track(MUSIC_TRACKS[int(track) - 1])
                    break
                print("Pilihan tidak valid.")
        else:
            music.disable_music()

        sessions = self.__dm.load_sessions()
        session = FocusSession(f"S{len(sessions) + 1:03d}", user.user_id, subject,
                               duration, music, config.TIME_SCALE)
        print("\nFocus Session siap dimulai!")
        pause("[Enter] Mulai belajar")
        session.start_session()
        self._focus_loop(user, session)

    def _focus_loop(self, user, session):
        while True:
            if session.is_time_up():
                self._complete_session(user, session)
                return
            clear()
            header("FOCUS SESSION")
            print(f"\nMata pelajaran : {session.subject}")
            print(f"Durasi         : {session.planned_minutes} menit")
            print(f"Waktu berjalan : {format_clock(session.get_elapsed_time())}")
            print(f"Sisa waktu     : {format_clock(session.get_remaining_time())}")
            print(f"Focus Music    : {session.music.get_music_status()}")
            print("\n" + "-" * WIDTH)
            print("  [1] Quick Notes")
            print("  [2] Finish Session")
            print("  [3] Exit / Simulate App Switching")
            print("-" * WIDTH)
            print("(Tekan Enter tanpa memilih untuk memperbarui timer)")
            choice = ask("\nPilih menu: ")
            if choice == "1":
                self._quick_notes(user, session)
            elif choice == "2":
                if self._finish_early(user, session):
                    return
            elif choice == "3":
                session.simulate_exit()
                clear()
                header("FOCUS SESSION ACTIVE")
                print("\nKamu mencoba membuka aplikasi lain...\n")
                print("MagerLess tetap berada dalam Focus Session.")
                print("Timer tetap berjalan.\n")
                print("Waktu belajar tidak dihentikan.")
                pause("[Enter] Kembali ke Focus Session")

    def _quick_notes(self, user, session):
        clear()
        header("QUICK NOTES")
        print("\nTulis catatanmu: (kosongkan untuk batal)")
        content = ask("> ")
        if content:
            notes = self.__dm.load_notes()
            note = QuickNote(len(notes) + 1, user.user_id, session.session_id)
            note.create_note(content)
            notes.append(note.to_dict())
            self.__dm.save_notes(notes)
            print("\nCatatan berhasil disimpan!")
        pause("[Enter] Kembali ke Focus Session")

    def _pick_content_question(self, subject):
        questions = [ContentQuestion.from_dict(d) for d in self.__dm.load_questions()
                     if d["subject"].casefold() == subject.casefold()]
        if questions:
            return random.choice(questions)
        return ContentQuestion(0, subject, "Tuliskan satu hal yang sudah kamu pelajari "
                               "pada sesi ini (min. 10 karakter).")

    def _finish_early(self, user, session):
        clear()
        header("FINISH SESSION")
        print("\nKamu ingin mengakhiri sesi lebih awal.\n")
        print("Jawab pertanyaan berikut untuk menyelesaikan sesi:")
        print("(kosongkan jawaban untuk batal)\n")
        question = self._pick_content_question(session.subject)
        print("Pertanyaan:")
        print(question.get_question())
        answer = ask("\nJawaban: ")
        if not answer:
            return False
        if not question.check_answer(answer):
            print("\nJawaban belum tepat. Sesi tetap berjalan, ayo lanjut belajar!")
            pause("[Enter] Kembali ke Focus Session")
            return False
        session.finish_early()
        actual = session.get_actual_minutes()
        print("\n" + "-" * WIDTH)
        print("Sesi berhasil diselesaikan!\n")
        print(f"Durasi yang direncanakan : {session.planned_minutes} menit")
        print(f"Durasi aktual            : {actual} menit")
        if actual > 0:
            new_features = self._record_session(user, session)
            print(f"Waktu belajar tercatat   : {actual} menit")
            print("\nGood job! Keep building your study habit.")
            self._announce_unlocks(new_features)
        else:
            print("Waktu belajar tercatat   : 0 menit (sesi kurang dari 1 menit)")
        pause("[Enter] Kembali ke Dashboard")
        return True

    def _complete_session(self, user, session):
        session.auto_finish()
        new_features = self._record_session(user, session)
        clear()
        header("SESSION COMPLETED")
        print("\nWaktu belajar selesai!\n")
        print(f"Durasi aktual : {session.get_actual_minutes()} menit\n")
        print("Waktu belajar berhasil dicatat.")
        print("Focus Session otomatis berakhir.\n")
        print("Study More, Unlock More.")
        self._announce_unlocks(new_features)
        pause("[Enter] Kembali ke Dashboard")

    def _record_session(self, user, session):
        _, unlock_before = self._get_stats(user)
        before = set(unlock_before.get_unlocked_features())
        record = StudySessionRecord(session.session_id, user.user_id, session.subject,
                                    session.planned_minutes, session.get_actual_minutes(),
                                    session.start_time, session.end_time, session.status)
        sessions = self.__dm.load_sessions()
        sessions.append(record.to_dict())
        self.__dm.save_sessions(sessions)
        _, unlock_after = self._get_stats(user)
        return [f for f in unlock_after.get_unlocked_features() if f not in before]

    @staticmethod
    def _announce_unlocks(features):
        for feature in features:
            print(f"\n*** Selamat! Fitur baru terbuka: {feature} ***")

    def _statistics(self, user):
        stats, _ = self._get_stats(user)
        clear()
        header("MY STATISTICS")
        print(f"\nUsername          : {user.username}")
        print(f"Total Study Time  : {format_duration(stats.get_total_minutes())}")
        print(f"Total Sessions    : {stats.get_total_sessions()}")
        print(f"Mata pelajaran    : {', '.join(user.subjects)}")
        by_subject = stats.get_minutes_by_subject()
        if by_subject:
            print("\nDurasi per mata pelajaran:")
            for subject, minutes in by_subject.items():
                print(f"  - {subject}: {format_duration(minutes)}")
        print("\nRiwayat belajar:")
        line()
        print("No.  Subject       Duration       Status")
        line()
        history = stats.get_session_history()
        if not history:
            print("(belum ada riwayat belajar)")
        number = 0
        for record in history:
            number += 1
            print(f"{(str(number) + '.').ljust(5)}{record.subject[:13].ljust(14)}"
                  f"{(str(record.get_duration()) + ' menit').ljust(15)}{record.status}")
        line()
        print("\n[0] Kembali ke Dashboard")
        while ask("") != "0":
            pass

    def _learning_features(self, user):
        while True:
            stats, unlock = self._get_stats(user)
            clear()
            header("LEARNING FEATURES")
            print(f"\nTotal waktu belajar: {format_duration(stats.get_total_minutes())}\n")
            number = 0
            for feature in UNLOCK_THRESHOLDS:
                number += 1
                status = "UNLOCKED" if unlock.check_unlock(feature) else "LOCKED"
                print(f"[{number}] {feature}")
                print(f"    Status: {status}")
                if status == "LOCKED":
                    print(f"    Unlock at: {unlock.get_threshold(feature) // 60} hours")
                    print(f"    Kurang   : {format_duration(unlock.get_missing_minutes(feature))} lagi")
                print()
            print("[0] Kembali ke Dashboard")
            choice = ask("\nPilih menu: ")
            if choice == "0":
                return
            if choice in ("1", "2"):
                feature = list(UNLOCK_THRESHOLDS)[int(choice) - 1]
                if not unlock.check_unlock(feature):
                    print(f"\n{feature} masih terkunci. Belajar "
                          f"{format_duration(unlock.get_missing_minutes(feature))} lagi untuk membukanya.")
                    pause("[Enter] Kembali")
                elif feature == "Flashcard":
                    self._flashcard_menu(user)
                else:
                    self._quiz_menu(user)

    def _load_cards(self, user):
        return [Flashcard.from_dict(d) for d in self.__dm.load_flashcards()
                if d["user_id"] == user.user_id]

    def _flashcard_menu(self, user):
        while True:
            clear()
            header("FLASHCARD")
            print("\n  [1] Belajar Flashcard")
            print("  [2] Buat Kartu Baru")
            print("  [3] Daftar Kartu")
            print("  [0] Kembali")
            choice = ask("\nPilih menu: ")
            if choice == "0":
                return
            if choice == "1":
                self._study_flashcards(user)
            elif choice == "2":
                self._create_flashcard(user)
            elif choice == "3":
                self._list_flashcards(user)

    def _create_flashcard(self, user):
        clear()
        header("BUAT KARTU BARU")
        subject = self._pick_subject(user)
        if subject is None:
            return
        question = ask("\nPertanyaan : ")
        answer = ask("Jawaban    : ")
        if not question or not answer:
            print("\nPertanyaan dan jawaban tidak boleh kosong.")
            pause()
            return
        cards = self.__dm.load_flashcards()
        card = Flashcard(max([c["card_id"] for c in cards], default=0) + 1,
                         user.user_id, subject, question, answer)
        cards.append(card.to_dict())
        self.__dm.save_flashcards(cards)
        print("\nKartu berhasil dibuat!")
        pause()

    def _list_flashcards(self, user):
        clear()
        header("DAFTAR KARTU")
        cards = self._load_cards(user)
        print()
        if not cards:
            print("Belum ada kartu. Buat kartu baru terlebih dahulu.")
        for card in cards:
            d = card.to_dict()
            status = "Dikuasai" if card.mastered else "Belum"
            print(f"[{d['card_id']}] {d['subject']} | {d['question']} -> {d['answer']}  ({status})")
        pause()

    def _study_flashcards(self, user):
        clear()
        header("BELAJAR FLASHCARD")
        cards = self._load_cards(user)
        subjects_with_cards = {c.get_subject() for c in cards}
        if not subjects_with_cards:
            print("\nBelum ada kartu. Buat kartu baru terlebih dahulu.")
            pause()
            return
        subject = self._pick_subject(user, allowed=subjects_with_cards)
        if subject is None:
            return
        deck = sorted([c for c in cards if c.get_subject() == subject], key=lambda c: c.mastered)
        results = {}
        number = 0
        for card in deck:
            number += 1
            clear()
            header(f"KARTU {number}/{len(deck)}")
            print(f"\n  Mata pelajaran : {subject}\n")
            results[card.activity_id] = card.start_activity()
        all_cards = self.__dm.load_flashcards()
        for d in all_cards:
            if d["user_id"] == user.user_id and d["card_id"] in results:
                d["mastered"] = results[d["card_id"]]
        self.__dm.save_flashcards(all_cards)
        mastered = sum(results.values())
        print(f"\nSelesai! Dikuasai: {mastered}/{len(deck)} kartu.")
        pause()

    def _quiz_menu(self, user):
        while True:
            clear()
            header("QUIZ")
            print("\n  [1] Mulai Quiz")
            print("  [2] Riwayat Quiz")
            print("  [0] Kembali")
            choice = ask("\nPilih menu: ")
            if choice == "0":
                return
            if choice == "1":
                self._start_quiz(user)
            elif choice == "2":
                self._quiz_history(user)

    def _start_quiz(self, user):

        available = set(user.subjects)

        subject = self._pick_subject(
            user,
            allowed=available
        )

        if subject is None:
            return

        results = [
            r for r in self.__dm.load_quiz_results()
            if r["user_id"] == user.user_id
        ]

        scores = [r["percent"] for r in results]

        stats, unlock = self._get_stats(user)

        progress = ProgressManager(
            stats.get_total_minutes(),
            scores
        )

        difficulty = progress.get_next_difficulty()

        api_questions = self.__question_api.get_questions(
            subject,
            amount=10,
            difficulty=difficulty
        )


        try:
            bank = self.__question_api.get_questions(
                subject,
                amount=10,
                difficulty=difficulty
            )

            if not bank:
                print("Soal belum tersedia dari API.")
                pause()
                return

        except Exception as error:
            print(f"Gagal mengambil soal dari API: {error}")
            pause()
            return


            bank = [
                q for q in bank
                if q["subject"].casefold() == subject.casefold()
            ]

        questions = [
            ContentQuestion.from_dict(d)
            for d in bank
            if d.get("options")
        ]

        if not questions:
            print("Belum tersedia soal untuk mata pelajaran ini.")
            pause()
            return

        random.shuffle(questions)

        quiz = Quiz(
            int(time.time()),
            subject,
            questions[:5]
        )

        result = quiz.start_quiz()

        results = self.__dm.load_quiz_results()

        results.append({
            "user_id": user.user_id,
            "subject": subject,
            "score": result["score"],
            "total": result["total"],
            "percent": result["percent"],
            "difficulty": difficulty,
            "date": now_str()
        })

        self.__dm.save_quiz_results(results)

        print("\nHasil quiz berhasil disimpan.")

        pause()

    def _quiz_history(self, user):
        clear()
        header("RIWAYAT QUIZ")
        results = [r for r in self.__dm.load_quiz_results() if r["user_id"] == user.user_id]
        print()
        if not results:
            print("Belum ada riwayat quiz.")
        number = 0
        for r in results:
            number += 1
            print(f"{number}. {r['date']} | {r['subject']} | {r['score']}/{r['total']} ({r['percent']}%)")
        pause()

    def _community_menu(self, user):
        while True:
            clear()
            header("COMMUNITY")
            print("\n  [1] Community Q&A")
            print("  [2] Community Notes")
            print("  [0] Kembali ke Dashboard")
            choice = ask("\nPilih menu: ")
            if choice == "0":
                return
            if choice == "1":
                self._community_qa(user)
            elif choice == "2":
                self._community_notes(user)

    def _community_qa(self, user):
        while True:
            clear()
            header("COMMUNITY Q&A")
            questions = self.__community.view_questions()
            print()
            if not questions:
                print("Belum ada pertanyaan.")
            for q in questions:
                print(f"{q.get_post_info()}  [{q.answer_count} jawaban]")
            print("\n  [1] Buka pertanyaan")
            print("  [2] Ajukan pertanyaan")
            print("  [0] Kembali")
            choice = ask("\nPilih menu: ")
            if choice == "0":
                return
            if choice == "1":
                post_id = ask("Masukkan nomor pertanyaan: ")
                question = self.__community.get_question(int(post_id)) if post_id.isdigit() else None
                if question is None:
                    print("Pertanyaan tidak ditemukan.")
                    pause()
                    continue
                clear()
                question.display_post()
                print()
                line()
                answer = read_multiline("Tulis jawabanmu (kosongkan untuk kembali)")
                if answer:
                    self.__community.answer_question(question.post_id, user, answer)
                    print("\nJawaban berhasil dikirim!")
                    pause()
            elif choice == "2":
                title = ask("\nJudul pertanyaan : ")
                subject = ask("Mata pelajaran   : ")
                if not title or not subject:
                    print("\nJudul dan mata pelajaran wajib diisi.")
                    pause()
                    continue
                content = read_multiline("Isi pertanyaan")
                if not content:
                    print("\nIsi pertanyaan tidak boleh kosong.")
                    pause()
                    continue
                self.__community.ask_question(user, title, subject, content)
                print("\nPertanyaan berhasil diajukan!")
                pause()

    def _community_notes(self, user):
        while True:
            clear()
            header("COMMUNITY NOTES")
            notes = self.__community.view_shared_notes()
            print()
            if not notes:
                print("Belum ada catatan yang dibagikan.")
            for n in notes:
                print(n.get_post_info())
            print("\n  [1] Buka catatan")
            print("  [2] Bagikan catatan")
            print("  [0] Kembali")
            choice = ask("\nPilih menu: ")
            if choice == "0":
                return
            if choice == "1":
                post_id = ask("Masukkan nomor catatan: ")
                note = self.__community.get_shared_note(int(post_id)) if post_id.isdigit() else None
                if note is None:
                    print("Catatan tidak ditemukan.")
                else:
                    clear()
                    note.display_post()
                pause()
            elif choice == "2":
                title = ask("\nJudul catatan   : ")
                subject = ask("Mata pelajaran  : ")
                if not title or not subject:
                    print("\nJudul dan mata pelajaran wajib diisi.")
                    pause()
                    continue
                content = read_multiline("Isi catatan")
                if not content:
                    print("\nIsi catatan tidak boleh kosong.")
                    pause()
                    continue
                image = ask("Path gambar (opsional, Enter untuk lewati): ")
                if image and not os.path.isfile(image):
                    print("File gambar tidak ditemukan, catatan dibagikan tanpa gambar.")
                    image = ""
                self.__community.share_note(user, title, subject, content, image)
                print("\nCatatan berhasil dibagikan!")
                pause()

def main():
    MagerLessApp().run()
