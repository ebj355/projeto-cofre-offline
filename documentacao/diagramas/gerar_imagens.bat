@echo off
rem Regera as imagens (PNG e SVG) a partir dos arquivos .dot da pasta fontes.
rem Precisa do Graphviz instalado (comando "dot"). Só quem edita os diagramas precisa disto: as imagens prontas ja estao na pasta imagens.
cd /d "%~dp0"
if not exist imagens mkdir imagens
for %%f in (fontes\*.dot) do (
  dot -Tpng -Gdpi=130 "%%f" -o "imagens\%%~nf.png"
  dot -Tsvg "%%f" -o "imagens\%%~nf.svg"
)
echo Imagens regeradas em %~dp0imagens
pause
