# OrganizaFotos

Aplicativo desktop em Python com interface nativa do Windows (`tkinter`) para varrer pastas e subpastas desorganizadas, separar arquivos por categoria e remover duplicatas binárias exatas sem alterar os dados originais.

## O que o programa faz

- Preserva a origem: opera apenas por meio de cópias, mantendo a pasta original intacta.
- Separa por categorias:
  - Fotos (`.jpg`, `.jpeg`, `.png`, `.heic`, `.webp`, `.raw`, `.cr2`, `.nef`, etc.) vão para a raiz da pasta de destino.
  - Vídeos (`.mp4`, `.mov`, `.avi`, `.mkv`, etc.) vão para a subpasta `Videos/`.
  - Demais arquivos (`.pdf`, `.xlsx`, `.rar`, arquivos sem extensão, etc.) vão para a subpasta `Outros/`.
  - Lixo de sistema (`Thumbs.db`, `desktop.ini` e `.DS_Store`) é ignorado.
- Proteção contra sobrescrita: arquivos com o mesmo nome vindos de subpastas diferentes recebem sufixos numéricos (`_1`, `_2`, etc.) antes da verificação.
- Desduplicação via SHA-256: compara a assinatura binária dentro de cada pasta de destino e apaga cópias idênticas. Fotos visualmente parecidas mas com resolução ou compressão diferente são mantidas por segurança.
- Relatórios: salva na raiz do destino os arquivos `relatorio_duplicatas.txt` e `relatorio_ignorados.txt`.

## Pré-requisitos

- Python 3.x instalado no Windows.
- Nenhuma biblioteca externa é necessária (usa apenas módulos nativos: `tkinter`, `os`, `shutil`, `hashlib`, `pathlib` e `threading`).

## Como usar

1. Execute o arquivo `OrganizaFotosWin.py` pelo terminal, VS Code ou com dois cliques no Windows:
   ```bash
   python OrganizaFotosWin.py
   ```
2. Clique em "Selecionar..." para escolher a Pasta de Origem e a Pasta de Destino.
3. Clique em "Iniciar Organização" e aguarde a janela com o resumo final.
