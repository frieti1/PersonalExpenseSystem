PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categorie (
id INTEGER PRIMARY KEY AUTOINCREMENT,
nome TEXT NOT NULL UNIQUE CHECK (length(trim(nome)) > 0)
);

CREATE TABLE IF NOT EXISTS spese (
id INTEGER PRIMARY KEY AUTOINCREMENT,
data_spesa TEXT NOT NULL CHECK (data_spesa GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
importo REAL NOT NULL CHECK (importo > 0),
categoria_id INTEGER NOT NULL,
descrizione TEXT,
FOREIGN KEY (categoria_id) REFERENCES categorie(id)
ON DELETE RESTRICT
ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS budget_mensili (
id INTEGER PRIMARY KEY AUTOINCREMENT,
mese TEXT NOT NULL CHECK (mese GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'),
categoria_id INTEGER NOT NULL,
importo_budget REAL NOT NULL CHECK (importo_budget > 0),
UNIQUE (mese, categoria_id),
FOREIGN KEY (categoria_id) REFERENCES categorie(id)
ON DELETE RESTRICT
ON UPDATE CASCADE
);

-- Dati di esempio
INSERT OR IGNORE INTO categorie (nome) VALUES
('Alimentari'),
('Trasporti'),
('Svago');

INSERT OR IGNORE INTO budget_mensili (mese, categoria_id, importo_budget)
SELECT '2025-01', id, 300.00 FROM categorie WHERE nome = 'Alimentari';

INSERT OR IGNORE INTO budget_mensili (mese, categoria_id, importo_budget)
SELECT '2025-01', id, 150.00 FROM categorie WHERE nome = 'Trasporti';

INSERT INTO spese (data_spesa, importo, categoria_id, descrizione)
SELECT '2025-01-15', 25.00, id, 'Pranzo' FROM categorie WHERE nome = 'Alimentari';

INSERT INTO spese (data_spesa, importo, categoria_id, descrizione)
SELECT '2025-01-20', 295.00, id, 'Spesa mensile supermercato' FROM categorie WHERE nome = 'Alimentari';

INSERT INTO spese (data_spesa, importo, categoria_id, descrizione)
SELECT '2025-01-22', 20.00, id, 'Extra alimentari' FROM categorie WHERE nome = 'Alimentari';

INSERT INTO spese (data_spesa, importo, categoria_id, descrizione)
SELECT '2025-01-10', 60.00, id, 'Abbonamento mezzi' FROM categorie WHERE nome = 'Trasporti';