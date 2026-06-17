import sqlite3

conexao = sqlite3.connect("biblioteca.db")
cursor = conexao.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS emprestimos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    livro_id INTEGER NOT NULL,
    data_emprestimo TEXT NOT NULL,
    data_devolucao TEXT NOT NULL,
    FOREIGN KEY (livro_id) REFERENCES livros(id)
)
""")


conexao.commit()
conexao.close()

print("Tabela emprestimos criada com sucesso!")

import sqlite3

conexao = sqlite3.connect("biblioteca.db")
cursor = conexao.cursor()

cursor.execute("""
ALTER TABLE emprestimos
ADD COLUMN usuario_id INTEGER
""")

conexao.commit()
conexao.close()

print("Coluna adicionada com sucesso!")