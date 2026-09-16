"""Crea o resetea la contraseña de un usuario de la app.

Uso:
    python create_user.py <usuario> <password>

Si el usuario ya existe, se le cambia la contraseña. Si no existe, se crea.
Usa la misma base de datos que el backend (MANIFIESTOS_DB_PATH si está
definida, o backend/data/manifiestos.db por defecto).
"""
import sys

import auth
import db


def main():
    if len(sys.argv) != 3:
        print("Uso: python create_user.py <usuario> <password>")
        sys.exit(1)

    username, password = sys.argv[1], sys.argv[2]
    db.init_db()
    db.create_user(username, auth.hash_password(password))
    print(f"Usuario '{username}' listo.")


if __name__ == "__main__":
    main()
