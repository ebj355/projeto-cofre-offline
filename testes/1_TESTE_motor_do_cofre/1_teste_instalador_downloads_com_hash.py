"""Lacuna L4 (RED_BLUE_LACUNAS_DO_COFRE.md): TUDO o que o instalador baixa para montar o cofre tem versão fixa e hash.

Lê o instalar_cofre.ps1 como texto (não roda nada) e confere:
1) cada pacote das listas de requisitos tem versão exata (==) e pelo menos um --hash=sha256 de 64 caracteres;
2) todo pip install/download usa --require-hashes;
3) o único download direto (Invoke-WebRequest) é o instalador do Python em python.org, e ele é conferido por SHA-256
   e pela assinatura da Python Software Foundation antes de rodar;
4) o python.exe usado (inclusive o que veio pelo winget ou já estava no PC) tem a assinatura conferida;
5) o compilador (Nuitka) e o Zig estão nas listas com hash; os pacotes usados ficam registrados no log;
6) os SEIS fontes do cofre entram no hash combinado e na pasta de compilação.
"""
import os
import re
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
texto = open(os.path.join(RAIZ, "instalar_cofre.ps1"), encoding="utf-8-sig").read()
falhas = []


def ok(cond, nome):
    print(("[OK]     " if cond else "[FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


blocos = re.findall(r"@'\r?\n((?:(?!'@).)*?)\r?\n'@ \| Set-Content -Path \$req\w+", texto, re.S)
linhas = [lin.strip() for b in blocos for lin in b.splitlines() if lin.strip() and not lin.strip().startswith("#")]
ok(len(blocos) >= 4 and len(linhas) >= 10, f"listas de requisitos encontradas ({len(blocos)} listas, {len(linhas)} pacotes)")
ruins = [lin.split()[0] for lin in linhas
         if not re.match(r"^[A-Za-z0-9_.\-]+==[0-9A-Za-z.]+(\s+--hash=sha256:[0-9a-f]{64})+(\s+#.*)?$", lin)]
ok(not ruins, f"todo pacote tem versão exata e SHA-256 ({ruins[:3]})")
nomes = {lin.split("==")[0].lower() for lin in linhas}
ok({"nuitka", "ziglang", "cryptography", "pillow", "openpyxl"} <= nomes, "compilador (Nuitka), Zig e bibliotecas do cofre na lista com hash")

pips = re.findall(r"-m['\",\s]+pip['\",\s]+(?:install|download)[^\n]*", texto)
ok(pips and all("--require-hashes" in p or "--dry-run" in p for p in pips), f"todo pip install/download exige hash ({len(pips)} chamadas)")

downloads = re.findall(r"Invoke-WebRequest\s+-Uri\s+(\$\w+)", texto)
ok(len(downloads) == 1, "um único download direto (o instalador do Python)")
ok(re.search(r'\$url = "https://www\.python\.org/ftp/python/', texto) is not None, "o download direto vem de python.org (https)")
trecho = texto[texto.find("Invoke-WebRequest"):texto.find("Invoke-WebRequest") + 2500]
ok("Get-FileHash" in trecho and "Get-AuthenticodeSignature" in trecho and "Python Software Foundation" in trecho,
   "o instalador baixado é conferido por SHA-256 e assinatura da PSF antes de rodar")
ok(re.search(r"Get-AuthenticodeSignature -LiteralPath \$python", texto) is not None,
   "o python.exe usado (também o do winget ou o que já existia) tem a assinatura conferida")
ok("pacote usado:" in texto, "os pacotes usados (versão + SHA-256) ficam registrados no log de cada compilação")

for modulo in ("cofre_senhas.py", "icones_marcas.py", "fotos_cofre.py", "fotos_validador.py", "processo_isolado.py",
               "planilha_segura.py"):
    ok(f"'{modulo}'" in texto, f"{modulo} entra na conferência e na pasta de compilação")
for modulo in ("fotos_cofre", "fotos_validador", "processo_isolado", "planilha_segura"):
    ok(f"--include-module={modulo}" in texto, f"{modulo} embutido no .exe (--include-module)")

print()
print("FALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
