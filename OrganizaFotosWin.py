import hashlib
import os
import shutil
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

EXTENSOES_VIDEO = {
    ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".mpg", ".mpeg", ".3gp", ".m4v",
}

LIXO_SISTEMA = {"thumbs.db", "desktop.ini", ".ds_store"}

EXTENSOES = {
    ".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".gif", ".bmp", ".tif", ".tiff",
    ".webp", ".heic", ".heif", ".avif", ".raw", ".cr2", ".cr3", ".crw", ".nef",
    ".nrw", ".arw", ".srf", ".sr2", ".dng", ".orf", ".rw2", ".raf", ".pef",
    ".srw", ".x3f", ".3fr", ".erf", ".kdc", ".dcr", ".mrw", ".iiq", ".rwl",
}


def eh_imagem(caminho):
    return caminho.suffix.lower() in EXTENSOES


def copiar_sem_sobrescrever(origem, pasta_destino):
    destino = pasta_destino / origem.name
    contador = 1
    with open(origem, "rb") as entrada:
        while True:
            try:
                saida = open(destino, "xb")
                break
            except FileExistsError:
                destino = pasta_destino / f"{origem.stem}_{contador}{origem.suffix}"
                contador += 1
        try:
            with saida:
                shutil.copyfileobj(entrada, saida)
        except BaseException:
            destino.unlink(missing_ok=True)
            raise
    try:
        shutil.copystat(origem, destino)
    except OSError as erro:
        print(f"Aviso: não foi possível copiar as datas de {origem}: {erro}")
    return destino


def calcular_hash(caminho):
    sha = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            sha.update(bloco)
    return sha.hexdigest()


def gravar_relatorio(pasta_destino, nome, titulo, itens):
    linhas = [titulo, f"Total: {len(itens)}", ""] + itens
    with open(
        pasta_destino / nome, "w", encoding="utf-8-sig", errors="backslashreplace"
    ) as relatorio:
        relatorio.write("\n".join(linhas) + "\n")


def descrever_ignorado(caminho, motivo):
    extensao = caminho.suffix.lower() or "(sem extensão)"
    return f"{caminho.absolute()} | extensão: {extensao} | motivo: {motivo}"


def pasta_para(caminho, destino, pasta_videos, pasta_outros):
    if eh_imagem(caminho):
        return destino
    if caminho.suffix.lower() in EXTENSOES_VIDEO:
        return pasta_videos
    return pasta_outros


def listar_existentes(pasta, destino_raiz):
    return sorted(
        p for p in pasta.iterdir()
        if p.is_file() and (pasta != destino_raiz or eh_imagem(p))
    )


def executar_limpeza(origem: Path, destino: Path) -> str:
    if not origem.is_dir():
        raise FileNotFoundError(f"A pasta de origem não existe: {origem}")

    pasta_videos = destino / "Videos"
    pasta_outros = destino / "Outros"

    destinos = (destino, pasta_videos, pasta_outros)
    for pasta in destinos:
        pasta.mkdir(parents=True, exist_ok=True)

    erros = []
    ignorados = []
    lixo = 0
    origem_de = {}
    existentes = {pasta: listar_existentes(pasta, destino) for pasta in destinos}
    copiados = {pasta: [] for pasta in destinos}

    destino_real = destino.resolve()
    for pasta, subpastas, arquivos in os.walk(
        origem, onerror=lambda e: erros.append(str(e))
    ):
        subpastas[:] = sorted(
            s for s in subpastas if (Path(pasta) / s).resolve() != destino_real
        )
        for nome in sorted(arquivos):
            arq_origem = Path(pasta) / nome
            if nome.lower() in LIXO_SISTEMA:
                lixo += 1
                ignorados.append(descrever_ignorado(arq_origem, "lixo de sistema"))
                continue
            alvo = pasta_para(arq_origem, destino, pasta_videos, pasta_outros)
            try:
                copia = copiar_sem_sobrescrever(arq_origem, alvo)
                copiados[alvo].append(copia)
                origem_de[copia] = arq_origem
            except OSError as erro:
                erros.append(f"{arq_origem}: {erro}")
                ignorados.append(descrever_ignorado(arq_origem, "erro na cópia"))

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

    for nome, titulo, itens in (
        ("relatorio_ignorados.txt", "ARQUIVOS NÃO COPIADOS", ignorados),
        ("relatorio_duplicatas.txt", "DUPLICATAS REMOVIDAS", duplicatas),
    ):
        try:
            gravar_relatorio(destino, nome, titulo, itens)
        except OSError as erro:
            erros.append(f"{nome}: {erro}")

    total_copiados = sum(len(lista) for lista in copiados.values())
    resumo = [
        f"Arquivos copiados: {total_copiados}",
        f"Fotos únicas: {unicos[destino]}",
        f"Vídeos únicos: {unicos[pasta_videos]}",
        f"Outros arquivos únicos: {unicos[pasta_outros]}",
        f"Duplicatas removidas: {len(duplicatas)}",
        f"Lixo de sistema ignorado: {lixo}",
        f"Erros: {len(erros)}",
    ]
    if erros:
        resumo.append("\nDetalhes dos erros (veja os relatórios no destino):")
        for erro in erros[:5]:
            resumo.append(f"  - {erro}")
        if len(erros) > 5:
            resumo.append(f"  ... e mais {len(erros) - 5} erro(s).")

    return "\n".join(resumo)

class OrganizaFotosApp:

    def __init__(self, root):
        self.root = root
        self.root.title("OrganizaFotos - LimpaDrive")
        self.root.geometry("540x250")
        self.root.resizable(False, False)

        self.origem_var = tk.StringVar()
        self.destino_var = tk.StringVar()

        self._criar_widgets()

    def _criar_widgets(self):
        frame = ttk.Frame(self.root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Pasta de Origem (onde estão os arquivos):").pack(anchor="w")
        frame_origem = ttk.Frame(frame)
        frame_origem.pack(fill=tk.X, pady=(2, 12))

        ttk.Entry(frame_origem, textvariable=self.origem_var, state="readonly").pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8)
        )
        ttk.Button(
            frame_origem, text="Selecionar...", command=self.selecionar_origem
        ).pack(side=tk.RIGHT)

        ttk.Label(frame, text="Pasta de Destino (onde serão organizados):").pack(anchor="w")
        frame_destino = ttk.Frame(frame)
        frame_destino.pack(fill=tk.X, pady=(2, 18))

        ttk.Entry(frame_destino, textvariable=self.destino_var, state="readonly").pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8)
        )
        ttk.Button(
            frame_destino, text="Selecionar...", command=self.selecionar_destino
        ).pack(side=tk.RIGHT)

        self.btn_iniciar = ttk.Button(
            frame, text="Iniciar Organização", command=self.iniciar_processo
        )
        self.btn_iniciar.pack(pady=5, ipadx=15, ipady=4)

        self.status_label = ttk.Label(
            frame, text="Aguardando seleção das pastas...", foreground="#555555"
        )
        self.status_label.pack(pady=(10, 0))

    def selecionar_origem(self):
        pasta = filedialog.askdirectory(title="Selecione a Pasta de Origem")
        if pasta:
            self.origem_var.set(pasta)

    def selecionar_destino(self):
        pasta = filedialog.askdirectory(title="Selecione a Pasta de Destino")
        if pasta:
            self.destino_var.set(pasta)

    def iniciar_processo(self):
        origem = self.origem_var.get()
        destino = self.destino_var.get()

        if not origem or not destino:
            messagebox.showwarning(
                "Atenção", "Por favor, selecione as pastas de Origem e Destino."
            )
            return

        if Path(origem).resolve() == Path(destino).resolve():
            messagebox.showerror(
                "Erro", "A pasta de Destino não pode ser igual à de Origem."
            )
            return

        self.btn_iniciar.config(state="disabled")
        self.status_label.config(
            text="Copiando arquivos e calculando hashes SHA-256... Aguarde.",
            foreground="#0052cc",
        )

        thread = threading.Thread(
            target=self._executar_logica,
            args=(Path(origem), Path(destino)),
            daemon=True,
        )
        thread.start()

    def _executar_logica(self, origem_path, destino_path):
        try:
            resumo = executar_limpeza(origem_path, destino_path)
            self.root.after(0, lambda: self._finalizar_sucesso(resumo))
        except Exception as erro:
            self.root.after(0, lambda: self._finalizar_erro(str(erro)))

    def _finalizar_sucesso(self, resumo):
        self.btn_iniciar.config(state="normal")
        self.status_label.config(text="Concluído com sucesso!", foreground="#008000")
        messagebox.showinfo("Resumo da Organização", resumo)

    def _finalizar_erro(self, mensagem_erro):
        self.btn_iniciar.config(state="normal")
        self.status_label.config(text="Erro durante a execução.", foreground="#cc0000")
        messagebox.showerror("Erro", f"Ocorreu um problema:\n{mensagem_erro}")


if __name__ == "__main__":
    root = tk.Tk()
    app = OrganizaFotosApp(root)
    root.mainloop()

