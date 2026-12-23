import time


class FocusValidation:

    def __init__(self, checkpoint_minutes=15):
        self.checkpoint_seconds = max(1, int(checkpoint_minutes * 60))
        self.last_checkpoint = time.monotonic()
        self.validated_seconds = 0
        self.pending_checkpoint = False
        self.checkpoint_count = 0
        self._running = True
        self._last_resume = self.last_checkpoint
        self._unvalidated_seconds = 0

    def check_checkpoint(self):

        if not self._running or self.pending_checkpoint:
            return False

        now = time.monotonic()
        elapsed = self._unvalidated_seconds + (now - self._last_resume)

        if elapsed >= self.checkpoint_seconds:
            self.pending_checkpoint = True
            return True

        return False

    def submit_checkpoint(self, reflection):

        if not isinstance(reflection, str) or len(reflection.strip()) < 10:
            return False

        now = time.monotonic()
        elapsed = self._unvalidated_seconds
        if self._running:
            elapsed += max(0, now - self._last_resume)

                                                                    
                                                                    
        self.validated_seconds += int(elapsed)
        self._unvalidated_seconds = 0
        self.last_checkpoint = now
        self._last_resume = now
        self.pending_checkpoint = False
        self.checkpoint_count += 1

        return True

    def pause_validation(self):

        if self._running:
            now = time.monotonic()
            self._unvalidated_seconds += max(0, now - self._last_resume)
            self._running = False

    def resume_validation(self):

        if not self._running:
            self._last_resume = time.monotonic()
            self._running = True

    def get_validated_minutes(self):

        return self.validated_seconds // 60

    def get_checkpoint_count(self):

        return self.checkpoint_count

    def get_validated_seconds(self):
        return self.validated_seconds

    def has_pending_checkpoint(self):
        return self.pending_checkpoint

    def get_unvalidated_seconds(self):
        if not self._running:
            return self._unvalidated_seconds

        return int(
            self._unvalidated_seconds
            + time.monotonic() - self._last_resume
        )
