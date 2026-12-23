
class CRUDManager:

    def __init__(self, data_manager):
        self.data_manager = data_manager

    def read(self, data_type):

        if data_type == "users":
            return self.data_manager.load_users()

        elif data_type == "flashcards":
            return self.data_manager.load_flashcards()

        elif data_type == "sessions":
            return self.data_manager.load_sessions()

        elif data_type == "notes":
            return self.data_manager.load_notes()

        return []

    def create(self, data_type, data):

        records = self.read(data_type)

        records.append(data)

        self._save(data_type, records)

    def update(self, data_type, record_id, new_data):

        records = self.read(data_type)

        id_field = self._get_id_field(data_type)

        for record in records:

            if record.get(id_field) == record_id:

                record.update(new_data)

                self._save(data_type, records)

                return True

        return False

    def delete(self, data_type, record_id):

        records = self.read(data_type)

        id_field = self._get_id_field(data_type)

        updated_records = [
            record for record in records
            if record.get(id_field) != record_id
        ]

        if len(updated_records) == len(records):
            return False

        self._save(data_type, updated_records)

        return True

    def _get_id_field(self, data_type):

        fields = {
            "users": "user_id",
            "flashcards": "card_id",
            "sessions": "session_id",
            "notes": "note_id"
        }

        return fields[data_type]

    def _save(self, data_type, records):

        if data_type == "users":
            self.data_manager.save_users(records)

        elif data_type == "flashcards":
            self.data_manager.save_flashcards(records)

        elif data_type == "sessions":
            self.data_manager.save_sessions(records)

        elif data_type == "notes":
            self.data_manager.save_notes(records)