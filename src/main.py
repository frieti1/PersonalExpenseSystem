import os
import sqlite3
from datetime import datetime


def find_paths():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.abspath(os.path.join(current_dir, ".."))

    sql_in_parent = os.path.join(parent_dir, "sql", "database.sql")
    sql_in_current = os.path.join(current_dir, "database.sql")

    if os.path.exists(sql_in_parent):
        return os.path.join(parent_dir, "expenses.db"), sql_in_parent
    if os.path.exists(sql_in_current):
        return os.path.join(current_dir, "expenses.db"), sql_in_current

    return os.path.join(parent_dir, "expenses.db"), sql_in_parent


def connect_db() -> sqlite3.Connection:
    db_path, sql_path = find_paths()

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    if os.path.exists(sql_path):
        with open(sql_path, "r", encoding="utf-8") as f:
            script = f.read()
        conn.executescript(script)
        conn.commit()

    return conn


def get_categoria_id(conn: sqlite3.Connection, nome: str):
    cur = conn.execute(
        "SELECT id FROM categorie WHERE lower(trim(nome)) = lower(trim(?))",
        (nome,),
    )
    row = cur.fetchone()
    return row[0] if row else None


def valida_data(data_str: str) -> bool:
    try:
        parsed = datetime.strptime(data_str, "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d") == data_str
    except ValueError:
        return False


def valida_mese(mese_str: str) -> bool:
    try:
        parsed = datetime.strptime(mese_str, "%Y-%m")
        return parsed.strftime("%Y-%m") == mese_str
    except ValueError:
        return False


def modulo_categorie(conn: sqlite3.Connection) -> None:
    nome = input("Inserisci il nome della categoria: ").strip()
    if not nome:
        print("Errore: il nome della categoria non puo' essere vuoto.")
        return

    if get_categoria_id(conn, nome) is not None:
        print("La categoria esiste gia'.")
        return

    try:
        conn.execute("INSERT INTO categorie (nome) VALUES (?)", (nome,))
        conn.commit()
        print("Categoria inserita correttamente.")
    except sqlite3.IntegrityError as exc:
        print(f"Errore nell'inserimento della categoria: {exc}")


def modulo_spesa(conn: sqlite3.Connection) -> None:
    data_spesa = input("Data (YYYY-MM-DD): ").strip()
    importo_str = input("Importo: ").strip().replace(",", ".")
    nome_cat = input("Nome della categoria: ").strip()
    descrizione = input("Descrizione (facoltativa): ").strip()

    if not valida_data(data_spesa):
        print("Errore: data non valida. Usa il formato YYYY-MM-DD.")
        return

    try:
        importo = float(importo_str)
    except ValueError:
        print("Errore: l'importo deve essere un numero valido.")
        return

    if importo <= 0:
        print("Errore: l'importo deve essere maggiore di zero.")
        return

    cat_id = get_categoria_id(conn, nome_cat)
    if cat_id is None:
        print("Errore: la categoria non esiste.")
        return

    try:
        conn.execute(
            "INSERT INTO spese (data_spesa, importo, categoria_id, descrizione) VALUES (?, ?, ?, ?)",
            (data_spesa, importo, cat_id, descrizione if descrizione else None),
        )
        conn.commit()
        print("Spesa inserita correttamente.")
    except sqlite3.IntegrityError as exc:
        print(f"Errore nell'inserimento della spesa: {exc}")


def modulo_budget(conn: sqlite3.Connection) -> None:
    mese = input("Mese (YYYY-MM): ").strip()
    nome_cat = input("Nome della categoria: ").strip()
    budget_str = input("Importo del budget: ").strip().replace(",", ".")

    if not valida_mese(mese):
        print("Errore: mese non valido. Usa il formato YYYY-MM.")
        return

    try:
        budget = float(budget_str)
    except ValueError:
        print("Errore: il budget deve essere un numero valido.")
        return

    if budget <= 0:
        print("Errore: il budget deve essere maggiore di zero.")
        return

    cat_id = get_categoria_id(conn, nome_cat)
    if cat_id is None:
        print("Errore: la categoria non esiste.")
        return

    try:
        conn.execute(
            """
            INSERT INTO budget_mensili (mese, categoria_id, importo_budget)
            VALUES (?, ?, ?)
            ON CONFLICT(mese, categoria_id)
            DO UPDATE SET importo_budget = excluded.importo_budget
            """,
            (mese, cat_id, budget),
        )
        conn.commit()
        print("Budget mensile salvato correttamente.")
    except sqlite3.IntegrityError as exc:
        print(f"Errore nel salvataggio del budget: {exc}")


def report_totale_per_categoria(conn: sqlite3.Connection) -> None:
    cur = conn.execute(
        """
        SELECT c.nome, COALESCE(SUM(s.importo), 0.0) AS totale
        FROM categorie c
        LEFT JOIN spese s ON c.id = s.categoria_id
        GROUP BY c.id, c.nome
        ORDER BY c.nome
        """
    )
    rows = cur.fetchall()
    print("\nCategoria..............Totale Spese")
    for nome, totale in rows:
        print(f"{nome}..............{totale:.2f}")


def report_mensili_vs_budget(conn: sqlite3.Connection) -> None:
    mese = input("Inserisci il mese da verificare (YYYY-MM, es. 2025-01): ").strip()
    if not valida_mese(mese):
        print("Errore: mese non valido. Usa il formato YYYY-MM.")
        return

    cur = conn.execute(
        """
        SELECT
            c.nome,
            b.importo_budget,
            COALESCE(SUM(s.importo), 0.0) AS speso
        FROM budget_mensili b
        JOIN categorie c ON b.categoria_id = c.id
        LEFT JOIN spese s
            ON s.categoria_id = b.categoria_id
            AND substr(s.data_spesa, 1, 7) = b.mese
        WHERE b.mese = ?
        GROUP BY b.id, c.nome, b.importo_budget
        ORDER BY c.nome
        """,
        (mese,),
    )
    rows = cur.fetchall()
    if not rows:
        print(f"Nessun budget trovato per il mese {mese}.")
        return

    for nome_cat, budget, speso in rows:
        print(f"\nMese: {mese}")
        print(f"Categoria: {nome_cat}")
        print(f"Budget: {budget:g}")
        print(f"Speso: {speso:g}")
        if speso > budget:
            print("Stato: SUPERAMENTO BUDGET")
        else:
            print("Stato: NEI LIMITI DEL BUDGET")


def report_elenco_spese(conn: sqlite3.Connection) -> None:
    cur = conn.execute(
        """
        SELECT s.data_spesa, c.nome, s.importo, COALESCE(s.descrizione, '')
        FROM spese s
        JOIN categorie c ON s.categoria_id = c.id
        ORDER BY s.data_spesa ASC, s.id ASC
        """
    )
    rows = cur.fetchall()
    print("\nData Categoria Importo Descrizione")
    for data_spesa, nome_cat, importo, desc in rows:
        print(f"{data_spesa} {nome_cat} {importo:.2f} {desc}")


def modulo_report(conn: sqlite3.Connection) -> None:
    while True:
        print("\n--- MENU DEI REPORT ---")
        print("1. Totale spese per categoria")
        print("2. Spese mensili vs budget")
        print("3. Elenco completo delle spese ordinate per data")
        print("4. Ritorna al menu principale")

        scelta_str = input("Inserisci la tua scelta: ").strip()
        try:
            scelta = int(scelta_str)
        except ValueError:
            print("Scelta non valida. Riprovare.")
            continue

        if scelta == 1:
            report_totale_per_categoria(conn)
        elif scelta == 2:
            report_mensili_vs_budget(conn)
        elif scelta == 3:
            report_elenco_spese(conn)
        elif scelta == 4:
            break
        else:
            print("Scelta non valida. Riprovare.")


def main() -> None:
    print("Benvenuto nel Sistema di Gestione delle Spese Personali e del Budget!")
    conn = connect_db()

    try:
        while True:
            print("\n=== SISTEMA SPESE PERSONALI ===")
            print("1. Gestione Categorie")
            print("2. Inserisci Spesa")
            print("3. Definisci Budget Mensile")
            print("4. Visualizza Report")
            print("5. Esci")

            scelta_str = input("Inserisci la tua scelta: ").strip()
            try:
                scelta = int(scelta_str)
            except ValueError:
                print("Scelta non valida. Riprovare.")
                continue

            if scelta == 1:
                modulo_categorie(conn)
            elif scelta == 2:
                modulo_spesa(conn)
            elif scelta == 3:
                modulo_budget(conn)
            elif scelta == 4:
                modulo_report(conn)
            elif scelta == 5:
                print("Uscita dal programma. A presto!")
                break
            else:
                print("Scelta non valida. Riprovare.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()