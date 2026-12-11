import hashlib
import hmac
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path


DATABASE_PATH = Path("banco_de_dados.db")
PBKDF2_ITERATIONS = 600_000
_MIN_PBKDF2_ITERATIONS = 100_000
_MAX_PBKDF2_ITERATIONS = 1_000_000
_SALT_LENGTH = 16
_MAX_PASSWORD_BYTES = 1024


def _senha_valida(senha):
    if not isinstance(senha, str) or not senha:
        return False
    try:
        return len(senha.encode("utf-8")) <= _MAX_PASSWORD_BYTES
    except UnicodeEncodeError:
        return False


def gerar_hash_senha(senha):
    """Gera hash PBKDF2-SHA256 com salt aleatório; use ao cadastrar senha."""
    if not _senha_valida(senha):
        raise ValueError("A senha deve ser texto válido e ter até 1024 bytes.")

    salt = secrets.token_bytes(_SALT_LENGTH)
    digest = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verificar_senha(senha, senha_hash):
    """Valida um hash PBKDF2 armazenado no formato gerado acima."""
    if not _senha_valida(senha) or not isinstance(senha_hash, str):
        return False

    partes = senha_hash.split("$")
    if len(partes) != 4 or partes[0] != "pbkdf2_sha256":
        return False

    try:
        iteracoes = int(partes[1])
        salt = bytes.fromhex(partes[2])
        digest_armazenado = bytes.fromhex(partes[3])
    except (TypeError, ValueError):
        return False

    if not _MIN_PBKDF2_ITERATIONS <= iteracoes <= _MAX_PBKDF2_ITERATIONS:
        return False
    if len(salt) != _SALT_LENGTH or len(digest_armazenado) != 32:
        return False

    digest_calculado = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt, iteracoes
    )
    return hmac.compare_digest(digest_calculado, digest_armazenado)


def fazer_login(usuario, senha):
    if not isinstance(usuario, str) or not 1 <= len(usuario) <= 255:
        return "Acesso Negado."
    if not _senha_valida(senha):
        return "Acesso Negado."

    query = """
        SELECT password_hash
        FROM usuarios
        WHERE username = ?
        LIMIT 1
    """

    with closing(sqlite3.connect(DATABASE_PATH)) as conexao:
        resultado = conexao.execute(query, (usuario,)).fetchone()

    if resultado and verificar_senha(senha, resultado[0]):
        return "Acesso Permitido!"
    return "Acesso Negado."

