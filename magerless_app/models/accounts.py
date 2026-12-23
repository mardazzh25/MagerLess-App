import hashlib
import hmac
import secrets

class User:
    def __init__(self, user_id, username, password, education_level="", subjects=None):
        self.__user_id = user_id
        self.__username = username
        self.__password = password
        self.__education_level = education_level
        self.__subjects = list(subjects) if subjects else []

    def verify_password(self, password):
        stored = str(self.__password)
        if stored.startswith("pbkdf2_sha256$"):
            try:
                _, iterations, salt, expected = stored.split("$", 3)
                actual = hashlib.pbkdf2_hmac(
                    "sha256", password.encode("utf-8"),
                    bytes.fromhex(salt), int(iterations)
                ).hex()
                return hmac.compare_digest(actual, expected)
            except (ValueError, TypeError):
                return False
        return hmac.compare_digest(password, stored)

    @staticmethod
    def hash_password(password):
        iterations = 240000
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"

    @property
    def user_id(self):
        return self.__user_id

    @property
    def username(self):
        return self.__username

    @property
    def subjects(self):
        return list(self.__subjects)

    def set_profile(self, education_level, subjects):
        self.__education_level = education_level
        self.__subjects = []
        for subject in subjects:
            self.add_subject(subject)

    def add_subject(self, subject):
        subject = subject.strip()
        if not subject or subject.casefold() in (s.casefold() for s in self.__subjects):
            return False
        self.__subjects.append(subject)
        return True

    def get_profile(self):
        return {"username": self.__username, "education_level": self.__education_level,
                "subjects": self.subjects}

    def to_dict(self):
        return {"user_id": self.__user_id, "username": self.__username,
                "password": self.__password,
                "education_level": self.__education_level, "subjects": self.__subjects}

    @classmethod
    def from_dict(cls, d):
        return cls(d["user_id"], d["username"], d["password"],
                   d.get("education_level", ""), d.get("subjects", []))

class AccountManager:
    def __init__(self, data_manager):
        self.__dm = data_manager
        self.__users = [User.from_dict(d) for d in self.__dm.load_users()]
        self.__current_user = None

    @property
    def current_user(self):
        return self.__current_user

    def find_user(self, username):
        for user in self.__users:
            if user.username.casefold() == username.casefold():
                return user
        return None

    def register(self, username, password):
        if not (3 <= len(username) <= 20) or not username.replace("_", "").isalnum():
            raise ValueError("Username harus 3-20 karakter (huruf, angka, atau underscore).")
        if len(password) < 6:
            raise ValueError("Password minimal 6 karakter.")
        if self.find_user(username):
            raise ValueError("Username sudah digunakan.")
        user_id = max([u.user_id for u in self.__users], default=0) + 1
        user = User(user_id, username, User.hash_password(password))
        self.__users.append(user)
        self.save()
        return user

    def login(self, username, password):
        user = self.find_user(username)
        if user and user.verify_password(password):
            if not str(user.to_dict().get("password", "")).startswith("pbkdf2_sha256$"):
                user._User__password = User.hash_password(password)
                self.save()
            self.__current_user = user
            return user
        return None

    def logout(self):
        self.__current_user = None

    def save(self):
        self.__dm.save_users([u.to_dict() for u in self.__users])

    def update_profile(self, education_level, subjects):
        if not self.__current_user:
            raise ValueError("Pengguna belum login.")

        self.__current_user.set_profile(education_level, subjects)
        self.save()