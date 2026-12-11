"""Planilha de importação blindada (PLANO_BLINDAGEM_PLANILHA.md, ataques P1 a P17 do ANALISE_RED_BLUE.md).

Duas metades:
1) SELO v2 (roda no processo do cofre, o único que tem o segredo):
   - o segredo do selo são 32 bytes aleatórios guardados DENTRO do cofre cifrado (meta["selo"]): não fica no .exe, no
     cabeçalho do cofre.dat nem na planilha. Cópia do cofre.dat sem a senha não fabrica selo (achado P1);
   - cada modelo baixado ganha um id próprio; a chave do selo daquele modelo é HKDF(segredo, sal=id do modelo);
   - o MAC usa codificação canônica (cada campo com o tamanho na frente) e formato conferido de cada campo (P4);
   - o "esqueleto" cobre TODAS as abas com o estado de cada uma e os títulos das colunas (P2);
   - o cofre registra os modelos que emitiu (máx. 20): validade de 30 dias e USO ÚNICO (P3). Selo v1 é recusado.
2) LEITURA (roda no PROCESSO SEPARADO, ver processo_isolado.py, que não recebe o segredo):
   - lista de NOMES EXATOS permitidos dentro do .xlsx; nomes repetidos, bytes extras e partes de macro recusados (P5, P6);
   - qualquer célula com fórmula é recusada (P7); só a aba "Senhas" é lida; aba fora do modelo = recusa (P2);
   - devolve só TEXTO: as linhas da aba Senhas, os campos do selo e o esqueleto observado.
Este módulo não importa o cofre_senhas.py.
"""
import datetime
import hashlib
import hmac
import io
import json
import re
import secrets

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

VERSAO_SELO = "2"
MARCA_SELO = "COFRE-SELO-V2"
MARCA_SELO_V1 = "COFRE-SELO-V1"
ABA_SELO = "_selo_cofre"
ABAS_DO_MODELO = ("Leia-me", "Senhas", "Listas")
ABA_DADOS = "Senhas"
TAM_SEGREDO = 32
VALIDADE_DIAS = 30
MAX_MODELOS = 20
MAX_LINHAS = 20000                     # mesmo limite do cofre (LIMITE_LINHAS)
MAX_COLUNAS = 60
MAX_CELULA = 20000
MAX_RESPOSTA = 64 * 1024 * 1024
_INFO = b"cofre-selo-planilha-v2"
_HEX32 = re.compile(r"^[0-9a-f]{32}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

# Partes que podem existir dentro do .xlsx (o modelo do cofre e o mesmo arquivo regravado pelo Excel ou LibreOffice).
# Qualquer outro nome é recusado, mesmo terminando em .xml (macrosheets, customUI, queryTables, pivotCaches...).
_NOMES_EXATOS = frozenset({
    "[Content_Types].xml", "_rels/.rels", "docProps/app.xml", "docProps/core.xml", "docProps/custom.xml",
    "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml", "xl/theme/theme1.xml",
    "xl/sharedStrings.xml", "xl/calcChain.xml",
})
_NOMES_PADRAO = (
    re.compile(r"^xl/worksheets/sheet\d{1,2}\.xml$"),
    re.compile(r"^xl/worksheets/_rels/sheet\d{1,2}\.xml\.rels$"),
    re.compile(r"^xl/comments\d{0,2}\.xml$"),
    re.compile(r"^xl/comments/comment\d{1,2}\.xml$"),
    re.compile(r"^xl/drawings/(?:commentsDrawing|vmlDrawing)\d{1,2}\.vml$"),
    re.compile(r"^xl/drawings/_rels/vmlDrawing\d{1,2}\.vml\.rels$"),
    # o LibreOffice grava um "desenho" vazio que ancora os comentários; imagens, gráficos e objetos ficariam em
    # xl/media, xl/charts e xl/embeddings, que NÃO estão na lista (e vínculo externo é recusado)
    re.compile(r"^xl/drawings/drawing\d{1,2}\.xml$"),
    re.compile(r"^xl/drawings/_rels/drawing\d{1,2}\.xml\.rels$"),
)
_IMPRESSORA = re.compile(r"^xl/printerSettings/printerSettings\d{1,2}\.bin$")   # binário do Excel: aceito, nunca lido
_MAX_IMPRESSORA = 64 * 1024
_MAX_PARTES = 200
_MAX_PARTE = 64 * 1024 * 1024
_MAX_TOTAL = 256 * 1024 * 1024
_FORMULA_CELULA = re.compile(rb"<(?:\w+:)?f(?:\s[^>]*)?/?>")
_ESTADOS = {"visible": "visivel", "hidden": "oculta", "veryHidden": "oculta"}


class ErroSelo(Exception):
    """Selo recusado. `motivo` em português simples; `codigo` para os testes (v1, outro_cofre, adulterado...)."""

    def __init__(self, codigo, motivo):
        super().__init__(motivo)
        self.codigo = codigo


# ------------------------------------------------------------------------------------------------- selo v2 ----

def novo_segredo():
    return secrets.token_bytes(TAM_SEGREDO)


def id_publico(segredo):
    """Id do cofre no selo: pedaço de HMAC(segredo, "id"). Identifica o cofre sem revelar o segredo."""
    return hmac.new(bytes(segredo), b"cofre-selo-id", hashlib.sha256).hexdigest()[:32]


def _chave_modelo(segredo, id_modelo):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=bytes.fromhex(id_modelo), info=_INFO).derive(bytes(segredo))


def esqueleto(abas, cabecalho):
    """Hash da ESTRUTURA: TODAS as abas (nome e estado: visível/oculta) e os títulos das colunas da aba Senhas.
    A aba do selo entra como 'oculta' seja 'hidden' ou 'veryHidden' (o LibreOffice não conhece 'veryHidden')."""
    norm = [[str(n), _ESTADOS.get(str(e), str(e))] for n, e in abas]
    cab = [str(c or "").strip() for c in cabecalho]
    while cab and not cab[-1]:                     # colunas vazias no fim não contam (o leitor lê até 60 colunas)
        cab.pop()
    dados = json.dumps({"abas": norm, "cabecalho": cab},
                       ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(dados.encode("utf-8")).hexdigest()


def _canonico(*campos):
    """Cada campo com 4 bytes de tamanho na frente: ninguém consegue deslocar a fronteira entre campos (P4)."""
    saida = bytearray()
    for c in campos:
        b = str(c).encode("utf-8")
        saida += len(b).to_bytes(4, "big") + b
    return bytes(saida)


def mac(segredo, ident, tipo, criado, id_modelo, esq):
    msg = _canonico(MARCA_SELO, VERSAO_SELO, ident, tipo, criado, id_modelo, esq)
    return hmac.new(_chave_modelo(segredo, id_modelo), msg, hashlib.sha256).hexdigest()


def agora_utc():
    return datetime.datetime.now(datetime.UTC).replace(microsecond=0)


def emitir(segredo, cabecalho, abas_finais, agora=None):
    """Campos do selo de um modelo NOVO e a entrada para o registro do cofre. `abas_finais` = [(nome, estado)] como
    o arquivo vai ficar (incluindo a aba do selo)."""
    criado = (agora or agora_utc()).strftime("%Y-%m-%dT%H:%M:%SZ")
    id_modelo = secrets.token_hex(16)
    ident = id_publico(segredo)
    esq = esqueleto(abas_finais, cabecalho)
    campos = {"versao": VERSAO_SELO, "id_cofre": ident, "tipo": "modelo", "criado_utc": criado,
              "id_modelo": id_modelo, "esqueleto": esq, "mac": mac(segredo, ident, "modelo", criado, id_modelo, esq)}
    return campos, {"id": id_modelo, "criado": criado}


def registrar(registro, entrada):
    """Registro de modelos emitidos (lista de dicts), no máximo MAX_MODELOS: sai o mais antigo."""
    novo = [e for e in (registro or []) if isinstance(e, dict) and e.get("id") != entrada["id"]]
    novo.append(dict(entrada))
    return novo[-MAX_MODELOS:]


def consumir(registro, id_modelo):
    """Tira o modelo do registro (uso único)."""
    return [e for e in (registro or []) if isinstance(e, dict) and e.get("id") != id_modelo]


def _data(texto):
    return datetime.datetime.strptime(texto, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.UTC)


def conferir(segredo, campos, abas, cabecalho, registro, agora=None):
    """Confere o selo lido da planilha. Devolve o id do modelo; levanta ErroSelo (código + motivo) se recusar."""
    if not campos:
        raise ErroSelo("ausente", "Esta planilha NÃO foi gerada por este cofre (não tem o selo de autenticidade).")
    if campos.get("_marca") == MARCA_SELO_V1:
        raise ErroSelo("v1", "Planilha de versão antiga (selo v1). Baixe um modelo novo em  ⋯ > Baixar modelo de "
                             "planilha.")
    if campos.get("_marca") != MARCA_SELO or campos.get("versao") != VERSAO_SELO:
        raise ErroSelo("adulterado", "A aba do selo está incompleta ou falsificada.")
    ok_formato = (_HEX32.match(campos.get("id_cofre", "")) and campos.get("tipo") == "modelo"
                  and _DATA.match(campos.get("criado_utc", "")) and _HEX32.match(campos.get("id_modelo", ""))
                  and _HEX64.match(campos.get("esqueleto", "")) and _HEX64.match(campos.get("mac", "")))
    if not ok_formato:
        raise ErroSelo("adulterado", "O selo da planilha está fora do formato esperado (alterado ou falsificado).")
    if not hmac.compare_digest(campos["id_cofre"], id_publico(segredo)):
        raise ErroSelo("outro_cofre", "Planilha com selo de OUTRO cofre (ou de antes de \"Invalidar modelos\"): "
                                      "não dá para comprovar a origem.")
    esperado = mac(segredo, campos["id_cofre"], "modelo", campos["criado_utc"], campos["id_modelo"], campos["esqueleto"])
    if not hmac.compare_digest(esperado, campos["mac"]):
        raise ErroSelo("adulterado", "O selo de autenticidade não confere: o arquivo foi alterado depois de gerado "
                                     "pelo cofre, ou o selo é falso.")
    if not hmac.compare_digest(esqueleto(abas, cabecalho), campos["esqueleto"]):
        raise ErroSelo("estrutura", "A estrutura da planilha (abas, abas ocultas ou títulos das colunas) foi alterada "
                                    "depois de gerada pelo cofre.")
    entrada = next((e for e in (registro or []) if isinstance(e, dict) and e.get("id") == campos["id_modelo"]), None)
    if entrada is None:
        raise ErroSelo("nao_emitido", "Este modelo já foi importado uma vez ou foi invalidado (cada modelo vale para "
                                      "UMA importação). Baixe um modelo novo.")
    if entrada.get("criado") != campos["criado_utc"]:
        raise ErroSelo("adulterado", "A data do selo não confere com o registro do cofre.")
    idade = (agora or agora_utc()) - _data(entrada["criado"])
    if idade > datetime.timedelta(days=VALIDADE_DIAS) or idade < -datetime.timedelta(days=1):
        raise ErroSelo("vencido", f"Este modelo foi baixado há mais de {VALIDADE_DIAS} dias e venceu. Baixe um "
                                  "modelo novo e cole as linhas nele.")
    return campos["id_modelo"]


# ------------------------------------------------------------------------- leitura (no processo separado) ----

def _recusa(motivo):
    import processo_isolado
    return processo_isolado.ErroRecusa("VARREDURA DE SEGURANÇA: importação recusada.\n\n• " + motivo +
                                       "\n\nNada foi lido nem importado.")


def conferir_zip(dados):
    """Estrutura do .xlsx ANTES de ler qualquer dado. Levanta ErroRecusa com o motivo."""
    import zipfile
    fim = dados.rfind(b"PK\x05\x06")
    if fim < 0 or len(dados) - fim < 22:
        raise _recusa("O arquivo não tem a estrutura de uma planilha .xlsx.")
    if fim + 22 + int.from_bytes(dados[fim + 20:fim + 22], "little") != len(dados) or dados[fim + 20:fim + 22] != b"\0\0":
        raise _recusa("Há bytes extras depois do fim da planilha (arquivo montado para enganar a conferência).")
    try:
        z = zipfile.ZipFile(io.BytesIO(dados))
    except zipfile.BadZipFile:
        raise _recusa("Planilha corrompida.") from None
    infos = z.infolist()
    if len(infos) > _MAX_PARTES:
        raise _recusa(f"A planilha tem {len(infos)} partes internas (o modelo do cofre tem menos de 20).")
    if infos and infos[0].header_offset != 0:
        raise _recusa("Há bytes extras antes do começo da planilha.")
    vistos, total = set(), 0
    for i in infos:
        nome = i.filename
        if nome.endswith("/") and i.file_size == 0:
            continue
        chave = nome.casefold()
        if chave in vistos:
            raise _recusa("A planilha tem partes internas com o mesmo nome (truque para mostrar uma coisa e ler outra).")
        vistos.add(chave)
        if i.flag_bits & 0x1:
            raise _recusa("A planilha está protegida por senha: tire a proteção no Excel e salve de novo.")
        if _IMPRESSORA.match(nome):
            if i.file_size > _MAX_IMPRESSORA:
                raise _recusa("Configuração de impressora grande demais dentro da planilha.")
            continue
        if nome not in _NOMES_EXATOS and not any(p.match(nome) for p in _NOMES_PADRAO):
            raise _recusa(f"Há uma parte estranha dentro da planilha ({nome[:60]}). O modelo do cofre só tem texto; "
                          "macros, botões, consultas, tabelas dinâmicas e complementos não são aceitos.")
        if i.file_size > _MAX_PARTE:
            raise _recusa("Uma parte da planilha é grande demais ao descompactar (arquivo armadilha).")
        total += i.file_size
        if total > _MAX_TOTAL:
            raise _recusa("A planilha ocupa espaço demais ao descompactar (arquivo armadilha).")
    for i in infos:
        nome = i.filename
        if nome.endswith("/") or _IMPRESSORA.match(nome):
            continue
        with z.open(i) as f:
            conteudo = f.read(_MAX_PARTE + 1)
        if re.search(rb"<!(DOCTYPE|ENTITY)", conteudo[:8192], re.I):
            raise _recusa("Uma parte interna usa declarações XML perigosas (DOCTYPE/ENTITY).")
        if nome == "[Content_Types].xml" and re.search(rb"(?i)macroenabled|vbaproject|activex|oleobject", conteudo):
            raise _recusa("A planilha é do tipo com macro (.xlsm) ou declara objetos ativos.")
        if nome.endswith(".rels") and re.search(rb'TargetMode\s*=\s*"External"', conteudo):
            raise _recusa("A planilha tem vínculo ou hiperlink para fora do arquivo.")
        if nome.startswith("xl/worksheets/sheet") and _FORMULA_CELULA.search(conteudo):
            raise _recusa("A planilha tem célula com FÓRMULA. O cofre só aceita valores digitados: copie e cole como "
                          "'Somente valores' e salve de novo.")
    return z


def valor_celula(v):
    """Mesmo texto que o cofre produziria (cofre_senhas._valor_celula), já no processo separado."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "sim" if v else "não"
    if isinstance(v, float):
        from decimal import Decimal
        d = format(Decimal(repr(v)), "f")
        return d.rstrip("0").rstrip(".") if "." in d else d
    if hasattr(v, "strftime"):
        return v.strftime("%d/%m/%Y")
    texto = str(v)
    if len(texto) > MAX_CELULA:
        raise _recusa("Uma célula tem texto grande demais.")
    return texto


def tarefa_planilha(dados):
    """Roda NO PROCESSO SEPARADO: confere a estrutura e devolve só texto (abas, selo, cabeçalho, linhas de Senhas)."""
    import openpyxl
    z = conferir_zip(dados)
    z.close()
    wb = openpyxl.load_workbook(io.BytesIO(dados), read_only=True, data_only=False)
    try:
        abas = [(w.title, getattr(w, "sheet_state", "visible")) for w in wb.worksheets]
        nomes = [a[0] for a in abas]
        permitidas = set(ABAS_DO_MODELO) | {ABA_SELO}
        estranhas = [n for n in nomes if n not in permitidas]
        if estranhas:
            raise _recusa(f"A planilha tem uma aba que não é do modelo do cofre ({estranhas[0][:40]}), visível ou "
                          "escondida. Cole as linhas na aba 'Senhas' de um modelo novo.")
        if ABA_DADOS not in nomes:
            raise _recusa("A planilha não tem a aba 'Senhas'.")
        selo = {}
        if ABA_SELO in nomes:
            for lin in wb[ABA_SELO].iter_rows(min_row=1, max_row=12, max_col=2, values_only=True):
                if lin and lin[0] is not None:
                    chave = str(lin[0])[:40]
                    valor = "" if len(lin) < 2 or lin[1] is None else str(lin[1])[:200]
                    if chave in (MARCA_SELO, MARCA_SELO_V1):
                        selo["_marca"] = chave
                    else:
                        selo[chave] = valor
        linhas, cheias, vazias = [], 0, 0
        cabecalho = []
        for n, linha in enumerate(wb[ABA_DADOS].iter_rows(values_only=True, max_col=MAX_COLUNAS)):
            valores = [valor_celula(c) for c in linha]
            if n == 0:
                cabecalho = valores
            if not any(valores):
                vazias += 1
                if vazias > 2000:
                    break
                linhas.append([])
                continue
            vazias = 0
            cheias += 1
            if cheias > MAX_LINHAS + 1:
                raise _recusa(f"A aba 'Senhas' tem mais de {MAX_LINHAS} linhas com dados.")
            linhas.append(valores)
    finally:
        wb.close()
    corpo = json.dumps({"abas": abas, "selo": selo, "cabecalho": cabecalho, "linhas": linhas},
                       ensure_ascii=False).encode("utf-8")
    if len(corpo) > MAX_RESPOSTA - 8192:
        raise _recusa("A planilha tem dados demais.")
    return {"ok": True, "tam": len(corpo)}, corpo


def ler_no_processo_separado(dados, tempo=None, comando=None):
    """Lado do cofre: manda os bytes ao processo separado e confere a resposta. Devolve dict (abas, selo, cabecalho,
    linhas) só com texto. ErroRecusa se a planilha for recusada."""
    import processo_isolado as pi
    cab, carga = pi.executar("planilha", dados, tempo or pi.TEMPO_PADRAO, comando, MAX_RESPOSTA,
                             "leitor de planilhas")
    tam = cab.get("tam")
    if not isinstance(tam, int) or isinstance(tam, bool) or tam != len(carga):
        raise pi.ErroProcesso("Resposta inválida do leitor de planilhas.")
    try:
        r = json.loads(carga.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise pi.ErroProcesso("Resposta inválida do leitor de planilhas.") from e
    ok = (isinstance(r, dict) and isinstance(r.get("abas"), list) and isinstance(r.get("selo"), dict)
          and isinstance(r.get("cabecalho"), list) and isinstance(r.get("linhas"), list)
          and all(isinstance(a, list) and len(a) == 2 and all(isinstance(x, str) for x in a) for a in r["abas"])
          and all(isinstance(k, str) and isinstance(v, str) for k, v in r["selo"].items())
          and all(isinstance(x, str) for x in r["cabecalho"])
          and len(r["linhas"]) <= MAX_LINHAS + 2002
          and all(isinstance(lin, list) and len(lin) <= MAX_COLUNAS and all(isinstance(x, str) and len(x) <= MAX_CELULA
                                                                            for x in lin) for lin in r["linhas"]))
    if not ok:
        raise pi.ErroProcesso("Resposta inválida do leitor de planilhas.")
    return r
