"""Faz a triagem de todos os arquivos de C:\\Fotos (e subpastas):
  fotos  -> raiz de C:\\Fotos2
  vídeos -> C:\\Fotos2\\Videos
  demais -> C:\\Fotos2\\Outros
  lixo de sistema não é copiado.
Depois remove, dentro de cada destino, as cópias idênticas (SHA-256).
A pasta de origem nunca é alterada."""

import hashlib
import os
import shutil
from pathlib import Path

ORIGEM = Path(r"C:\Fotos")
DESTINO = Path(r"C:\Fotos2")

PASTA_VIDEOS = DESTINO / "Videos"
PASTA_OUTROS = DESTINO / "Outros"

EXTENSOES_VIDEO = {
    ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".mpg", ".mpeg", ".3gp", ".m4v",
}
# em minúsculas: a comparação ignora maiúsculas
LIXO_SISTEMA = {"thumbs.db", "desktop.ini", ".ds_store"}

EXTENSOES = {
    ".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".gif", ".bmp", ".tif", ".tiff",
    ".webp", ".heic", ".heif", ".avif",
    # formatos RAW de câmeras
    ".raw", ".cr2", ".cr3", ".crw", ".nef", ".nrw", ".arw", ".srf", ".sr2",
    ".dng", ".orf", ".rw2", ".raf", ".pef", ".srw", ".x3f", ".3fr", ".erf",
    ".kdc", ".dcr", ".mrw", ".iiq", ".rwl",
}


def eh_imagem(caminho):
    return caminho.suffix.lower() in EXTENSOES


def copiar_sem_sobrescrever(origem, pasta_destino):
    """Copia para a pasta indicada, usando _1, _2... se o nome já existir."""
    destino = pasta_destino / origem.name
    contador = 1
    with open(origem, "rb") as entrada:
        while True:
            try:
                saida = open(destino, "xb")  # "x" falha se o arquivo existir
                break
            except FileExistsError:
                destino = pasta_destino / f"{origem.stem}_{contador}{origem.suffix}"
                contador += 1
        try:
            with saida:
                shutil.copyfileobj(entrada, saida)
        except BaseException:
            destino.unlink(missing_ok=True)  # não deixa cópia pela metade
            raise
    try:
        shutil.copystat(origem, destino)  # preserva a data de modificação
    except OSError as erro:
        print(f"Aviso: não foi possível copiar as datas de {origem}: {erro}")
    return destino


def calcular_hash(caminho):
    sha = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            sha.update(bloco)
    return sha.hexdigest()


def gravar_relatorio(nome, titulo, itens):
    """Grava o relatório no destino (substitui o da execução anterior)."""
    linhas = [titulo, f"Total: {len(itens)}", ""] + itens
    # utf-8-sig: acentos aparecem corretamente no Bloco de Notas
    with open(DESTINO / nome, "w", encoding="utf-8-sig",
              errors="backslashreplace") as relatorio:
        relatorio.write("\n".join(linhas) + "\n")


def descrever_ignorado(caminho, motivo):
    extensao = caminho.suffix.lower() or "(sem extensão)"
    return f"{caminho.absolute()} | extensão: {extensao} | motivo: {motivo}"


def pasta_para(caminho):
    if eh_imagem(caminho):
        return DESTINO
    if caminho.suffix.lower() in EXTENSOES_VIDEO:
        return PASTA_VIDEOS
    return PASTA_OUTROS


def listar_existentes(pasta):
    """Arquivos que já estavam no destino. Na raiz, só as imagens contam
    (assim os relatórios nunca são apagados)."""
    return sorted(
        p for p in pasta.iterdir()
        if p.is_file() and (pasta != DESTINO or eh_imagem(p))
    )


def main():
    if not ORIGEM.is_dir():
        print(f"A pasta de origem não existe: {ORIGEM}")
        return
    destinos = (DESTINO, PASTA_VIDEOS, PASTA_OUTROS)
    for pasta in destinos:
        pasta.mkdir(parents=True, exist_ok=True)

    erros = []
    ignorados = []
    lixo = 0
    origem_de = {}   # cópia no destino -> arquivo de origem
    existentes = {pasta: listar_existentes(pasta) for pasta in destinos}
    copiados = {pasta: [] for pasta in destinos}

    # 1) Triagem e cópia
    destino_real = DESTINO.resolve()
    for pasta, subpastas, arquivos in os.walk(
        ORIGEM, onerror=lambda e: erros.append(str(e))
    ):
        # ignora o destino, caso esteja dentro da origem
        subpastas[:] = sorted(
            s for s in subpastas if (Path(pasta) / s).resolve() != destino_real
        )
        for nome in sorted(arquivos):
            origem = Path(pasta) / nome
            if nome.lower() in LIXO_SISTEMA:
                lixo += 1
                ignorados.append(descrever_ignorado(origem, "lixo de sistema"))
                continue
            alvo = pasta_para(origem)
            try:
                copia = copiar_sem_sobrescrever(origem, alvo)
                copiados[alvo].append(copia)
                origem_de[copia] = origem
            except OSError as erro:
                erros.append(f"{origem}: {erro}")
                ignorados.append(descrever_ignorado(origem, "erro na cópia"))

    # 2) Remoção de duplicatas, separadamente em cada destino
    duplicatas = []
    unicos = {}
    for pasta in destinos:
        vistos = {}
        for arquivo in existentes[pasta] + copiados[pasta]:
            try:
                assinatura = calcular_hash(arquivo)
                if assinatura in vistos:
                    arquivo.unlink()
                    mantido = vistos[assinatura]
                    duplicatas.append(
                        f"Apagado: {arquivo}\n"
                        f"  veio de: {origem_de.get(arquivo, 'já estava no destino')}\n"
                        f"Mantido: {mantido}\n"
                        f"  veio de: {origem_de.get(mantido, 'já estava no destino')}\n"
                    )
                else:
                    vistos[assinatura] = arquivo
            except OSError as erro:
                erros.append(f"{arquivo}: {erro}")
        unicos[pasta] = len(vistos)

    # 3) Relatórios
    for nome, titulo, itens in (
        ("relatorio_ignorados.txt", "ARQUIVOS NÃO COPIADOS", ignorados),
        ("relatorio_duplicatas.txt", "DUPLICATAS REMOVIDAS", duplicatas),
    ):
        try:
            gravar_relatorio(nome, titulo, itens)
        except OSError as erro:
            erros.append(f"{nome}: {erro}")

    # 4) Resumo
    total_copiados = sum(len(lista) for lista in copiados.values())
    print("\n===== RESUMO =====")
    print(f"Arquivos copiados:        {total_copiados}")
    print(f"Fotos únicas:             {unicos[DESTINO]}")
    print(f"Vídeos únicos:            {unicos[PASTA_VIDEOS]}")
    print(f"Outros arquivos únicos:   {unicos[PASTA_OUTROS]}")
    print(f"Duplicatas removidas:     {len(duplicatas)}")
    print(f"Lixo de sistema ignorado: {lixo}")
    print(f"Erros:                    {len(erros)}")
    for erro in erros:
        print(f"  - {erro}")


if __name__ == "__main__":
    main()
    input("\nPressione Enter para sair...")