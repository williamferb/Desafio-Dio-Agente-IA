import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from agent import app


class LoginSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test.db"
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute(
                "CREATE TABLE usuarios "
                "(username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL)"
            )
            connection.commit()
        self.database_patch = patch.object(app, "DATABASE_PATH", self.database_path)
        self.database_patch.start()
        self.iterations_patch = patch.object(app, "PBKDF2_ITERATIONS", 100_000)
        self.iterations_patch.start()

    def tearDown(self):
        self.iterations_patch.stop()
        self.database_patch.stop()
        self.temp_dir.cleanup()

    def _add_user(self, username, password):
        password_hash = app.gerar_hash_senha(password)
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute(
                "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
            connection.commit()

    def test_login_accepts_password_hash_and_rejects_wrong_password(self):
        self._add_user("ana", "Senha-forte-123")

        self.assertEqual(app.fazer_login("ana", "Senha-forte-123"), "Acesso Permitido!")
        self.assertEqual(app.fazer_login("ana", "errada"), "Acesso Negado.")

    def test_login_does_not_interpret_username_as_sql(self):
        self._add_user("ana", "Senha-forte-123")

        self.assertEqual(
            app.fazer_login("' OR 1=1 --", "qualquer"),
            "Acesso Negado.",
        )

    def test_password_hash_uses_unique_salt_and_rejects_plaintext(self):
        first_hash = app.gerar_hash_senha("Senha-forte-123")
        second_hash = app.gerar_hash_senha("Senha-forte-123")

        self.assertNotEqual(first_hash, second_hash)
        self.assertTrue(app.verificar_senha("Senha-forte-123", first_hash))
        self.assertFalse(app.verificar_senha("outra", first_hash))
        self.assertFalse(app.verificar_senha("Senha-forte-123", "Senha-forte-123"))


if __name__ == "__main__":
    unittest.main()
