
class ProgressManager:

    def __init__(self, study_minutes=0, quiz_scores=None):
        self.study_minutes = study_minutes
        self.quiz_scores = quiz_scores or []

    def get_level(self):

        if self.study_minutes >= 360:
            return "Expert"

        elif self.study_minutes >= 180:
            return "Advanced"

        elif self.study_minutes >= 60:
            return "Intermediate"

        return "Beginner"

    def get_average_score(self):

        if not self.quiz_scores:
            return 0

        total = sum(self.quiz_scores)

        return round(total / len(self.quiz_scores), 2)

    def get_next_difficulty(self):

        average = self.get_average_score()

        if average >= 85:
            return "hard"

        elif average >= 65:
            return "medium"

        return "easy"

    def get_progress_percentage(self):

        levels = {
            "Beginner": (0, 60),
            "Intermediate": (60, 180),
            "Advanced": (180, 360),
            "Expert": (360, 360)
        }

        level = self.get_level()

        start, target = levels[level]

        if level == "Expert":
            return 100

        progress = (
            (self.study_minutes - start) /
            (target - start)
        ) * 100

        return min(100, round(progress))

    def get_summary(self):

        return {
            "level": self.get_level(),
            "average_score": self.get_average_score(),
            "difficulty": self.get_next_difficulty(),
            "progress": self.get_progress_percentage()
        }

    def get_mastery_level(self):
        average = self.get_average_score()

        if average >= 90:
            return "Expert"
        elif average >= 80:
            return "Advanced"
        elif average >= 65:
            return "Intermediate"

        return "Beginner"