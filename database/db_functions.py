import sqlite3
from datetime import datetime, timedelta
import os
from appdirs import user_data_dir


def get_persistent_db_path(app_name="ArteVidaAlimentacao", author="UNESPAR"):
    data_dir = user_data_dir(app_name, author)
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "food_stock.db")


DB_FILE = get_persistent_db_path(app_name="ArteVidaAlimentacao", author="UNESPAR")

def get_db_connection():

    print(f"\n--- DEBUG DB_CONNECT: Tentando conectar a: {DB_FILE} ---")

    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def get_menus():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT ID, Data, Descricao FROM CARDAPIO")
    rows = cursor.fetchall()
    conn.close()
    menus = []
    for row in rows:
        data = datetime.strptime(row['Data'], '%Y-%m-%d').strftime('%d/%m/%Y') if row['Data'] else '-'
        menus.append({
            'ID': row['ID'],
            'Data': data,
            'Descricao': row['Descricao'] or '-'
        })
    return menus

def delete_menu(menu_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM ALIMENTO_CARDAPIO WHERE ID_Cardapio = ?", (menu_id,))
        cursor.execute("DELETE FROM CARDAPIO WHERE ID = ?", (menu_id,))
        if cursor.rowcount == 0:
            conn.close()
            return False
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        return False
    finally:
        conn.close()


def add_category(nome):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO CATEGORIA (Nome) VALUES (?)", (nome,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    except sqlite3.Error:
        return False
    finally:
        conn.close()

def get_foods():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT ID, Nome FROM ALIMENTO")
    foods = cursor.fetchall()
    conn.close()
    return [(food['ID'], food['Nome']) for food in foods]

def get_categories():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Nome FROM CATEGORIA")
    categories = cursor.fetchall()
    conn.close()
    return [cat['Nome'] for cat in categories]

def get_menu_items_for_stock_out(menu_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT ID_Alimento, Quantidade 
            FROM ALIMENTO_CARDAPIO 
            WHERE ID_Cardapio = ?
        """, (menu_id,))
        items = cursor.fetchall()
        return items
    except Exception as e:
        print(f"Erro ao buscar itens do cardápio para baixa: {e}")
        return []
    finally:
        conn.close()

def add_nutritional_table(nut_data):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO TABELA_NUTRICIONAL (
            Valor_energetico_kcal, Carboidratos_g, Acucares_totais_g,
            Acucares_adicionados_g, Proteinas_g, Gorduras_totais_g,
            Gorduras_saturadas_g, Gorduras_trans_g, Fibras_alimentares_g,
            Sodio_mg, Calcio_mg
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, nut_data)
    id_nut = cursor.lastrowid
    conn.commit()
    conn.close()
    return id_nut

def add_food(nome, id_nut, categories):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO ALIMENTO (Nome, ID_Tabela_Nutricional) VALUES (?, ?)", (nome, id_nut))
    food_id = cursor.lastrowid
    for cat in categories:
        cursor.execute("INSERT INTO ALIMENTO_CATEGORIA (ID_Alimento, Nome_Categoria) VALUES (?, ?)", (food_id, cat))
    conn.commit()
    conn.close()
    return food_id

def add_stock_unit(food_id, marca, valor, unidade, validade, entrada):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO UNIDADE_DE_CONTAGEM (
            Marca, Valor, Unidade_de_medida, Data_de_validade, Data_de_entrada, ID_Alimento
        ) VALUES (?, ?, ?, ?, ?, ?)
    """, (marca, valor, unidade, validade, entrada, food_id))
    conn.commit()
    conn.close()

def get_all_stock():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT uc.ID, a.Nome, uc.Marca, uc.Valor, uc.Unidade_de_medida,
               uc.Data_de_validade, uc.Data_de_entrada, uc.Data_de_saida, uc.Saiu, uc.ID_Alimento
        FROM UNIDADE_DE_CONTAGEM uc
        JOIN ALIMENTO a ON uc.ID_Alimento = a.ID
    """)
    stock = cursor.fetchall()
    conn.close()
    return stock

def update_stock_unit(unit_id, marca, valor, unidade, validade):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE UNIDADE_DE_CONTAGEM SET
            Marca = ?, Valor = ?, Unidade_de_medida = ?, Data_de_validade = ?
        WHERE ID = ?
    """, (marca, valor, unidade, validade, unit_id))
    conn.commit()
    conn.close()

def update_category(old_nome, new_nome):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM CATEGORIA WHERE Nome = ?", (new_nome,))
        if cursor.fetchone()[0] > 0:
            return False

        cursor.execute("""
                       UPDATE ALIMENTO_CATEGORIA
                       SET Nome_Categoria = ?
                       WHERE Nome_Categoria = ?
                       """, (new_nome, old_nome))

        cursor.execute("UPDATE CATEGORIA SET Nome = ? WHERE Nome = ?", (new_nome, old_nome))

        if cursor.rowcount == 0 and cursor.rowcount == 0:
             return False

        conn.commit()
        return True

    except Exception as e:
        print(f"Erro ao atualizar categoria de '{old_nome}' para '{new_nome}': {e}")
        conn.rollback()
        return False

    finally:
        conn.close()

def delete_stock_unit(unit_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    today = datetime.now().strftime('%Y-%m-%d')
    try:
        cursor.execute("""
            UPDATE UNIDADE_DE_CONTAGEM
            SET Saiu = 1, Data_de_saida = ?
            WHERE ID = ?
        """, (today, unit_id))
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        return False
    finally:
        conn.close()

def get_stock_history():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID, Marca, Valor, Unidade_de_medida, Data_de_validade,
               Data_de_entrada, Data_de_saida, Saiu, ID_Alimento
        FROM UNIDADE_DE_CONTAGEM
    """)
    history = cursor.fetchall()
    conn.close()
    return history

def food_exists(food_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM ALIMENTO WHERE ID = ?", (food_id,))
    exists = cursor.fetchone()[0] > 0
    conn.close()
    return exists


def get_available_stock(food_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
                       SELECT SUM(Valor)
                       FROM UNIDADE_DE_CONTAGEM
                       WHERE ID_Alimento = ?
                         AND Saiu = 0
                       """, (food_id,))

        result = cursor.fetchone()
        return float(result[0]) if result and result[0] is not None else 0.0
    except Exception as e:
        print(f"Erro ao buscar estoque para o ID {food_id}: {e}")
        return 0.0
    finally:
        conn.close()

def get_menu(menu_id=None):
    conn = get_db_connection()
    cursor = conn.cursor()

    if menu_id:
        cursor.execute("""
            SELECT 
                c.ID,
                c.Data,
                c.Descricao,
                a.ID AS ID_Alimento,
                a.Nome,
                ac.Quantidade
            FROM CARDAPIO c
            LEFT JOIN ALIMENTO_CARDAPIO ac ON c.ID = ac.ID_Cardapio
            LEFT JOIN ALIMENTO a ON ac.ID_Alimento = a.ID
            WHERE c.ID = ?
        """, (menu_id,))
    else:
        cursor.execute("""
            SELECT 
                c.ID,
                c.Data,
                c.Descricao,
                a.ID AS ID_Alimento,
                a.Nome,
                ac.Quantidade
            FROM CARDAPIO c
            LEFT JOIN ALIMENTO_CARDAPIO ac ON c.ID = ac.ID_Cardapio
            LEFT JOIN ALIMENTO a ON ac.ID_Alimento = a.ID
        """)

    rows = cursor.fetchall()
    conn.close()

    menus = {}
    for row in rows:
        mid = row["ID"]
        if mid not in menus:
            menus[mid] = {
                "ID": mid,
                "Data": row["Data"] or "-",
                "Descricao": row["Descricao"] or "-",
                "Alimentos": []
            }

        if row["Nome"]:
            menus[mid]["Alimentos"].append({
                "ID_Alimento": row["ID_Alimento"],
                "Nome": row["Nome"],
                "Quantidade": row["Quantidade"]
            })

    return list(menus.values())


def add_menu(data, descricao, alimentos):
    print("\n--- INÍCIO: add_menu ---")
    print(f"Parâmetros de entrada: data='{data}', descricao='{descricao}', alimentos={alimentos}")

    conn = get_db_connection()
    cursor = conn.cursor()

    data_db = None
    if data:
        if '/' in data:
            try:
                data_db = datetime.strptime(data, '%d/%m/%Y').strftime('%Y-%m-%d')
                print(f"DEBUG: Data formatada de DD/MM/YYYY para DB: {data_db}")
            except ValueError as ve:
                print(f"ERRO DE DEBUG (Data): Falha ao formatar DD/MM/YYYY. Erro: {ve}")
                data_db = None
        else:
            data_db = data
            print(f"DEBUG: Data recebida no formato DB ou literal: {data_db}")

    try:
        print("DEBUG: Tentando inserir CARDAPIO...")
        cursor.execute("INSERT INTO CARDAPIO (Data, Descricao) VALUES (?, ?)", (data_db, descricao))
        menu_id = cursor.lastrowid
        print(f"DEBUG: Inserido CARDAPIO. ID gerado: {menu_id}")

        if menu_id is None:
            print("ERRO: Falha ao obter ID do CARDAPIO. Rollback.")
            conn.rollback()
            return None

        print("DEBUG: Iniciando loop de checagem de existência dos Alimentos.")
        for food_id, quantidade in alimentos:
            if not food_exists(food_id):
                print(f"ERRO: Alimento ID {food_id} não existe. Rollback.")
                conn.rollback()
                return None
            print(f"DEBUG: Alimento ID {food_id} existe.")

        print("DEBUG: Iniciando inserção em ALIMENTO_CARDAPIO.")
        for food_id, quantidade in alimentos:
            print(
                f"DEBUG: Inserindo ALIMENTO_CARDAPIO: (Alimento: {food_id}, Cardapio: {menu_id}, Quantidade: {quantidade})")
            cursor.execute(
                "INSERT INTO ALIMENTO_CARDAPIO (ID_Alimento, ID_Cardapio, Quantidade) VALUES (?, ?, ?)",
                (food_id, menu_id, quantidade)
            )

        print("DEBUG: Todas as operações realizadas com sucesso. Executando COMMIT.")
        conn.commit()
        print(f"--- FIM: add_menu (SUCESSO) - Retornando ID: {menu_id} ---")
        return menu_id

    except ValueError as ve:
        print(f"ERRO FATAL (ValueError): {ve}. Executando ROLLBACK.")
        conn.rollback()
        return None

    except sqlite3.Error as se:
        print(f"ERRO FATAL (SQLiteError - Chave Estrangeira/SQL): {se}. Executando ROLLBACK.")
        conn.rollback()
        return None

    finally:
        print("DEBUG: Fechando conexão com o DB.")
        conn.close()


def delete_category(nome_categoria):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
                       SELECT COUNT(*)
                       FROM ALIMENTO_CATEGORIA
                       WHERE Nome_Categoria = ?
                       """, (nome_categoria,))
        count = cursor.fetchone()[0]

        if count > 0:
            return False
        cursor.execute("DELETE FROM CATEGORIA WHERE Nome = ?", (nome_categoria,))

        if cursor.rowcount == 0:
            return False

        conn.commit()
        return True

    except Exception as e:
        print(f"Erro ao deletar categoria '{nome_categoria}': {e}")
        conn.rollback()
        return False

    finally:
        conn.close()


def update_menu(menu_id, data, descricao, alimentos):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        data_db = datetime.strptime(data, '%d/%m/%Y').strftime('%Y-%m-%d') if data else None

        cursor.execute("UPDATE CARDAPIO SET Data = ?, Descricao = ? WHERE ID = ?",
                       (data_db, descricao, menu_id))

        cursor.execute("DELETE FROM ALIMENTO_CARDAPIO WHERE ID_Cardapio = ?", (menu_id,))

        for food_id, quantidade in alimentos:
            cursor.execute("""
                INSERT INTO ALIMENTO_CARDAPIO (ID_Cardapio, ID_Alimento, Quantidade)
                VALUES (?, ?, ?)
            """, (menu_id, food_id, quantidade))

        conn.commit()
        return True
    except Exception as e:
        print("Erro update_menu:", e)
        conn.rollback()
        return False
    finally:
        conn.close()


def give_stock_out(food_items):
    conn = get_db_connection()
    cursor = conn.cursor()
    current_date = datetime.now().strftime('%Y-%m-%d')

    try:
        for food_id, required_qty in food_items:
            available_qty = get_available_stock(food_id)
            if available_qty < required_qty:
                return False, f"Estoque insuficiente para o Alimento ID {food_id}. Disponível: {available_qty}, Necessário: {required_qty}."

        for food_id, required_qty in food_items:
            cursor.execute("""
                           SELECT ID, Valor
                           FROM UNIDADE_DE_CONTAGEM
                           WHERE ID_Alimento = ?
                             AND Saiu = 0
                           ORDER BY Data_de_validade ASC, Data_de_entrada ASC
                           """, (food_id,))
            available_units = cursor.fetchall()

            remaining_qty = required_qty

            for unit_id, unit_value in available_units:
                if remaining_qty <= 0:
                    break

                if remaining_qty >= unit_value:
                    cursor.execute("""
                                   UPDATE UNIDADE_DE_CONTAGEM
                                   SET Saiu          = 1,
                                       Data_de_saida = ?
                                   WHERE ID = ?
                                   """, (current_date, unit_id))
                    remaining_qty -= unit_value

                else:

                    cursor.execute("""
                                   UPDATE UNIDADE_DE_CONTAGEM
                                   SET Valor         = Valor - ?,
                                       Data_de_saida = ?
                                   WHERE ID = ?
                                   """, (remaining_qty, current_date, unit_id))
                    break
        conn.commit()
        return True, "Baixa de estoque concluída com sucesso."

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Erro de banco de dados ao executar a baixa: {e}"

    except Exception as e:
        conn.rollback()
        return False, f"Erro inesperado: {e}"

    finally:
        conn.close()