# Pintura por Números

Aplicativo para transformar qualquer imagem em uma tela de **pintura por números**, com **paleta de cores identificada** (nome da cor, HEX, RGB, CMYK, mistura para pintura manual com Ciano/Magenta/Amarelo/Preto/Branco e porcentagem de área).

O projeto inclui:

- **Aplicativo web (Streamlit)** para uso direto no navegador. https://paint-by-numbers1.streamlit.app/#mapa-de-paleta-imagem
- **CLI (linha de comando)** para gerar arquivos localmente.
- Geração de **tela numerada**, **imagem quantizada**, **paleta identificada** e **camadas separadas por cor** (PNG/SVG, compatível com corte CNC/laser).

## Funcionalidades

- Quantização de cores com **K-Means**.
- Geração de contornos e numeração das regiões.
- Identificação da paleta com:
  - Número da cor
  - Nome aproximado da cor (PT-BR)
  - Código HEX
  - Valores RGB
  - Valores CMYK (%)
  - Mistura para pintura manual: Ciano, Magenta, Amarelo, Preto e Branco (%)
  - Quantidade estimada em ml por cor e por componente (C/M/Y/P/B), conforme dimensão física e tinta total
  - Percentual de área na imagem
- Suporte a dimensões físicas da pintura em cm (até **500 x 500 cm / 5m x 5m**), formatos retangulares e quadrados.
- Recálculo automático de **altura**, **área**, **resolução (DPI/px)** e **tinta acrílica estimada (ml)** ao alterar dimensões/parâmetros.
- Exportação de resultados em PNG e paleta em CSV (no app Streamlit).
- **Camadas separadas por cor** (mapa de camadas/topográfico), com download por camada em **PNG** e **SVG vetorial** (dimensões físicas em mm para CNC/laser).

### Recursos incorporados do projeto de Marcelo Claro

| Recurso | Como usar |
| --- | --- |
| Volume fixo de tinta por cor | Em **Preparo da tinta acrílica**, escolha **Volume fixo por cor**. Para oito cores de 25 ml, o preparo total é de 200 ml. A tabela, o CSV, a paleta PNG e o PDF usam a mesma receita de cinco componentes. |
| Cor dominante e leitura artística | A cor dominante é a que ocupa mais pixels. Ative **Incluir leitura artística das cores** para consultar, por número, o tom de referência mais próximo entre 30 cores do catálogo, os temas de composição e as leituras do artista. |
| Controle em pixels e DPI de origem | Selecione **Definir em pixels** para escolher o maior lado da imagem gerada. A prévia da foto informa suas dimensões e o DPI gravado no arquivo, quando disponível. |
| Guia A4 para impressão | Em **Downloads**, clique em **Preparar relatório PDF**. O guia reúne original e referência colorida, molde numerado em página própria, paleta e dosagens. A leitura artística entra quando selecionada. O molde é ajustado à página A4. |
| Exportação JPEG | Em **Downloads**, selecione **JPEG** para baixar a tela ou a imagem quantizada nesse formato. Para conservar as linhas sem perdas, selecione **PNG**. |

O seletor aceita de 1 a 100 cores. Apenas tons presentes na imagem quantizada recebem número e tinta. Os rótulos são posicionados onde os algarismos cabem dentro de cada região. A galeria permite abrir uma camada específica ou todas. Alterar a dosagem, o formato de download ou a leitura artística aproveita a pintura já gerada.

As referências RGB e a proposta de leitura simbólica vêm do catálogo de Marcelo Claro Laranjeira. Os temas descrevem possibilidades de interpretação da obra. [Projeto de origem](https://github.com/MarceloClaro/App_de_Pintura_-por_N-meros_com_K-Means/tree/202747ba3fe3d3fb42d4f13386afebad0f125f2b)

## Execução local (recomendado)

> Se o Streamlit Community Cloud estiver lento ou com limite de recursos, execute localmente para usar a CPU da sua máquina.

### Windows + WSL (atalho na Área de Trabalho)

1. Clone o repositório no WSL:
   ```bash
   git clone https://github.com/MarceloClaro/paint-by-numbers-1.git
   cd paint-by-numbers-1
   ```
2. Dê permissão ao launcher (uma vez):
   ```bash
   chmod +x iniciar_no_wsl.sh
   ```
3. Crie um atalho na Área de Trabalho do Windows (PowerShell):
   ```powershell
   $desktop = [Environment]::GetFolderPath('Desktop')
   $bat = Join-Path $desktop "Pintura por Numeros (WSL).bat"
   @"
   @echo off
   title Pintura por Numeros - WSL
   echo Iniciando Pintura por Numeros no WSL...
   wsl.exe -d Ubuntu --cd /home/marceloclaro/paint-by-numbers-1 bash -lc "./iniciar_no_wsl.sh"
   if errorlevel 1 (
     echo.
     echo Ocorreu um erro ao iniciar o app.
     pause
   )
   "@ | Set-Content -Path $bat -Encoding ASCII
   ```
4. **Dê duplo clique** em `Pintura por Numeros (WSL).bat` na Área de Trabalho.
5. Na primeira execução, o script cria `.venv-wsl`, instala dependências e inicia em `http://localhost:8501`.

Pré-requisito no WSL (Ubuntu):
```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
```

### Windows (PowerShell, sem WSL)

```powershell
git clone https://github.com/MarceloClaro/paint-by-numbers-1.git
cd paint-by-numbers-1
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run streamlit_app.py
```

### Linux/macOS

```bash
git clone https://github.com/MarceloClaro/paint-by-numbers-1.git
cd paint-by-numbers-1
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Abra o endereço exibido pelo Streamlit (normalmente `http://localhost:8501`).

## Vídeo: como rodar localmente

Vídeo explicativo com **narração masculina** (`pt-BR-AntonioNeural`): [`docs/como-rodar-localmente.mp4`](docs/como-rodar-localmente.mp4)

Roteiro completo (cenas, texto na tela e narração): [`docs/roteiro-como-rodar-localmente.md`](docs/roteiro-como-rodar-localmente.md)

### Roteiro rápido (clonar, instalar e executar)

1. **Pré-requisito no WSL (Ubuntu):**
   ```bash
   sudo apt update && sudo apt install -y python3 python3-venv python3-pip
   ```
2. **Clonar do GitHub:**
   ```bash
   git clone https://github.com/MarceloClaro/paint-by-numbers-1.git
   cd paint-by-numbers-1
   chmod +x iniciar_no_wsl.sh
   ```
3. **Criar atalho na Área de Trabalho do Windows:** salve `Pintura por Numeros (WSL).bat` com:
   ```bat
   @echo off
   title Pintura por Numeros - WSL
   echo Iniciando Pintura por Numeros no WSL...
   wsl.exe -d Ubuntu --cd /home/marceloclaro/paint-by-numbers-1 bash -lc "./iniciar_no_wsl.sh"
   if errorlevel 1 (
     echo.
     echo Ocorreu um erro ao iniciar o app.
     pause
   )
   ```
4. **Executar:** dê duplo clique no `.bat`. Na primeira execução, o script cria `.venv-wsl`, instala dependências e abre `http://localhost:8501`. Para encerrar, use `Ctrl+C` ou feche a janela.

## Execução local (CLI)

```bash
pip install -r requirements.txt
python run.py inputs/sua_imagem.jpg 12 --saida ./outputs --largura-cm 120 --dpi 150 --cobertura-ml-m2 150 --demoas 1
```

Exemplos:

```bash
# 12 cores, tela 120 cm de largura, altura proporcional, 150 DPI
python run.py inputs/foto.jpg 12 --saida ./outputs --largura-cm 120 --dpi 150

# 20 cores, tela retangular 120x90 cm, 2 demãos
python run.py inputs/foto.jpg 20 --largura-cm 120 --altura-cm 90 --cobertura-ml-m2 150 --demoas 2

# Usando tamanho em pixels (modo legado)
python run.py inputs/foto.jpg 16 --tamanho 4000 --saida ./outputs

# Preparar 25 ml para cada cor e gerar o guia A4 com a leitura artística
python run.py inputs/paysage.jpg 8 --tamanho 800 --ml-por-cor 25 --pdf --leitura-artistica
```

Argumentos:

- `caminho`: caminho da imagem de entrada.
- `cores`: número de cores desejadas.
- `--plot`: `true/false` para exibir gráficos.
- `--salvar`: `true/false` para salvar arquivos.
- `--tamanho`: maior dimensão da imagem de saída em pixels (padrão: 4000).
- `--saida`: pasta de saída (padrão: `./outputs`).
- `--largura-cm`: largura física da pintura em cm (até 500).
- `--altura-cm`: altura física da pintura em cm (até 500; se omitida, calcula pela proporção).
- `--tinta-ml`: tinta total estimada em ml (se omitida e houver dimensões, calcula automaticamente pela cobertura).
- `--ml-por-cor` prepara o mesmo volume para cada cor gerada. Escolha esse modo ou `--tinta-ml`.
- `--pdf` grava o guia A4 na pasta de saída.
- `--leitura-artistica` exibe os temas do catálogo no terminal e os inclui no PDF quando solicitado.
- `--dpi`: resolução usada para calcular pixels a partir do tamanho físico (padrão: 150).
- `--cobertura-ml-m2`: cobertura acrílica em ml/m² por demão (padrão: 150).
- `--demoas`: número de demãos (padrão: 1).

### Testes

Com as dependências do projeto instaladas, execute:

```bash
python -m pip install pypdf
python -m unittest discover -s tests -v
```

## Deploy no Streamlit Community Cloud

O repositório está preparado para [Streamlit Community Cloud](https://share.streamlit.io/new), mas o plano gratuito pode aplicar limites de CPU/memória. Para cargas maiores, prefira execução local.

1. Faça fork/importe este repositório no GitHub.
2. Acesse [share.streamlit.io/new](https://share.streamlit.io/new).
3. Selecione o repositório e a branch.
4. Defina o arquivo principal como `streamlit_app.py`.
5. Clique em **Deploy**.

## Saídas geradas

- `*-resultado.png`: imagem quantizada (resultado esperado).
- `*-tela.png`: tela de pintura por números.
- `*-paleta.png`: paleta de cores identificada.
- `*-paleta.csv`: paleta com cores, mistura CMYKW, ml por componente e dimensões.
- `*-camada-NN.png` / `*-camada-NN.svg`: camadas separadas por cor (SVG com dimensões físicas em mm para CNC/laser).
- `*-guia.pdf` reúne a referência de cores, o molde e as receitas de tinta.

## Estrutura

```text
.
├── canvas.py                 # Lógica de processamento e identificação da paleta
├── streamlit_app.py          # Aplicativo web Streamlit
├── run.py                    # Interface de linha de comando
├── iniciar_no_wsl.sh         # Launcher para WSL (cria venv e inicia app)
├── requirements.txt          # Dependências Python
├── packages.txt              # Pacotes de sistema (Streamlit Cloud)
├── runtime.txt               # Versão Python para Cloud
├── .python-version           # Versão Python
├── docs/                     # Vídeo, roteiro e documentação
├── inputs/                   # Imagens de exemplo
└── outputs/                  # Resultados gerados
```

## Licença

Este projeto está licenciado sob a licença GPL-3.0. Veja o arquivo [LICENSE](LICENSE).
