import hashlib
import argparse
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta
from getpass import getpass
from random import randint
from typing import Dict, List, Optional


DB_FILE = "petshop.db"
ADM_EMAIL = "adm@petshop.com"
ADM_SENHA_PADRAO = "admin123"

SERVICOS: Dict[int, Dict[str, object]] = {
    1: {
        "nome": "Banho",
        "descricao": "Banho completo com secagem.",
        "preco": 45.0,
        "duracao_min": 40,
    },
    2: {
        "nome": "Tosa higienica",
        "descricao": "Tosa em areas intimas e patas.",
        "preco": 35.0,
        "duracao_min": 30,
    },
    3: {
        "nome": "Tosa completa",
        "descricao": "Tosa geral com acabamento.",
        "preco": 70.0,
        "duracao_min": 60,
    },
    4: {
        "nome": "Limpeza de ouvidos",
        "descricao": "Higienizacao dos ouvidos.",
        "preco": 25.0,
        "duracao_min": 20,
    },
    5: {
        "nome": "Corte de unhas",
        "descricao": "Corte e ajuste de unhas.",
        "preco": 20.0,
        "duracao_min": 15,
    },
    6: {
        "nome": "Hidratacao",
        "descricao": "Tratamento de pelos e pele.",
        "preco": 30.0,
        "duracao_min": 25,
    },
}


def conectar_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def inicializar_banco() -> None:
    with conectar_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                cpf TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                telefone TEXT NOT NULL,
                endereco TEXT NOT NULL,
                senha_hash TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                tipo TEXT NOT NULL DEFAULT 'cliente'
            );
            """
        )
        colunas_clientes = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(clientes);").fetchall()
        }
        if "tipo" not in colunas_clientes:
            cursor.execute("ALTER TABLE clientes ADD COLUMN tipo TEXT NOT NULL DEFAULT 'cliente';")
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS pets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER NOT NULL,
                nome TEXT NOT NULL,
                especie TEXT NOT NULL,
                raca TEXT NOT NULL,
                idade INTEGER NOT NULL,
                peso REAL NOT NULL,
                alergias TEXT DEFAULT '',
                observacoes TEXT DEFAULT '',
                criado_em TEXT NOT NULL,
                FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE CASCADE
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ordens_servico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL UNIQUE,
                cliente_id INTEGER NOT NULL,
                pet_id INTEGER NOT NULL,
                data_solicitacao TEXT NOT NULL,
                data_agendada TEXT NOT NULL,
                observacoes TEXT DEFAULT '',
                status_manual TEXT DEFAULT 'AUTO',
                valor_total REAL NOT NULL,
                duracao_estimada_min INTEGER NOT NULL,
                FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE CASCADE,
                FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE CASCADE
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ordem_itens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ordem_id INTEGER NOT NULL,
                servico_nome TEXT NOT NULL,
                preco REAL NOT NULL,
                duracao_min INTEGER NOT NULL,
                FOREIGN KEY (ordem_id) REFERENCES ordens_servico(id) ON DELETE CASCADE
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ordem_historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ordem_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                descricao TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (ordem_id) REFERENCES ordens_servico(id) ON DELETE CASCADE
            );
            """
        )
        admin = cursor.execute(
            "SELECT id FROM clientes WHERE email = ?;",
            (ADM_EMAIL,),
        ).fetchone()
        if admin:
            cursor.execute("UPDATE clientes SET tipo = 'adm' WHERE id = ?;", (admin["id"],))
        else:
            cursor.execute(
                """
                INSERT INTO clientes (nome, cpf, email, telefone, endereco, senha_hash, criado_em, tipo)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'adm');
                """,
                (
                    "Administrador",
                    "ADM00000000",
                    ADM_EMAIL,
                    "00000000000",
                    "Pet Shop",
                    hash_senha(ADM_SENHA_PADRAO),
                    agora_iso(),
                ),
            )
        conn.commit()


def agora_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


def limpar_cpf(cpf: str) -> str:
    return "".join(ch for ch in cpf if ch.isdigit())


def validar_email(email: str) -> bool:
    return "@" in email and "." in email.split("@")[-1]


def input_nao_vazio(texto: str) -> str:
    while True:
        valor = input(texto).strip()
        if valor:
            return valor
        print("Campo obrigatorio. Tente novamente.")


def input_int(texto: str, minimo: Optional[int] = None, maximo: Optional[int] = None) -> int:
    while True:
        valor = input(texto).strip()
        try:
            num = int(valor)
            if minimo is not None and num < minimo:
                print(f"Valor deve ser >= {minimo}.")
                continue
            if maximo is not None and num > maximo:
                print(f"Valor deve ser <= {maximo}.")
                continue
            return num
        except ValueError:
            print("Informe um numero inteiro valido.")


def input_float(texto: str, minimo: Optional[float] = None) -> float:
    while True:
        valor = input(texto).strip().replace(",", ".")
        try:
            num = float(valor)
            if minimo is not None and num < minimo:
                print(f"Valor deve ser >= {minimo}.")
                continue
            return num
        except ValueError:
            print("Informe um numero valido.")


def cadastrar_cliente() -> None:
    print("\n=== CADASTRO DE CLIENTE ===")
    nome = input_nao_vazio("Nome completo: ")
    cpf = limpar_cpf(input_nao_vazio("CPF (somente numeros ou formatado): "))
    while len(cpf) != 11:
        print("CPF invalido. Informe 11 digitos.")
        cpf = limpar_cpf(input_nao_vazio("CPF: "))

    email = input_nao_vazio("Email: ").lower()
    while not validar_email(email):
        print("Email invalido.")
        email = input_nao_vazio("Email: ").lower()

    telefone = input_nao_vazio("Telefone: ")
    endereco = input_nao_vazio("Endereco: ")

    while True:
        senha = getpass("Senha: ").strip()
        senha2 = getpass("Confirmar senha: ").strip()
        if len(senha) < 4:
            print("Senha muito curta (minimo 4 caracteres).")
            continue
        if senha != senha2:
            print("As senhas nao conferem.")
            continue
        break

    with conectar_db() as conn:
        cursor = conn.cursor()
        existe = cursor.execute(
            "SELECT 1 FROM clientes WHERE email = ? OR cpf = ?;",
            (email, cpf),
        ).fetchone()
        if existe:
            print("Ja existe cliente com esse email ou CPF.")
            return

        cursor.execute(
            """
            INSERT INTO clientes (nome, cpf, email, telefone, endereco, senha_hash, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (nome, cpf, email, telefone, endereco, hash_senha(senha), agora_iso()),
        )
        conn.commit()

    print("Cadastro realizado com sucesso.")


def login_cliente() -> Optional[sqlite3.Row]:
    print("\n=== LOGIN ===")
    email = input_nao_vazio("Email: ").lower()
    senha = getpass("Senha: ").strip()

    with conectar_db() as conn:
        cursor = conn.cursor()
        cliente = cursor.execute(
            "SELECT * FROM clientes WHERE email = ?;",
            (email,),
        ).fetchone()
        if not cliente:
            print("Usuario nao encontrado.")
            return None
        if cliente["senha_hash"] != hash_senha(senha):
            print("Senha incorreta.")
            return None
        return cliente


def criar_cliente(
    nome: str,
    cpf: str,
    email: str,
    telefone: str,
    endereco: str,
    senha: str,
) -> int:
    nome = nome.strip()
    cpf = limpar_cpf(cpf)
    email = email.strip().lower()
    telefone = telefone.strip()
    endereco = endereco.strip()
    senha = senha.strip()

    if not all([nome, cpf, email, telefone, endereco, senha]):
        raise ValueError("Preencha todos os campos obrigatorios.")
    if len(cpf) != 11:
        raise ValueError("CPF deve ter 11 digitos.")
    if not validar_email(email):
        raise ValueError("Informe um email valido.")
    if len(senha) < 4:
        raise ValueError("Senha deve ter pelo menos 4 caracteres.")

    with conectar_db() as conn:
        existe = conn.execute(
            "SELECT 1 FROM clientes WHERE email = ? OR cpf = ?;",
            (email, cpf),
        ).fetchone()
        if existe:
            raise ValueError("Ja existe cliente com esse email ou CPF.")
        cursor = conn.execute(
            """
            INSERT INTO clientes (nome, cpf, email, telefone, endereco, senha_hash, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (nome, cpf, email, telefone, endereco, hash_senha(senha), agora_iso()),
        )
        conn.commit()
        return int(cursor.lastrowid)


def autenticar_cliente(email: str, senha: str) -> sqlite3.Row:
    email = email.strip().lower()
    senha = senha.strip()
    if not email or not senha:
        raise ValueError("Informe email e senha.")

    with conectar_db() as conn:
        cliente = conn.execute(
            "SELECT * FROM clientes WHERE email = ?;",
            (email,),
        ).fetchone()
    if not cliente or cliente["senha_hash"] != hash_senha(senha):
        raise ValueError("Email ou senha incorretos.")
    return cliente


def obter_cliente(cliente_id: int) -> Optional[sqlite3.Row]:
    with conectar_db() as conn:
        return conn.execute(
            "SELECT * FROM clientes WHERE id = ?;",
            (cliente_id,),
        ).fetchone()


def criar_pet(
    cliente_id: int,
    nome: str,
    especie: str,
    raca: str,
    idade: int,
    peso: float,
    alergias: str = "",
    observacoes: str = "",
) -> int:
    nome = nome.strip()
    especie = especie.strip()
    raca = raca.strip()
    alergias = alergias.strip()
    observacoes = observacoes.strip()
    if not all([nome, especie, raca]):
        raise ValueError("Nome, especie e raca sao obrigatorios.")
    if idade < 0 or idade > 60:
        raise ValueError("Idade deve ficar entre 0 e 60 anos.")
    if peso <= 0:
        raise ValueError("Peso deve ser maior que zero.")

    with conectar_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO pets (cliente_id, nome, especie, raca, idade, peso, alergias, observacoes, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                cliente_id,
                nome,
                especie,
                raca,
                idade,
                peso,
                alergias,
                observacoes,
                agora_iso(),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def listar_pets_db(cliente_id: int) -> List[sqlite3.Row]:
    with conectar_db() as conn:
        return conn.execute(
            "SELECT * FROM pets WHERE cliente_id = ? ORDER BY nome;",
            (cliente_id,),
        ).fetchall()


def listar_todos_pets_db() -> List[sqlite3.Row]:
    with conectar_db() as conn:
        return conn.execute(
            """
            SELECT p.*, c.nome AS cliente_nome, c.email AS cliente_email
            FROM pets p
            JOIN clientes c ON c.id = p.cliente_id
            ORDER BY c.nome, p.nome;
            """
        ).fetchall()


def criar_ordem_servico(
    cliente_id: int,
    pet_id: int,
    servicos_ids: List[int],
    data_agendada: datetime,
    observacoes: str = "",
) -> str:
    if not pet_id:
        raise ValueError("Selecione um pet.")
    if not servicos_ids:
        raise ValueError("Escolha pelo menos um servico.")
    if any(codigo not in SERVICOS for codigo in servicos_ids):
        raise ValueError("Existe servico invalido na selecao.")
    if data_agendada < datetime.now():
        raise ValueError("A data/hora nao pode estar no passado.")

    with conectar_db() as conn:
        pet = conn.execute(
            "SELECT 1 FROM pets WHERE id = ? AND cliente_id = ?;",
            (pet_id, cliente_id),
        ).fetchone()
        if not pet:
            raise ValueError("Pet nao encontrado para este cliente.")

        itens = [SERVICOS[codigo] for codigo in servicos_ids]
        valor_total = sum(float(item["preco"]) for item in itens)
        duracao_total = sum(int(item["duracao_min"]) for item in itens)
        codigo_os = f"OS{datetime.now().strftime('%Y%m%d%H%M%S')}{randint(10, 99)}"
        cursor = conn.execute(
            """
            INSERT INTO ordens_servico
            (codigo, cliente_id, pet_id, data_solicitacao, data_agendada, observacoes, status_manual, valor_total, duracao_estimada_min)
            VALUES (?, ?, ?, ?, ?, ?, 'AUTO', ?, ?);
            """,
            (
                codigo_os,
                cliente_id,
                pet_id,
                agora_iso(),
                data_agendada.isoformat(timespec="seconds"),
                observacoes.strip(),
                valor_total,
                duracao_total,
            ),
        )
        ordem_id = cursor.lastrowid
        for item in itens:
            conn.execute(
                """
                INSERT INTO ordem_itens (ordem_id, servico_nome, preco, duracao_min)
                VALUES (?, ?, ?, ?);
                """,
                (
                    ordem_id,
                    str(item["nome"]),
                    float(item["preco"]),
                    int(item["duracao_min"]),
                ),
            )
        conn.execute(
            """
            INSERT INTO ordem_historico (ordem_id, status, descricao, criado_em)
            VALUES (?, 'Solicitado', 'Pedido registrado no sistema.', ?);
            """,
            (ordem_id, agora_iso()),
        )
        conn.commit()
        return codigo_os


def buscar_detalhes_ordem(ordem_id: int) -> Dict[str, object]:
    with conectar_db() as conn:
        itens = conn.execute(
            """
            SELECT servico_nome, preco, duracao_min
            FROM ordem_itens
            WHERE ordem_id = ?
            ORDER BY id;
            """,
            (ordem_id,),
        ).fetchall()
        historico = conn.execute(
            """
            SELECT status, descricao, criado_em
            FROM ordem_historico
            WHERE ordem_id = ?
            ORDER BY id;
            """,
            (ordem_id,),
        ).fetchall()
    return {"itens": itens, "historico": historico}


def atualizar_cliente_gui(
    cliente_id: int,
    telefone: str,
    endereco: str,
    nova_senha: str = "",
) -> None:
    cliente = obter_cliente(cliente_id)
    if not cliente:
        raise ValueError("Cliente nao encontrado.")
    telefone = telefone.strip()
    endereco = endereco.strip()
    if not telefone or not endereco:
        raise ValueError("Telefone e endereco sao obrigatorios.")
    senha_hash = cliente["senha_hash"]
    if nova_senha.strip():
        if len(nova_senha.strip()) < 4:
            raise ValueError("Senha deve ter pelo menos 4 caracteres.")
        senha_hash = hash_senha(nova_senha.strip())
    with conectar_db() as conn:
        conn.execute(
            """
            UPDATE clientes
            SET telefone = ?, endereco = ?, senha_hash = ?
            WHERE id = ?;
            """,
            (telefone, endereco, senha_hash, cliente_id),
        )
        conn.commit()


def cadastrar_pet(cliente_id: int) -> None:
    print("\n=== CADASTRO DE PET ===")
    nome = input_nao_vazio("Nome do pet: ")
    especie = input_nao_vazio("Especie (cao/gato/etc): ")
    raca = input_nao_vazio("Raca: ")
    idade = input_int("Idade (anos): ", minimo=0, maximo=60)
    peso = input_float("Peso em kg: ", minimo=0.1)
    alergias = input("Alergias (opcional): ").strip()
    observacoes = input("Observacoes (opcional): ").strip()

    with conectar_db() as conn:
        conn.execute(
            """
            INSERT INTO pets (cliente_id, nome, especie, raca, idade, peso, alergias, observacoes, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                cliente_id,
                nome,
                especie,
                raca,
                idade,
                peso,
                alergias,
                observacoes,
                agora_iso(),
            ),
        )
        conn.commit()
    print("Pet cadastrado com sucesso.")


def listar_pets(cliente_id: int) -> List[sqlite3.Row]:
    with conectar_db() as conn:
        pets = conn.execute(
            "SELECT * FROM pets WHERE cliente_id = ? ORDER BY nome;",
            (cliente_id,),
        ).fetchall()
    if not pets:
        print("Voce ainda nao cadastrou pets.")
        return []

    print("\n=== MEUS PETS ===")
    for pet in pets:
        print(
            f"[{pet['id']}] {pet['nome']} | {pet['especie']} | {pet['raca']} | "
            f"{pet['idade']} anos | {pet['peso']:.1f} kg"
        )
        if pet["alergias"]:
            print(f"    Alergias: {pet['alergias']}")
        if pet["observacoes"]:
            print(f"    Obs: {pet['observacoes']}")
    return pets


def escolher_pet(cliente_id: int) -> Optional[int]:
    pets = listar_pets(cliente_id)
    if not pets:
        return None

    ids_validos = {pet["id"] for pet in pets}
    while True:
        pet_id = input_int("Informe o ID do pet para continuar: ")
        if pet_id in ids_validos:
            return pet_id
        print("ID de pet invalido.")


def mostrar_catalogo_servicos() -> None:
    print("\n=== CATALOGO DE SERVICOS ===")
    for codigo, item in SERVICOS.items():
        print(
            f"{codigo}. {item['nome']} - R$ {item['preco']:.2f} "
            f"({item['duracao_min']} min) | {item['descricao']}"
        )


def parse_data_agendada(texto: str) -> datetime:
    return datetime.strptime(texto, "%d/%m/%Y %H:%M")


def solicitar_servico(cliente_id: int) -> None:
    print("\n=== SOLICITAR SERVICO ===")
    pet_id = escolher_pet(cliente_id)
    if pet_id is None:
        print("Cadastre um pet primeiro.")
        return

    mostrar_catalogo_servicos()
    while True:
        escolha = input("Selecione servicos (ex: 1,3,5): ").strip()
        try:
            selecionados = [int(x.strip()) for x in escolha.split(",") if x.strip()]
        except ValueError:
            print("Entrada invalida. Use numeros separados por virgula.")
            continue

        if not selecionados:
            print("Escolha pelo menos um servico.")
            continue
        if any(num not in SERVICOS for num in selecionados):
            print("Existe codigo de servico invalido.")
            continue
        break

    data_padrao = (datetime.now() + timedelta(hours=2)).strftime("%d/%m/%Y %H:%M")
    while True:
        data_texto = input(
            f"Data/hora agendada (dd/mm/aaaa hh:mm) [padrao {data_padrao}]: "
        ).strip()
        if not data_texto:
            data_texto = data_padrao
        try:
            data_agendada = parse_data_agendada(data_texto)
            if data_agendada < datetime.now():
                print("A data/hora nao pode estar no passado.")
                continue
            break
        except ValueError:
            print("Formato invalido. Exemplo valido: 05/04/2026 14:30")

    observacoes = input("Observacoes para equipe (opcional): ").strip()

    itens = [SERVICOS[codigo] for codigo in selecionados]
    valor_total = sum(float(item["preco"]) for item in itens)
    duracao_total = sum(int(item["duracao_min"]) for item in itens)
    codigo_os = f"OS{datetime.now().strftime('%Y%m%d%H%M%S')}{randint(10, 99)}"

    with conectar_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO ordens_servico
            (codigo, cliente_id, pet_id, data_solicitacao, data_agendada, observacoes, status_manual, valor_total, duracao_estimada_min)
            VALUES (?, ?, ?, ?, ?, ?, 'AUTO', ?, ?);
            """,
            (
                codigo_os,
                cliente_id,
                pet_id,
                agora_iso(),
                data_agendada.isoformat(timespec="seconds"),
                observacoes,
                valor_total,
                duracao_total,
            ),
        )
        ordem_id = cursor.lastrowid

        for item in itens:
            cursor.execute(
                """
                INSERT INTO ordem_itens (ordem_id, servico_nome, preco, duracao_min)
                VALUES (?, ?, ?, ?);
                """,
                (
                    ordem_id,
                    str(item["nome"]),
                    float(item["preco"]),
                    int(item["duracao_min"]),
                ),
            )

        cursor.execute(
            """
            INSERT INTO ordem_historico (ordem_id, status, descricao, criado_em)
            VALUES (?, 'Solicitado', 'Pedido registrado no sistema.', ?);
            """,
            (ordem_id, agora_iso()),
        )
        conn.commit()

    fim_estimado = data_agendada + timedelta(minutes=duracao_total)
    print("\nPedido criado com sucesso.")
    print(f"Codigo da OS: {codigo_os}")
    print(f"Valor estimado: R$ {valor_total:.2f}")
    print(f"Inicio previsto: {data_agendada.strftime('%d/%m/%Y %H:%M')}")
    print(f"Termino estimado: {fim_estimado.strftime('%d/%m/%Y %H:%M')}")


def status_automatico(ordem: sqlite3.Row) -> str:
    if ordem["status_manual"] and ordem["status_manual"] != "AUTO":
        return ordem["status_manual"]

    inicio = datetime.fromisoformat(ordem["data_agendada"])
    duracao = int(ordem["duracao_estimada_min"])
    agora = datetime.now()

    if agora < inicio - timedelta(minutes=30):
        return "Agendado"
    if agora < inicio:
        return "Confirmado"
    if agora < inicio + timedelta(minutes=20):
        return "Pet recebido"
    if agora < inicio + timedelta(minutes=duracao):
        return "Em andamento"
    if agora < inicio + timedelta(minutes=duracao + 20):
        return "Finalizando"
    return "Finalizado"


def buscar_ordens(cliente_id: int) -> List[sqlite3.Row]:
    with conectar_db() as conn:
        ordens = conn.execute(
            """
            SELECT o.*, p.nome AS pet_nome
            FROM ordens_servico o
            JOIN pets p ON p.id = o.pet_id
            WHERE o.cliente_id = ?
            ORDER BY o.id DESC;
            """,
            (cliente_id,),
        ).fetchall()
    return ordens


def buscar_todas_ordens() -> List[sqlite3.Row]:
    with conectar_db() as conn:
        ordens = conn.execute(
            """
            SELECT o.*, p.nome AS pet_nome, c.nome AS cliente_nome, c.email AS cliente_email
            FROM ordens_servico o
            JOIN pets p ON p.id = o.pet_id
            JOIN clientes c ON c.id = o.cliente_id
            ORDER BY o.id DESC;
            """
        ).fetchall()
    return ordens


def eh_adm(cliente: Optional[sqlite3.Row]) -> bool:
    return bool(cliente and "tipo" in cliente.keys() and cliente["tipo"] == "adm")


def acompanhar_ordens(cliente_id: int) -> None:
    print("\n=== ACOMPANHAR OS/PEDIDOS ===")
    ordens = buscar_ordens(cliente_id)
    if not ordens:
        print("Voce ainda nao possui pedidos.")
        return

    for ordem in ordens:
        status = status_automatico(ordem)
        agendada = datetime.fromisoformat(ordem["data_agendada"]).strftime("%d/%m/%Y %H:%M")
        print(
            f"[{ordem['codigo']}] Pet: {ordem['pet_nome']} | "
            f"Data: {agendada} | Valor: R$ {ordem['valor_total']:.2f} | Status: {status}"
        )

    codigo = input(
        "\nDigite um codigo de OS para ver detalhes (ou Enter para voltar): "
    ).strip().upper()
    if not codigo:
        return

    ordem = next((x for x in ordens if x["codigo"] == codigo), None)
    if not ordem:
        print("Codigo nao encontrado.")
        return

    with conectar_db() as conn:
        itens = conn.execute(
            """
            SELECT servico_nome, preco, duracao_min
            FROM ordem_itens
            WHERE ordem_id = ?
            ORDER BY id;
            """,
            (ordem["id"],),
        ).fetchall()
        historico = conn.execute(
            """
            SELECT status, descricao, criado_em
            FROM ordem_historico
            WHERE ordem_id = ?
            ORDER BY id;
            """,
            (ordem["id"],),
        ).fetchall()

    print("\n--- DETALHES DA ORDEM ---")
    print(f"OS: {ordem['codigo']}")
    print(f"Pet: {ordem['pet_nome']}")
    print(
        "Agendado para: "
        + datetime.fromisoformat(ordem["data_agendada"]).strftime("%d/%m/%Y %H:%M")
    )
    print(f"Status atual: {status_automatico(ordem)}")
    if ordem["observacoes"]:
        print(f"Observacoes: {ordem['observacoes']}")
    print("Servicos:")
    for item in itens:
        print(f"- {item['servico_nome']} | R$ {item['preco']:.2f} ({item['duracao_min']} min)")
    print(f"Total: R$ {ordem['valor_total']:.2f}")

    print("\nHistorico:")
    for evento in historico:
        quando = datetime.fromisoformat(evento["criado_em"]).strftime("%d/%m/%Y %H:%M")
        print(f"- {quando} | {evento['status']} | {evento['descricao']}")


def atualizar_dados_cliente(cliente_id: int) -> None:
    with conectar_db() as conn:
        cliente = conn.execute(
            "SELECT * FROM clientes WHERE id = ?;",
            (cliente_id,),
        ).fetchone()
        if not cliente:
            print("Cliente nao encontrado.")
            return

    print("\n=== ATUALIZAR DADOS ===")
    print("Pressione Enter para manter o valor atual.")
    telefone = input(f"Telefone atual ({cliente['telefone']}): ").strip() or cliente["telefone"]
    endereco = input(f"Endereco atual ({cliente['endereco']}): ").strip() or cliente["endereco"]

    alterar_senha = input("Deseja alterar senha? (s/N): ").strip().lower() == "s"
    senha_hash = cliente["senha_hash"]
    if alterar_senha:
        while True:
            senha = getpass("Nova senha: ").strip()
            confirma = getpass("Confirmar nova senha: ").strip()
            if len(senha) < 4:
                print("Senha muito curta.")
                continue
            if senha != confirma:
                print("As senhas nao conferem.")
                continue
            senha_hash = hash_senha(senha)
            break

    with conectar_db() as conn:
        conn.execute(
            """
            UPDATE clientes
            SET telefone = ?, endereco = ?, senha_hash = ?
            WHERE id = ?;
            """,
            (telefone, endereco, senha_hash, cliente_id),
        )
        conn.commit()
    print("Dados atualizados com sucesso.")


def menu_cliente(cliente: sqlite3.Row) -> None:
    print(f"\nLogin realizado com sucesso. Bem-vindo(a), {cliente['nome']}.")
    while True:
        print("\n=== MENU DO CLIENTE ===")
        print("1. Cadastrar novo pet")
        print("2. Listar meus pets")
        print("3. Solicitar servico")
        print("4. Acompanhar OS/pedido")
        print("5. Atualizar meus dados")
        print("6. Sair da conta")
        opcao = input("Escolha uma opcao: ").strip()

        if opcao == "1":
            cadastrar_pet(cliente["id"])
        elif opcao == "2":
            listar_pets(cliente["id"])
        elif opcao == "3":
            solicitar_servico(cliente["id"])
        elif opcao == "4":
            acompanhar_ordens(cliente["id"])
        elif opcao == "5":
            atualizar_dados_cliente(cliente["id"])
        elif opcao == "6":
            print("Logout realizado.")
            break
        else:
            print("Opcao invalida.")


def menu_principal() -> None:
    inicializar_banco()
    while True:
        print("\n======= SISTEMA PET SHOP =======")
        print("1. Cadastrar cliente")
        print("2. Login")
        print("3. Sair")
        opcao = input("Escolha uma opcao: ").strip()

        if opcao == "1":
            cadastrar_cliente()
        elif opcao == "2":
            cliente = login_cliente()
            if cliente:
                menu_cliente(cliente)
        elif opcao == "3":
            print("Sistema encerrado.")
            break
        else:
            print("Opcao invalida.")


class PetShopApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        inicializar_banco()
        self.title("Pet Shop - Atendimento")
        self.geometry("1120x720")
        self.minsize(980, 640)
        self.configure(bg="#f4f7f2")
        self.cliente: Optional[sqlite3.Row] = None
        self.servicos_vars: Dict[int, tk.BooleanVar] = {}
        self.pet_combo_map: Dict[str, int] = {}
        self._configurar_estilo()
        self.mostrar_login()

    def _configurar_estilo(self) -> None:
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TFrame", background="#f4f7f2")
        self.style.configure("Panel.TFrame", background="#ffffff", relief="flat")
        self.style.configure("Hero.TFrame", background="#12372a")
        self.style.configure("TLabel", background="#f4f7f2", foreground="#233028", font=("Segoe UI", 10))
        self.style.configure("Hero.TLabel", background="#12372a", foreground="#f7fff8", font=("Segoe UI", 12))
        self.style.configure("Title.TLabel", background="#12372a", foreground="#ffffff", font=("Segoe UI Semibold", 28))
        self.style.configure("Subtitle.TLabel", background="#12372a", foreground="#d7eadc", font=("Segoe UI", 11))
        self.style.configure("PanelTitle.TLabel", background="#ffffff", foreground="#12372a", font=("Segoe UI Semibold", 18))
        self.style.configure("Muted.TLabel", background="#ffffff", foreground="#6a766e", font=("Segoe UI", 10))
        self.style.configure("Card.TLabel", background="#ffffff", foreground="#233028", font=("Segoe UI", 10))
        self.style.configure("Accent.TButton", background="#2f7d4f", foreground="#ffffff", borderwidth=0, font=("Segoe UI Semibold", 10), padding=(16, 10))
        self.style.map("Accent.TButton", background=[("active", "#276b43")])
        self.style.configure("Ghost.TButton", background="#e7eee8", foreground="#12372a", borderwidth=0, padding=(14, 9))
        self.style.map("Ghost.TButton", background=[("active", "#dbe7dd")])
        self.style.configure("TEntry", fieldbackground="#ffffff", bordercolor="#d6dfd8", padding=8)
        self.style.configure("TCombobox", fieldbackground="#ffffff", bordercolor="#d6dfd8", padding=8)
        self.style.configure("TNotebook", background="#f4f7f2", borderwidth=0)
        self.style.configure("TNotebook.Tab", padding=(18, 10), font=("Segoe UI Semibold", 10))
        self.style.configure("Treeview", rowheight=34, background="#ffffff", fieldbackground="#ffffff", foreground="#233028", borderwidth=0)
        self.style.configure("Treeview.Heading", background="#e7eee8", foreground="#12372a", font=("Segoe UI Semibold", 10))

    def limpar(self) -> None:
        for widget in self.winfo_children():
            widget.destroy()

    def campo(self, parent: tk.Widget, rotulo: str, show: str = "") -> ttk.Entry:
        ttk.Label(parent, text=rotulo, style="Card.TLabel").pack(anchor="w", pady=(12, 4))
        entrada = ttk.Entry(parent, show=show)
        entrada.pack(fill="x")
        return entrada

    def mostrar_login(self) -> None:
        self.limpar()
        base = ttk.Frame(self)
        base.pack(fill="both", expand=True)

        hero = ttk.Frame(base, style="Hero.TFrame", padding=42)
        hero.pack(side="left", fill="both", expand=True)
        ttk.Label(hero, text="Pet Shop", style="Title.TLabel").pack(anchor="w", pady=(70, 8))
        ttk.Label(hero, text="Agenda, cadastro de pets e acompanhamento de OS em uma tela visual.", style="Subtitle.TLabel", wraplength=430).pack(anchor="w")
        cards = ttk.Frame(hero, style="Hero.TFrame")
        cards.pack(anchor="w", pady=42, fill="x")
        for titulo, texto in [
            ("Servicos", "Banho, tosa, unhas e cuidados especiais."),
            ("Pedidos", "Status automatico conforme o horario agendado."),
            ("Clientes", "Dados e pets salvos no SQLite local."),
        ]:
            item = tk.Frame(cards, bg="#194c39", padx=18, pady=14)
            item.pack(fill="x", pady=7)
            tk.Label(item, text=titulo, bg="#194c39", fg="#ffffff", font=("Segoe UI Semibold", 12)).pack(anchor="w")
            tk.Label(item, text=texto, bg="#194c39", fg="#d7eadc", font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))

        painel = ttk.Frame(base, style="Panel.TFrame", padding=38)
        painel.pack(side="right", fill="both", ipadx=28)
        ttk.Label(painel, text="Entrar", style="PanelTitle.TLabel").pack(anchor="w", pady=(80, 4))
        ttk.Label(painel, text="Acesse sua conta para gerenciar seus pets.", style="Muted.TLabel").pack(anchor="w")
        email = self.campo(painel, "Email")
        senha = self.campo(painel, "Senha", show="*")

        def entrar() -> None:
            try:
                self.cliente = autenticar_cliente(email.get(), senha.get())
                self.mostrar_dashboard()
            except ValueError as exc:
                messagebox.showerror("Login", str(exc), parent=self)

        ttk.Button(painel, text="Entrar", style="Accent.TButton", command=entrar).pack(fill="x", pady=(22, 8))
        ttk.Button(painel, text="Criar nova conta", style="Ghost.TButton", command=self.mostrar_cadastro).pack(fill="x")
        email.focus_set()

    def mostrar_cadastro(self) -> None:
        self.limpar()
        base = ttk.Frame(self, padding=34)
        base.pack(fill="both", expand=True)
        topo = ttk.Frame(base)
        topo.pack(fill="x")
        ttk.Label(topo, text="Novo cliente", font=("Segoe UI Semibold", 24), foreground="#12372a").pack(side="left")
        ttk.Button(topo, text="Voltar", style="Ghost.TButton", command=self.mostrar_login).pack(side="right")

        form = ttk.Frame(base, style="Panel.TFrame", padding=28)
        form.pack(fill="both", expand=True, pady=24)
        col1 = ttk.Frame(form, style="Panel.TFrame")
        col2 = ttk.Frame(form, style="Panel.TFrame")
        col1.pack(side="left", fill="both", expand=True, padx=(0, 16))
        col2.pack(side="left", fill="both", expand=True, padx=(16, 0))
        nome = self.campo(col1, "Nome completo")
        cpf = self.campo(col1, "CPF")
        email = self.campo(col1, "Email")
        telefone = self.campo(col2, "Telefone")
        endereco = self.campo(col2, "Endereco")
        senha = self.campo(col2, "Senha", show="*")

        def salvar() -> None:
            try:
                cliente_id = criar_cliente(nome.get(), cpf.get(), email.get(), telefone.get(), endereco.get(), senha.get())
                self.cliente = obter_cliente(cliente_id)
                self.mostrar_dashboard()
            except ValueError as exc:
                messagebox.showerror("Cadastro", str(exc), parent=self)

        ttk.Button(form, text="Salvar cadastro", style="Accent.TButton", command=salvar).pack(side="bottom", anchor="e", pady=(28, 0))

    def mostrar_dashboard(self) -> None:
        if not self.cliente:
            self.mostrar_login()
            return
        self.limpar()
        shell = ttk.Frame(self)
        shell.pack(fill="both", expand=True)
        sidebar = ttk.Frame(shell, style="Hero.TFrame", padding=24, width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        ttk.Label(sidebar, text="Pet Shop", style="Title.TLabel", font=("Segoe UI Semibold", 22)).pack(anchor="w")
        ttk.Label(sidebar, text=f"Ola, {self.cliente['nome'].split()[0]}", style="Hero.TLabel").pack(anchor="w", pady=(8, 26))
        if eh_adm(self.cliente):
            ttk.Label(sidebar, text="Painel administrativo", style="Subtitle.TLabel").pack(anchor="w", pady=(0, 14))
        self.resumo = ttk.Label(sidebar, text="", style="Subtitle.TLabel", wraplength=190)
        self.resumo.pack(anchor="w", pady=(12, 24))
        ttk.Button(sidebar, text="Sair", style="Ghost.TButton", command=self.mostrar_login).pack(side="bottom", fill="x")

        conteudo = ttk.Frame(shell, padding=24)
        conteudo.pack(side="left", fill="both", expand=True)
        self.notebook = ttk.Notebook(conteudo)
        self.notebook.pack(fill="both", expand=True)
        self.aba_pets = ttk.Frame(self.notebook, padding=18)
        self.aba_servicos = ttk.Frame(self.notebook, padding=18)
        self.aba_pedidos = ttk.Frame(self.notebook, padding=18)
        self.aba_perfil = ttk.Frame(self.notebook, padding=18)
        self.aba_adm = ttk.Frame(self.notebook, padding=18) if eh_adm(self.cliente) else None
        self.notebook.add(self.aba_pets, text="Pets")
        self.notebook.add(self.aba_servicos, text="Agendar")
        self.notebook.add(self.aba_pedidos, text="Pedidos")
        if self.aba_adm:
            self.notebook.add(self.aba_adm, text="ADM")
        self.notebook.add(self.aba_perfil, text="Perfil")
        self._montar_aba_pets()
        self._montar_aba_servicos()
        self._montar_aba_pedidos()
        if self.aba_adm:
            self._montar_aba_adm()
        self._montar_aba_perfil()
        self.atualizar_tudo()

    def _montar_aba_pets(self) -> None:
        form = ttk.Frame(self.aba_pets, style="Panel.TFrame", padding=20)
        form.pack(side="left", fill="y", padx=(0, 16))
        ttk.Label(form, text="Cadastrar pet", style="PanelTitle.TLabel").pack(anchor="w")
        self.pet_nome = self.campo(form, "Nome")
        self.pet_especie = self.campo(form, "Especie")
        self.pet_raca = self.campo(form, "Raca")
        self.pet_idade = self.campo(form, "Idade")
        self.pet_peso = self.campo(form, "Peso kg")
        self.pet_alergias = self.campo(form, "Alergias")
        self.pet_obs = self.campo(form, "Observacoes")
        ttk.Button(form, text="Adicionar pet", style="Accent.TButton", command=self.salvar_pet).pack(fill="x", pady=(18, 0))

        lista = ttk.Frame(self.aba_pets, style="Panel.TFrame", padding=20)
        lista.pack(side="left", fill="both", expand=True)
        ttk.Label(lista, text="Meus pets", style="PanelTitle.TLabel").pack(anchor="w")
        self.pets_tree = ttk.Treeview(lista, columns=("especie", "raca", "idade", "peso"), show="tree headings")
        self.pets_tree.heading("#0", text="Nome")
        for col, rotulo in [("especie", "Especie"), ("raca", "Raca"), ("idade", "Idade"), ("peso", "Peso")]:
            self.pets_tree.heading(col, text=rotulo)
        self.pets_tree.pack(fill="both", expand=True, pady=(14, 0))

    def _montar_aba_servicos(self) -> None:
        left = ttk.Frame(self.aba_servicos, style="Panel.TFrame", padding=20)
        left.pack(side="left", fill="both", expand=True, padx=(0, 16))
        ttk.Label(left, text="Catalogo", style="PanelTitle.TLabel").pack(anchor="w")
        self.servicos_vars = {}
        for codigo, item in SERVICOS.items():
            var = tk.BooleanVar(value=False)
            self.servicos_vars[codigo] = var
            card = tk.Frame(left, bg="#ffffff", highlightthickness=1, highlightbackground="#dce6de", padx=14, pady=10)
            card.pack(fill="x", pady=7)
            ttk.Checkbutton(card, text=f"{item['nome']}  -  R$ {float(item['preco']):.2f}", variable=var, command=self.atualizar_total).pack(anchor="w")
            tk.Label(card, text=f"{item['descricao']} ({item['duracao_min']} min)", bg="#ffffff", fg="#6a766e", font=("Segoe UI", 9)).pack(anchor="w", padx=24)

        right = ttk.Frame(self.aba_servicos, style="Panel.TFrame", padding=20, width=330)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        ttk.Label(right, text="Novo agendamento", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(right, text="Pet", style="Card.TLabel").pack(anchor="w", pady=(14, 4))
        self.pet_combo = ttk.Combobox(right, state="readonly")
        self.pet_combo.pack(fill="x")
        padrao = (datetime.now() + timedelta(hours=2)).strftime("%d/%m/%Y %H:%M")
        self.data_entry = self.campo(right, "Data e hora")
        self.data_entry.insert(0, padrao)
        ttk.Label(right, text="Observacoes", style="Card.TLabel").pack(anchor="w", pady=(12, 4))
        self.agenda_obs = tk.Text(right, height=5, relief="solid", borderwidth=1, wrap="word", font=("Segoe UI", 10))
        self.agenda_obs.pack(fill="x")
        self.total_label = ttk.Label(right, text="Total: R$ 0.00 | 0 min", style="PanelTitle.TLabel", font=("Segoe UI Semibold", 14))
        self.total_label.pack(anchor="w", pady=(18, 10))
        ttk.Button(right, text="Criar OS", style="Accent.TButton", command=self.criar_os_gui).pack(fill="x")

    def _montar_aba_pedidos(self) -> None:
        lista = ttk.Frame(self.aba_pedidos, style="Panel.TFrame", padding=20)
        lista.pack(side="left", fill="both", expand=True, padx=(0, 16))
        ttk.Label(lista, text="Pedidos", style="PanelTitle.TLabel").pack(anchor="w")
        self.ordens_tree = ttk.Treeview(lista, columns=("pet", "data", "valor", "status"), show="tree headings")
        self.ordens_tree.heading("#0", text="OS")
        for col, rotulo in [("pet", "Pet"), ("data", "Data"), ("valor", "Valor"), ("status", "Status")]:
            self.ordens_tree.heading(col, text=rotulo)
        self.ordens_tree.pack(fill="both", expand=True, pady=(14, 0))
        self.ordens_tree.bind("<<TreeviewSelect>>", lambda _event: self.mostrar_detalhe_ordem())

        detalhe = ttk.Frame(self.aba_pedidos, style="Panel.TFrame", padding=20, width=340)
        detalhe.pack(side="right", fill="y")
        detalhe.pack_propagate(False)
        ttk.Label(detalhe, text="Detalhes", style="PanelTitle.TLabel").pack(anchor="w")
        self.detalhe_text = tk.Text(detalhe, relief="flat", bg="#ffffff", fg="#233028", font=("Segoe UI", 10), wrap="word")
        self.detalhe_text.pack(fill="both", expand=True, pady=(12, 0))

    def _montar_aba_adm(self) -> None:
        if not self.aba_adm:
            return
        topo = ttk.Frame(self.aba_adm, style="Panel.TFrame", padding=20)
        topo.pack(fill="both", expand=True)
        ttk.Label(topo, text="Todos os agendamentos", style="PanelTitle.TLabel").pack(anchor="w")
        self.adm_ordens_tree = ttk.Treeview(
            topo,
            columns=("cliente", "pet", "data", "valor", "status"),
            show="tree headings",
            height=8,
        )
        self.adm_ordens_tree.heading("#0", text="OS")
        for col, rotulo in [
            ("cliente", "Cliente"),
            ("pet", "Pet"),
            ("data", "Data"),
            ("valor", "Valor"),
            ("status", "Status"),
        ]:
            self.adm_ordens_tree.heading(col, text=rotulo)
        self.adm_ordens_tree.pack(fill="both", expand=True, pady=(14, 18))
        self.adm_ordens_tree.bind("<<TreeviewSelect>>", lambda _event: self.mostrar_detalhe_ordem_adm())

        inferior = ttk.Frame(topo, style="Panel.TFrame")
        inferior.pack(fill="both", expand=True)
        pets_box = ttk.Frame(inferior, style="Panel.TFrame")
        pets_box.pack(side="left", fill="both", expand=True, padx=(0, 14))
        ttk.Label(pets_box, text="Todos os pets", style="PanelTitle.TLabel").pack(anchor="w")
        self.adm_pets_tree = ttk.Treeview(
            pets_box,
            columns=("cliente", "especie", "raca", "idade", "peso"),
            show="tree headings",
            height=7,
        )
        self.adm_pets_tree.heading("#0", text="Pet")
        for col, rotulo in [
            ("cliente", "Cliente"),
            ("especie", "Especie"),
            ("raca", "Raca"),
            ("idade", "Idade"),
            ("peso", "Peso"),
        ]:
            self.adm_pets_tree.heading(col, text=rotulo)
        self.adm_pets_tree.pack(fill="both", expand=True, pady=(14, 0))

        detalhe = ttk.Frame(inferior, style="Panel.TFrame", width=320)
        detalhe.pack(side="right", fill="y")
        detalhe.pack_propagate(False)
        ttk.Label(detalhe, text="Detalhes da OS", style="PanelTitle.TLabel").pack(anchor="w")
        self.adm_detalhe_text = tk.Text(detalhe, relief="flat", bg="#ffffff", fg="#233028", font=("Segoe UI", 10), wrap="word")
        self.adm_detalhe_text.pack(fill="both", expand=True, pady=(12, 0))

    def _montar_aba_perfil(self) -> None:
        painel = ttk.Frame(self.aba_perfil, style="Panel.TFrame", padding=24)
        painel.pack(fill="both", expand=True)
        ttk.Label(painel, text="Meus dados", style="PanelTitle.TLabel").pack(anchor="w")
        self.perfil_nome = ttk.Label(painel, text="", style="Muted.TLabel")
        self.perfil_nome.pack(anchor="w", pady=(6, 10))
        self.perfil_telefone = self.campo(painel, "Telefone")
        self.perfil_endereco = self.campo(painel, "Endereco")
        self.perfil_senha = self.campo(painel, "Nova senha (opcional)", show="*")
        ttk.Button(painel, text="Atualizar dados", style="Accent.TButton", command=self.salvar_perfil).pack(anchor="e", pady=(22, 0))

    def atualizar_tudo(self) -> None:
        if not self.cliente:
            return
        pets = listar_pets_db(self.cliente["id"])
        ordens = buscar_ordens(self.cliente["id"])
        if eh_adm(self.cliente):
            todos_pets = listar_todos_pets_db()
            todas_ordens = buscar_todas_ordens()
            self.resumo.configure(text=f"{len(todos_pets)} pets no sistema\n{len(todas_ordens)} agendamentos")
            self.atualizar_adm(todos_pets, todas_ordens)
        else:
            self.resumo.configure(text=f"{len(pets)} pets cadastrados\n{len(ordens)} pedidos no historico")
        self.atualizar_pets(pets)
        self.atualizar_combo_pets(pets)
        self.atualizar_ordens(ordens)
        self.atualizar_perfil()
        self.atualizar_total()

    def atualizar_pets(self, pets: List[sqlite3.Row]) -> None:
        self.pets_tree.delete(*self.pets_tree.get_children())
        for pet in pets:
            self.pets_tree.insert("", "end", text=pet["nome"], values=(pet["especie"], pet["raca"], pet["idade"], f"{pet['peso']:.1f} kg"))

    def atualizar_combo_pets(self, pets: List[sqlite3.Row]) -> None:
        self.pet_combo_map = {f"{pet['nome']} - {pet['raca']}": pet["id"] for pet in pets}
        valores = list(self.pet_combo_map.keys())
        self.pet_combo.configure(values=valores)
        if valores and not self.pet_combo.get():
            self.pet_combo.set(valores[0])
        if not valores:
            self.pet_combo.set("")

    def atualizar_ordens(self, ordens: List[sqlite3.Row]) -> None:
        self.ordens_tree.delete(*self.ordens_tree.get_children())
        for ordem in ordens:
            data = datetime.fromisoformat(ordem["data_agendada"]).strftime("%d/%m/%Y %H:%M")
            self.ordens_tree.insert("", "end", iid=str(ordem["id"]), text=ordem["codigo"], values=(ordem["pet_nome"], data, f"R$ {ordem['valor_total']:.2f}", status_automatico(ordem)))

    def atualizar_adm(self, pets: List[sqlite3.Row], ordens: List[sqlite3.Row]) -> None:
        if not hasattr(self, "adm_pets_tree") or not hasattr(self, "adm_ordens_tree"):
            return
        self.adm_pets_tree.delete(*self.adm_pets_tree.get_children())
        for pet in pets:
            self.adm_pets_tree.insert(
                "",
                "end",
                text=pet["nome"],
                values=(pet["cliente_nome"], pet["especie"], pet["raca"], pet["idade"], f"{pet['peso']:.1f} kg"),
            )

        self.adm_ordens_tree.delete(*self.adm_ordens_tree.get_children())
        for ordem in ordens:
            data = datetime.fromisoformat(ordem["data_agendada"]).strftime("%d/%m/%Y %H:%M")
            self.adm_ordens_tree.insert(
                "",
                "end",
                iid=str(ordem["id"]),
                text=ordem["codigo"],
                values=(
                    ordem["cliente_nome"],
                    ordem["pet_nome"],
                    data,
                    f"R$ {ordem['valor_total']:.2f}",
                    status_automatico(ordem),
                ),
            )

    def atualizar_perfil(self) -> None:
        self.cliente = obter_cliente(self.cliente["id"]) if self.cliente else None
        if not self.cliente:
            return
        self.perfil_nome.configure(text=f"{self.cliente['nome']} | {self.cliente['email']} | CPF {self.cliente['cpf']}")
        for entrada, valor in [(self.perfil_telefone, self.cliente["telefone"]), (self.perfil_endereco, self.cliente["endereco"])]:
            entrada.delete(0, tk.END)
            entrada.insert(0, valor)
        self.perfil_senha.delete(0, tk.END)

    def atualizar_total(self) -> None:
        total = 0.0
        minutos = 0
        for codigo, var in self.servicos_vars.items():
            if var.get():
                total += float(SERVICOS[codigo]["preco"])
                minutos += int(SERVICOS[codigo]["duracao_min"])
        self.total_label.configure(text=f"Total: R$ {total:.2f} | {minutos} min")

    def salvar_pet(self) -> None:
        if not self.cliente:
            return
        try:
            criar_pet(
                self.cliente["id"],
                self.pet_nome.get(),
                self.pet_especie.get(),
                self.pet_raca.get(),
                int(self.pet_idade.get()),
                float(self.pet_peso.get().replace(",", ".")),
                self.pet_alergias.get(),
                self.pet_obs.get(),
            )
            for entrada in [self.pet_nome, self.pet_especie, self.pet_raca, self.pet_idade, self.pet_peso, self.pet_alergias, self.pet_obs]:
                entrada.delete(0, tk.END)
            self.atualizar_tudo()
        except ValueError as exc:
            messagebox.showerror("Pets", str(exc), parent=self)

    def criar_os_gui(self) -> None:
        if not self.cliente:
            return
        try:
            pet_id = self.pet_combo_map.get(self.pet_combo.get())
            selecionados = [codigo for codigo, var in self.servicos_vars.items() if var.get()]
            data = parse_data_agendada(self.data_entry.get().strip())
            criar_ordem_servico(self.cliente["id"], int(pet_id or 0), selecionados, data, self.agenda_obs.get("1.0", tk.END))
            for var in self.servicos_vars.values():
                var.set(False)
            self.agenda_obs.delete("1.0", tk.END)
            self.atualizar_tudo()
            self.notebook.select(self.aba_pedidos)
        except ValueError as exc:
            messagebox.showerror("Agendamento", str(exc), parent=self)

    def texto_detalhe_ordem(self, ordem: sqlite3.Row, incluir_cliente: bool = False) -> str:
        ordem_id = int(ordem["id"])
        detalhes = buscar_detalhes_ordem(ordem_id)
        linhas = [
            f"OS: {ordem['codigo']}",
            f"Pet: {ordem['pet_nome']}",
            f"Status: {status_automatico(ordem)}",
            f"Agendado: {datetime.fromisoformat(ordem['data_agendada']).strftime('%d/%m/%Y %H:%M')}",
            f"Total: R$ {ordem['valor_total']:.2f}",
            "",
            "Servicos:",
        ]
        for item in detalhes["itens"]:
            linhas.append(f"- {item['servico_nome']} | R$ {item['preco']:.2f} | {item['duracao_min']} min")
        if ordem["observacoes"]:
            linhas.extend(["", f"Observacoes: {ordem['observacoes']}"])
        linhas.extend(["", "Historico:"])
        for evento in detalhes["historico"]:
            quando = datetime.fromisoformat(evento["criado_em"]).strftime("%d/%m/%Y %H:%M")
            linhas.append(f"- {quando} | {evento['status']} | {evento['descricao']}")
        if incluir_cliente and "cliente_nome" in ordem.keys():
            linhas.insert(1, f"Cliente: {ordem['cliente_nome']} ({ordem['cliente_email']})")
        return "\n".join(linhas)

    def mostrar_detalhe_ordem(self) -> None:
        selecionado = self.ordens_tree.selection()
        if not selecionado:
            return
        ordem_id = int(selecionado[0])
        ordens = buscar_ordens(self.cliente["id"]) if self.cliente else []
        ordem = next((item for item in ordens if item["id"] == ordem_id), None)
        if not ordem:
            return
        self.detalhe_text.configure(state="normal")
        self.detalhe_text.delete("1.0", tk.END)
        self.detalhe_text.insert("1.0", self.texto_detalhe_ordem(ordem))
        self.detalhe_text.configure(state="disabled")

    def mostrar_detalhe_ordem_adm(self) -> None:
        selecionado = self.adm_ordens_tree.selection()
        if not selecionado:
            return
        ordem_id = int(selecionado[0])
        ordem = next((item for item in buscar_todas_ordens() if item["id"] == ordem_id), None)
        if not ordem:
            return
        self.adm_detalhe_text.configure(state="normal")
        self.adm_detalhe_text.delete("1.0", tk.END)
        self.adm_detalhe_text.insert("1.0", self.texto_detalhe_ordem(ordem, incluir_cliente=True))
        self.adm_detalhe_text.configure(state="disabled")

    def salvar_perfil(self) -> None:
        if not self.cliente:
            return
        try:
            atualizar_cliente_gui(self.cliente["id"], self.perfil_telefone.get(), self.perfil_endereco.get(), self.perfil_senha.get())
            self.atualizar_tudo()
        except ValueError as exc:
            messagebox.showerror("Perfil", str(exc), parent=self)


def iniciar_interface() -> None:
    app = PetShopApp()
    app.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sistema Pet Shop")
    parser.add_argument("--cli", action="store_true", help="executa o modo terminal antigo")
    args = parser.parse_args()
    if args.cli:
        menu_principal()
    else:
        iniciar_interface()
