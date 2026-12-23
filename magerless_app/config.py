import os
WIDTH = 50
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_DIR, "magerless_data")
TIME_SCALE = 1.0

UNLOCK_THRESHOLDS = {
    "Flashcard": 0,
    "Quiz": 60,
}

LEVEL_THRESHOLDS = {
    "Beginner": 0,
    "Intermediate": 60,
    "Advanced": 180,
    "Expert": 360
}
EDUCATION_LEVELS = {"1": "SMP", "2": "SMA / SMK", "3": "Perguruan Tinggi", "4": "Lainnya"}
MUSIC_TRACKS = ["Lo-fi Beats", "Rain Sounds", "Classical Piano", "White Noise"]
