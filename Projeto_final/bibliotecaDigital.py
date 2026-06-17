import sqlite3
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, request, session

app = Flask(__name__)
app.secret_key = "biblioteca123"

def conectar():
    conexao = sqlite3.connect("biblioteca.db")
    conexao.row_factory = sqlite3.Row
    return conexao

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/cadastro")
def cadastro():
    return render_template("cadastro.html")

@app.route("/biblioteca")
def biblioteca():

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM livros")
    livros = cursor.fetchall()

    conexao.close()

    pesquisa = request.args.get("pesquisa", "")

    if pesquisa:
        livros_filtrados = []

        for livro in livros:
            if (
                pesquisa.lower() in livro["titulo"].lower()
                or pesquisa.lower() in livro["autor"].lower()
            ):
                livros_filtrados.append(livro)
    else:
        livros_filtrados = livros

    livros_ordenados = sorted(
        livros_filtrados,
        key=lambda livro: livro["titulo"].lower()
    )

    categorias = {}

    for livro in livros_ordenados:
        categoria = livro["categoria"]

        if categoria not in categorias:
            categorias[categoria] = []

        categorias[categoria].append(livro)

    return render_template(
        "biblioteca.html",
        categorias=categorias,
        pesquisa=pesquisa
    )

@app.route("/add_livro")
def add_livro():
    return render_template("add_livro.html")

@app.route("/salvar_livro", methods=["POST"])
def salvar_livro():

    titulo = request.form["titulo"]
    autor = request.form["autor"]
    categoria = request.form["categoria"]
    ano = request.form["ano"]
    edicao = request.form["edicao"]
    sinopse = request.form["sinopse"]

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO livros
        (titulo, autor, categoria, ano, edicao, sinopse)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (titulo, autor, categoria, ano, edicao, sinopse)
    )

    conexao.commit()
    conexao.close()

    return redirect(url_for("biblioteca"))

@app.route("/excluir_livro/<int:id>")
def excluir_livro(id):

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "DELETE FROM livros WHERE id=?",
        (id,)
    )

    conexao.commit()
    conexao.close()

    return redirect(url_for("biblioteca"))

@app.route("/editar_livro/<int:id>")
def editar_livro(id):

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "SELECT * FROM livros WHERE id=?",
        (id,)
    )

    livro = cursor.fetchone()

    conexao.close()

    if livro:
        return render_template(
            "editar_livro.html",
            livro=livro
        )

    return redirect(url_for("biblioteca"))

@app.route("/atualizar_livro/<int:id>", methods=["POST"])
def atualizar_livro(id):

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        """
        UPDATE livros
        SET titulo=?,
            autor=?,
            categoria=?,
            ano=?,
            edicao=?,
            sinopse=?
        WHERE id=?
        """,
        (
            request.form["titulo"],
            request.form["autor"],
            request.form["categoria"],
            request.form["ano"],
            request.form["edicao"],
            request.form["sinopse"],
            id
        )
    )

    conexao.commit()
    conexao.close()

    return redirect(url_for("biblioteca"))

@app.route("/salvar_usuario", methods=["POST"])
def salvar_usuario():

    usuario = request.form["usuario"]
    senha = request.form["senha"]

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "SELECT * FROM usuarios WHERE usuario=?",
        (usuario,)
    )

    existe = cursor.fetchone()

    if existe:
        conexao.close()
        return render_template("usuario_existente.html")

    cursor.execute(
        """
        INSERT INTO usuarios(usuario, senha)
        VALUES (?, ?)
        """,
        (usuario, senha)
    )

    conexao.commit()
    conexao.close()

    return redirect(url_for("escolher_acesso"))

@app.route("/validar_login", methods=["POST"])
def validar_login():

    usuario = request.form["usuario"]
    senha = request.form["senha"]

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT *
        FROM usuarios
        WHERE usuario=? AND senha=?
        """,
        (usuario, senha)
    )

    resultado = cursor.fetchone()

    conexao.close()

    if resultado:
        return redirect(url_for("biblioteca"))

    return render_template("erro_login.html")

@app.route("/escolher_acesso")
def escolher_acesso():
    return render_template("escolher_acesso.html")

@app.route("/biblioteca_visitante")
def biblioteca_visitante():

    if "usuario_id" not in session:
        return redirect(url_for("login_visitante")) #olha se o user n ta logado e redireciona

    usuario_id = session["usuario_id"] # lê o id logado pelo usuário

    conexao = conectar() # abre conexão com o banco de dados e cria um cursor para executar comandos SQL
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM livros") # busca tds os livros no banco e converte pra dic
    livros = [dict(livro) for livro in cursor.fetchall()]

# busca emprestimo do user logado e pega id do livro e data de devolver
    cursor.execute("""
        SELECT livro_id, data_devolucao 
        FROM emprestimos
    """)


    emprestimos = [dict(e) for e in cursor.fetchall()]  # ← adicionar dict() aqui

    conexao.close() # fecha conecção com o banco

    emprestimos_map = {} # cria um dic para armazenar empréstimos

    for e in emprestimos:
        emprestimos_map[e["livro_id"]] = e["data_devolucao"]

    for livro in livros: # para cada livro vai definir valores de: emprestimo, data de devolver e status
        livro["emprestado"] = False
        livro["disponivel_em"] = ""
        livro["status_msg"] = "Disponível"

        if livro["id"] in emprestimos_map: # se o livro estiver no mapa de empréstimo
            livro["emprestado"] = True
            livro["disponivel_em"] = emprestimos_map[livro["id"]]
            livro["status_msg"] = "Indisponível até devolução"

    pesquisa = request.args.get("pesquisa", "")

    if pesquisa: # filtro para o titulo ou autor
        livros = [
            livro for livro in livros
            if pesquisa.lower() in livro["titulo"].lower()
            or pesquisa.lower() in livro["autor"].lower()
        ]

    livros.sort(key=lambda x: x["titulo"].lower()) # ordena livros em ordem alfabética

    categorias = {} # dicionario para armazenar livros por categoria

    for livro in livros:
        categoria = livro["categoria"]

        if categoria not in categorias:
            categorias[categoria] = [] # se n existir vai criar uma lista vazia

        categorias[categoria].append(livro) # adciona livro na categoria

    return render_template( # vai mandar pro html os livros organizados
        "biblioteca_visitante.html",
        categorias=categorias,
        pesquisa=pesquisa
    )

@app.route("/login_visitante")
def login_visitante():
    return render_template("login_visitante.html") # mostra a tela de login

@app.route("/validar_login_visitante", methods=["POST"])
def validar_login_visitante():

    usuario = request.form["usuario"] # pega senha e user digitados
    senha = request.form["senha"]

    conexao = conectar() # abre o banco ;)
    cursor = conexao.cursor()

    cursor.execute(""" 
        SELECT *
        FROM usuarios
        WHERE usuario=? AND senha=?
    """, (usuario, senha)) # verifica existencia do user

    resultado = cursor.fetchone() # pega UM resultado e fecha o banco
    conexao.close()

    if resultado:
        session["usuario_id"] = resultado["id"] # se o user for valido ele salva o login da sessão
        session["usuario"] = resultado["usuario"]

        return redirect(url_for("biblioteca_visitante"))  # vai pra biblioteca

    return render_template("erro_login.html") # erro

@app.route("/emprestar/<int:id>", methods=["POST"])
def emprestar(id): # rota para emprestar livro específico

    if "usuario_id" not in session:
        return redirect(url_for("login_visitante")) # só vai executar se tiver logado

    usuario_id = session["usuario_id"] # pega id do user

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "SELECT * FROM emprestimos WHERE livro_id=?",
        (id,)
    ) # verifica se livro ja foi emprestado

    emprestado = cursor.fetchone() # pega resultado



    if emprestado: # se ja tiver emprestado cancela operação
        conexao.close()
        return redirect(url_for("biblioteca_visitante"))
    # mudar para não mostrar os livros reservados 


    data_emprestimo = datetime.now().strftime("%d/%m/%Y")
    data_devolucao = (
        datetime.now() + timedelta(days=7)
    ).strftime("%d/%m/%Y") # data de devolução (7 dias)

    cursor.execute("""
        INSERT INTO emprestimos
        (livro_id, usuario_id,
         data_emprestimo,
         data_devolucao)
        VALUES (?, ?, ?, ?)
    """,
    (
        id,
        usuario_id,
        data_emprestimo,
        data_devolucao
    )) # vai inserir empréstimos e valores no banco

    conexao.commit()
    conexao.close()

    return redirect(url_for("emprestimos")) # redireciona para página de empréstimo

@app.route("/emprestimos")
def emprestimos(): # mostra livros emprestados pelo user

    if "usuario_id" not in session:
        return redirect(url_for("login_visitante")) # verifica login

    usuario_id = session["usuario_id"]

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT emprestimos.id,
               livros.titulo,
               emprestimos.data_emprestimo,
               emprestimos.data_devolucao
        FROM emprestimos
        JOIN livros
        ON livros.id = emprestimos.livro_id
        WHERE emprestimos.usuario_id = ?
        ORDER BY emprestimos.id DESC
    """, (usuario_id,))

# junta o livro ao empréstimo, mostra apenas o do usuario logado e vai ordenar os mais recentes



    livros = cursor.fetchall()

    conexao.close()

    return render_template(
        "emprestimos.html",
        livros=livros
    ) # HTML bb

@app.route(
    "/cancelar_emprestimo/<int:id>",
    methods=["POST"]
) # não to conseguindo executar
def cancelar_emprestimo(id):

    if "usuario_id" not in session:
        return redirect(url_for("login_visitante"))

    usuario_id = session["usuario_id"]

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        DELETE FROM emprestimos
        WHERE id = ?
        AND usuario_id = ?
    """, (id, usuario_id)) # remove só se pertencer ao user

    conexao.commit()
    conexao.close()

    return redirect(url_for("emprestimos")) # volta pra lista

@app.route("/todos_emprestimos")
def todos_emprestimos(): # mostra todos os empréstimos de todos os usuários (admin)

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT emprestimos.id AS id,
               usuarios.usuario AS usuario,
               livros.titulo AS titulo,
               emprestimos.data_emprestimo AS data_emprestimo,
               emprestimos.data_devolucao AS data_devolucao
        FROM emprestimos
        JOIN livros ON livros.id = emprestimos.livro_id
        JOIN usuarios ON usuarios.id = emprestimos.usuario_id
        ORDER BY emprestimos.id DESC
    """) # junta empréstimos com livro e usuário, ordena pelos mais recentes

    emprestimos = [dict(e) for e in cursor.fetchall()]

    conexao.close()

    return render_template(
        "todos_emprestimos.html",
        emprestimos=emprestimos
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("escolher_acesso"))


if __name__ == "__main__":
    app.run(debug=True)