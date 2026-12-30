# OrganizaFotos (`LimpaDrive.py`)

Script em Python para varrer pastas e subpastas desorganizadas (como backups do Google Drive), consolidar arquivos por tipo e eliminar duplicatas exatas sem alterar ou apagar os dados originais.

## Principais Funcionalidades

* **Segurança total na origem:** Opera exclusivamente por meio de cópias. A pasta original permanece 100% intacta e inalterada.
* **Achatamento e triagem automática:**
  * **Imagens** (`.jpg`, `.jpeg`, `.png`, `.heic`, `.webp`, `.raw`, etc.): copiadas para a raiz da pasta de destino.
  * **Vídeos** (`.mp4`, `.mov`, `.avi`, `.mkv`, `.mpg`, etc.): separados automaticamente na subpasta `Videos/`.
  * **Outros arquivos** (`.pdf`, `.xlsx`, `.rar`, arquivos sem extensão, etc.): separados na subpasta `Outros/`.
  * **Lixo de sistema** (`Thumbs.db`, `desktop.ini`, `.DS_Store`): ignorado automaticamente.
* **Proteção contra sobrescrita:** Arquivos com o mesmo nome vindos de subpastas diferentes recebem sufixos numéricos (`_1`, `_2`) antes da verificação de conteúdo.
* **Desduplicação real por Hash (SHA-256):** Compara o conteúdo binário de cada arquivo dentro do destino, removendo cópias idênticas mesmo que tenham nomes diferentes.
* **Relatórios de auditoria:** Gera arquivos de log (`relatorio_duplicatas.txt`) detalhando o que foi removido e exibindo o resumo completo da operação no terminal.

## Pré-requisitos

* **Python 3.x** instalado.
* Nenhuma biblioteca externa necessária (utiliza apenas módulos nativos: `os`, `shutil`, `hashlib`, `pathlib`).

## Como Usar

1. Abra o arquivo `LimpaDrive.py` e configure os caminhos de origem e destino no início do script:
   ```python
   ORIGEM = Path(r"C:\Caminho\Para\Pasta_Original")
   DESTINO = Path(r"C:\Caminho\Para\Pasta_Destino")
   ```
2. Certifique-se de que a pasta de destino esteja vazia antes da execução.
3. No terminal, execute:
   ```bash
   python LimpaDrive.py
   ```
