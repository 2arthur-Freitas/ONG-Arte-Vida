import sys
import tkinter as tk
import sqlite3
import os
from app.login import LoginWindow

from database.db_functions import get_persistent_db_path


def resource_path(relative):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.abspath("."), relative)


CREATE_TABLE_FILE_SRC = resource_path("database/create_tables.sql")

DB_FILE_PERSISTENT = get_persistent_db_path(app_name="ArteVidaAlimentacao", author="UNESPAR")


def init_db():
    db_path = DB_FILE_PERSISTENT
    is_new_db = False

    if not os.path.exists(db_path):
        is_new_db = True

        try:
            sqlite3.connect(db_path).close()
            print("Criado DB vazio no local persistente.")
        except Exception as e:
            print(f"Erro Fatal: Não foi possível criar o arquivo DB em {db_path}: {e}")
            sys.exit(1)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        with open(CREATE_TABLE_FILE_SRC, 'r') as sql_file:
            sql_script = sql_file.read()

        cursor.executescript(sql_script)
        conn.commit()
        if is_new_db:
            print("Estrutura do DB garantida (script SQL executado).")

    except FileNotFoundError:
        print(f"Erro: Arquivo SQL {CREATE_TABLE_FILE_SRC} não encontrado no pacote PyInstaller.")
        raise
    except sqlite3.Error as e:
        print(f"Erro ao executar o script SQL no DB persistente: {e}")
        raise
    finally:
        conn.close()

    print(f"Conectando/verificando banco de dados: {db_path}")


if __name__ == "__main__":
    init_db()

    root = tk.Tk()
    root.withdraw()
    login = LoginWindow()
    root.mainloop()