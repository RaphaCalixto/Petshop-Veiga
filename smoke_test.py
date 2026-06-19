import builtins
import os
from contextlib import contextmanager


@contextmanager
def patch_input(respostas):
    it = iter(respostas)
    original = builtins.input

    def fake_input(prompt=""):
        try:
            return next(it)
        except StopIteration as exc:
            raise RuntimeError(f"Sem resposta para prompt: {prompt!r}") from exc

    builtins.input = fake_input
    try:
        yield
    finally:
        builtins.input = original


@contextmanager
def patch_getpass(modulo, respostas):
    it = iter(respostas)
    original = modulo.getpass

    def fake_getpass(prompt="Password: "):
        try:
            return next(it)
        except StopIteration as exc:
            raise RuntimeError(f"Sem resposta para getpass prompt: {prompt!r}") from exc

    modulo.getpass = fake_getpass
    try:
        yield
    finally:
        modulo.getpass = original


def main() -> int:
    import sistema

    # Usa um DB isolado para não conflitar com CPF/email únicos do arquivo real.
    sistema.DB_FILE = "petshop_smoke.db"
    if os.path.exists(sistema.DB_FILE):
        os.remove(sistema.DB_FILE)

    sistema.inicializar_banco()

    # Cadastro de cliente + login + pet + OS + listagem
    inputs = [
        # cadastrar_cliente()
        "Cliente Smoke",
        "12345678901",
        "smoke@example.com",
        "11999999999",
        "Rua Teste, 123",
        # login_cliente()
        "smoke@example.com",
        # cadastrar_pet()
        "Rex",
        "cao",
        "vira-lata",
        "3",
        "12,5",
        "",
        "",
        # solicitar_servico(): escolher_pet() -> input_int
        "1",
        # selecionar serviços
        "1,2",
        # data/hora agendada: Enter => padrao
        "",
        # observacoes
        "",
        # acompanhar_ordens(): Enter => voltar
        "",
    ]

    senhas = [
        # cadastrar_cliente(): senha + confirmacao
        "abcd",
        "abcd",
        # login_cliente(): senha
        "abcd",
    ]

    with patch_input(inputs), patch_getpass(sistema, senhas):
        sistema.cadastrar_cliente()
        cliente = sistema.login_cliente()
        assert cliente, "Login deveria retornar cliente"
        sistema.cadastrar_pet(cliente["id"])
        sistema.solicitar_servico(cliente["id"])
        sistema.acompanhar_ordens(cliente["id"])

    # Verificações mínimas no banco
    with sistema.conectar_db() as conn:
        clientes = conn.execute("SELECT COUNT(*) FROM clientes WHERE tipo = 'cliente';").fetchone()[0]
        pets = conn.execute("SELECT COUNT(*) FROM pets;").fetchone()[0]
        ordens = conn.execute("SELECT COUNT(*) FROM ordens_servico;").fetchone()[0]
        itens = conn.execute("SELECT COUNT(*) FROM ordem_itens;").fetchone()[0]
        hist = conn.execute("SELECT COUNT(*) FROM ordem_historico;").fetchone()[0]

    assert clientes == 1, f"Esperado 1 cliente, veio {clientes}"
    assert pets == 1, f"Esperado 1 pet, veio {pets}"
    assert ordens == 1, f"Esperado 1 OS, veio {ordens}"
    assert itens >= 1, f"Esperado >=1 item, veio {itens}"
    assert hist >= 1, f"Esperado >=1 historico, veio {hist}"

    print("\nSMOKE OK: fluxo principal executado e dados gravados em petshop_smoke.db")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
