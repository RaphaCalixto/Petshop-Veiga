# Sistema Pet Shop (Python + SQLite + Tkinter)

Este projeto e um sistema de Pet Shop em Python com interface visual em Tkinter e persistencia em banco de dados SQLite. O modo antigo de terminal continua disponivel para testes.

## O que o sistema faz

- Cadastro de cliente (nome, CPF, email, telefone, endereco e senha).
- Login do cliente.
- Cadastro de pets vinculados ao cliente.
- Solicitacao de servicos (banho, tosa, limpeza, etc).
- Geracao e acompanhamento de OS/pedido.
- Visualizacao de historico da ordem.
- Atualizacao de dados do cliente.
- Painel ADM para visualizar todos os pets e todos os agendamentos.

## Tecnologias usadas

- Python 3
- Tkinter (`tkinter` da biblioteca padrao)
- SQLite (`sqlite3` da biblioteca padrao)
- Banco local em arquivo: `petshop.db`

## Como executar

No terminal, dentro da pasta do projeto:

```powershell
python sistema.py
```

Isso abre a interface visual com telas de login, cadastro, pets, agendamento, pedidos e perfil.

Ao iniciar, o sistema tambem cria um usuario administrador padrao:

- Email: `adm@petshop.com`
- Senha: `admin123`

Ao entrar com esse usuario, a aba `ADM` mostra todos os pets e agendamentos de todos os usuarios.

Para executar o modo terminal antigo:

```powershell
python sistema.py --cli
```

Ao iniciar, o sistema chama `inicializar_banco()` e cria as tabelas automaticamente caso nao existam.

## Banco de dados: como funciona

O banco e local (arquivo `petshop.db`) e relacional.

### Tabelas principais

1. `clientes`
- Guarda dados do usuario.
- Campos principais: `nome`, `cpf`, `email`, `telefone`, `endereco`, `senha_hash`, `tipo`.
- `cpf` e `email` sao unicos.
- `tipo` diferencia cliente comum (`cliente`) e administrador (`adm`).

2. `pets`
- Guarda os pets de cada cliente.
- Relacao: `cliente_id -> clientes.id`.
- Campos: nome, especie, raca, idade, peso, alergias e observacoes.

3. `ordens_servico`
- Cabecalho da OS/pedido.
- Relacoes: `cliente_id -> clientes.id`, `pet_id -> pets.id`.
- Campos importantes: `codigo` (unico), `data_agendada`, `valor_total`, `duracao_estimada_min`, `status_manual`.

4. `ordem_itens`
- Itens de servico dentro de cada OS.
- Relacao: `ordem_id -> ordens_servico.id`.
- Exemplo: Banho + Tosa na mesma OS.

5. `ordem_historico`
- Eventos/status registrados da OS ao longo do tempo.
- Relacao: `ordem_id -> ordens_servico.id`.

### Relacionamentos (resumo)

- Um `cliente` pode ter varios `pets`.
- Um `cliente` pode ter varias `ordens_servico`.
- Uma `ordem_servico` pertence a um `pet`.
- Uma `ordem_servico` pode ter varios `ordem_itens`.
- Uma `ordem_servico` pode ter varios eventos em `ordem_historico`.

### Parte de codigo do schema (trecho)

```python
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
```

Esse padrao se repete para as outras tabelas dentro de `inicializar_banco()`.

## Partes mais importantes do codigo

### 1) Inicializacao do banco

Funcao: `inicializar_banco()`
- Cria todas as tabelas caso ainda nao existam.
- Garante que o sistema possa rodar sem setup manual de SQL.

### 2) Seguranca de senha

Funcao: `hash_senha(senha)`
- A senha nao e salva em texto puro.
- O sistema salva um hash SHA-256 no campo `senha_hash`.

Trecho:

```python
def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()
```

### 3) Cadastro e login de cliente

Funcoes: `cadastrar_cliente()` e `login_cliente()`
- Cadastro valida CPF/email e impede duplicidade.
- Login compara o hash da senha digitada com o hash salvo.

### 4) Solicitacao de servico e geracao de OS

Funcao: `solicitar_servico(cliente_id)`
- Cliente escolhe o pet e os servicos.
- Sistema calcula `valor_total` e `duracao_estimada_min`.
- Gera codigo unico da OS.
- Salva cabecalho da OS em `ordens_servico`.
- Salva cada servico em `ordem_itens`.
- Registra evento inicial em `ordem_historico`.

### 5) Acompanhamento de OS/pedido

Funcoes: `acompanhar_ordens(cliente_id)` e `status_automatico(ordem)`
- Lista OS do cliente com status.
- Exibe detalhes (itens, total, observacoes e historico).
- `status_automatico` calcula etapa da OS conforme horario agendado e duracao.

### 6) Atualizacao de dados do cliente

Funcao: `atualizar_dados_cliente(cliente_id)`
- Permite atualizar telefone/endereco.
- Permite trocar senha (novamente salvando hash).

## Fluxo principal do sistema

1. `menu_principal()`
2. Cadastro ou login
3. `menu_cliente()`
4. Acoes de pet/servicos/OS
5. Dados persistidos em `petshop.db`

## Arquivos do projeto

- `sistema.py`: codigo principal.
- `petshop.db`: banco SQLite local (criado automaticamente).
- `smoke_test.py`: teste simples do fluxo principal no modo terminal.
- `README.md`: esta documentacao.

## Observacoes importantes

- A interface visual usa Tkinter, entao nao precisa instalar pacotes externos.
- O modo CLI foi mantido com `python sistema.py --cli`.
- Como usa SQLite local, os dados ficam no proprio computador.
- Se apagar `petshop.db`, os dados cadastrados serao perdidos.
