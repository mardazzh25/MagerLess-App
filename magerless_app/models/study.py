import string
import time
from ..config import MUSIC_TRACKS, UNLOCK_THRESHOLDS
from ..utils import now_str

class ContentQuestion:
    def __init__(self, question_id, subject, question_text, correct_answer=None, options=None):
        self.__question_id = question_id
        self.__subject = subject
        self.__question_text = question_text
        self.__correct_answer = correct_answer
        self.__options = list(options) if options else []

    @property
    def subject(self):
        return self.__subject

    @property
    def options(self):
        return list(self.__options)

    @property
    def correct_answer(self):
        return self.__correct_answer

    def get_question(self):
        return self.__question_text

    def check_answer(self, answer):
        answer = answer.strip()
        if self.__correct_answer is None:
            return len(answer) >= 10
        if len(answer) == 1 and self.__options and answer.upper() in string.ascii_uppercase:
            index = ord(answer.upper()) - 65
            if index < len(self.__options):
                answer = self.__options[index]
        return answer.casefold() == self.__correct_answer.casefold()

    @classmethod
    def from_dict(cls, d):
        return cls(d["question_id"], d["subject"], d["question_text"], d.get("correct_answer"), d.get("options", []))

class QuickNote:
    def __init__(self, note_id, user_id, session_id, content="", created_at=None):
        self.__note_id = note_id
        self.__user_id = user_id
        self.__session_id = session_id
        self.__content = content
        self.__created_at = created_at or now_str()

    def create_note(self, content):
        self.__content = content.strip()
        self.__created_at = now_str()

    def edit_note(self, content):
        self.__content = content.strip()

    def get_note(self):
        return self.__content

    def to_dict(self):
        return {"note_id": self.__note_id, "user_id": self.__user_id, "session_id": self.__session_id, "content": self.__content, "created_at": self.__created_at}

class FocusMusic:
    def __init__(self):
        self.__music_enabled = False
        self.__selected_track = MUSIC_TRACKS[0]

    def enable_music(self):
        self.__music_enabled = True

    def disable_music(self):
        self.__music_enabled = False

    def select_track(self, track):
        self.__selected_track = track

    def is_enabled(self):
        return self.__music_enabled

    def get_music_status(self):
        return f"ON ({self.__selected_track})" if self.__music_enabled else "OFF"

class FocusSession:
    def __init__(self, session_id, user_id, subject, planned_minutes, music, time_scale=1.0,validation=None):
        self.__session_id = session_id
        self.__user_id = user_id
        self.__subject = subject
        self.__planned_minutes = planned_minutes
        self.__music = music
        self.__time_scale = time_scale
        self.__start_time = None
        self.__end_time = None
        self.__t0 = None
        self.__frozen_seconds = None
        self.__status = "Waiting"
        self.__distraction_attempts = 0
        self.__elapsed_before_pause = 0.0
        self.__paused = False
        self.validation = validation

    @property
    def session_id(self):
        return self.__session_id

    @property
    def user_id(self):
        return self.__user_id

    @property
    def subject(self):
        return self.__subject

    @property
    def planned_minutes(self):
        return self.__planned_minutes

    @property
    def music(self):
        return self.__music

    @property
    def start_time(self):
        return self.__start_time

    @property
    def end_time(self):
        return self.__end_time

    @property
    def status(self):
        return self.__status

    @property
    def distraction_attempts(self):
        return self.__distraction_attempts

    def start_session(self):
        self.__start_time = now_str()
        self.__t0 = time.monotonic()
        self.__status = "Active"

    def get_elapsed_time(self):
        if self.__frozen_seconds is not None:
            return self.__frozen_seconds

        elapsed = self.__elapsed_before_pause
        if self.__status == "Active" and not self.__paused and self.__t0 is not None:
            elapsed += (time.monotonic() - self.__t0) * self.__time_scale

        return min(int(elapsed), self.__planned_minutes * 60)

    def pause_session(self):
        if self.__status == "Active" and not self.__paused:
            if self.__t0 is not None:
                self.__elapsed_before_pause += (
                    time.monotonic() - self.__t0
                ) * self.__time_scale
            self.__paused = True
            self.__t0 = None

    def resume_session(self):
        if self.__status == "Active" and self.__paused:
            self.__t0 = time.monotonic()
            self.__paused = False

    def get_remaining_time(self):
        return self.__planned_minutes * 60 - self.get_elapsed_time()

    def is_time_up(self):
        return self.__status == "Active" and self.get_remaining_time() <= 0

    def simulate_exit(self):
        self.__distraction_attempts += 1

    def finish_early(self):
        self.__frozen_seconds = self.get_elapsed_time()
        self.__end_time = now_str()
        self.__status = "Early Finish"

    def auto_finish(self):
        self.__frozen_seconds = self.__planned_minutes * 60
        self.__end_time = now_str()
        self.__status = "Completed"

    def get_actual_minutes(self):
        return self.get_elapsed_time() // 60

    def get_validated_minutes(self):
        return self.validation.get_validated_minutes()

class StudySessionRecord:
    def __init__(self, session_id, user_id, subject, planned_minutes, actual_minutes,
                 start_time, end_time, status):
        self.__session_id = session_id
        self.__user_id = user_id
        self.__subject = subject
        self.__planned_minutes = planned_minutes
        self.__actual_minutes = actual_minutes
        self.__start_time = start_time
        self.__end_time = end_time
        self.__status = status

    @property
    def user_id(self):
        return self.__user_id

    @property
    def subject(self):
        return self.__subject

    @property
    def status(self):
        return self.__status

    def get_duration(self):
        return self.__actual_minutes

    def get_record_summary(self):
        return f"{self.__subject:<13} {self.__actual_minutes} menit  {self.__status}"

    def to_dict(self):
        return {"session_id": self.__session_id, "user_id": self.__user_id, "subject": self.__subject, "planned_minutes": self.__planned_minutes, "actual_minutes": self.__actual_minutes, "start_time": self.__start_time,
                "end_time": self.__end_time, "status": self.__status}

    @classmethod
    def from_dict(cls, d):
        return cls(d["session_id"], d["user_id"], d["subject"], d["planned_minutes"], d["actual_minutes"], d["start_time"], d["end_time"], d["status"])

class StudyStatistics:
    def __init__(self, user_id, session_records=None):
        self.__user_id = user_id
        self.__session_records = list(session_records) if session_records else []

    def add_session_record(self, record):
        self.__session_records.append(record)

    def get_total_minutes(self):
        return sum(r.get_duration() for r in self.__session_records)

    def get_total_hours(self):
        return self.get_total_minutes() / 60

    def get_total_sessions(self):
        return len(self.__session_records)

    def get_session_history(self):
        return list(self.__session_records)

    def get_minutes_by_subject(self):
        totals = {}
        for record in self.__session_records:
            totals[record.subject] = totals.get(record.subject, 0) + record.get_duration()
        return totals

class FeatureUnlock:
    def __init__(self, thresholds=None):
        self.__unlock_thresholds = dict(thresholds or UNLOCK_THRESHOLDS)
        self.__total_study_minutes = 0

    def refresh(self, statistics):
        self.__total_study_minutes = statistics.get_total_minutes()

    def check_unlock(self, feature):
        return self.__total_study_minutes >= self.__unlock_thresholds[feature]

    def get_threshold(self, feature):
        return self.__unlock_thresholds[feature]

    def get_missing_minutes(self, feature):
        return max(0, self.__unlock_thresholds[feature] - self.__total_study_minutes)

    def get_unlocked_features(self):
        return [f for f in self.__unlock_thresholds if self.check_unlock(f)]

    def get_locked_features(self):
        return [f for f in self.__unlock_thresholds if not self.check_unlock(f)]
