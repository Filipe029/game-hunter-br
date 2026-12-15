"""Conexão com o banco: senha com caracteres especiais e senha fora dos logs."""

import pytest

from coletor import banco

BASE = "postgresql://postgres.ref:{}@aws-0-sa-east-1.pooler.supabase.com:5432/postgres"


@pytest.mark.parametrize("senha, esperada", [
    ("abc123", "abc123"),
    ("ab@c", "ab%40c"),
    ("a@b:c/d#e?f", "a%40b%3Ac%2Fd%23e%3Ff"),
    ("ab%40c", "ab%40c"),          # já codificada: não codifica de novo
])
def test_preparar_url_codifica_senha(senha, esperada):
    assert banco.preparar_url(BASE.format(senha)) == BASE.format(esperada)


@pytest.mark.parametrize("url", ["", "nao-e-url", "postgresql://host/db",
                                 "postgresql://usuario@host/db"])
def test_preparar_url_sem_senha_nao_muda(url):
    assert banco.preparar_url(url) == url


def test_ocultar_senha_em_todas_as_formas():
    url = BASE.format("ab@c")
    texto = 'host "ab@c" / ab%40c / c@aws'
    oculto = banco.ocultar_senha(texto, url)
    assert "ab@c" not in oculto and "ab%40c" not in oculto
    assert oculto.count("****") == 2


def test_conectar_sem_url():
    with pytest.raises(banco.ErroConexao, match="DATABASE_URL"):
        banco.conectar("")


def test_conectar_falha_sem_vazar_senha(monkeypatch):
    senha = "S3nh@Secreta"
    url = BASE.format(senha)

    def falhar(conninfo, **_):
        raise RuntimeError(f"could not connect: {conninfo} ({senha})")

    monkeypatch.setattr(banco.psycopg, "connect", falhar)
    with pytest.raises(banco.ErroConexao) as info:
        banco.conectar(url)
    assert senha not in str(info.value)
    assert "S3nh%40Secreta" not in str(info.value)
    assert info.value.__cause__ is None and info.value.__suppress_context__
