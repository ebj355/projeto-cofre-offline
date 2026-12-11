"""Área de fotos do cofre: formato, chaves, cifra, índice e gravação (ETAPA 1 do PLANO_AREA_DE_FOTOS.md).

Este módulo NÃO tem tela, NÃO usa Pillow e NÃO importa o cofre_senhas.py (evita importação circular): tudo que vem do
cofre entra pela tupla `Dependencias` (derivar_chave, gravar_atomico, nova_chave_acesso, ler_chave_acesso, apagar).
Só entende bytes: quem valida e reconstrói a imagem (Pillow, processo separado) é a etapa 2.

Arquivos (dentro da pasta da área, ex.: "cofre.dat.fotos"):
    indice.dat            cifrado: lista de fotos (nome, tipo, tamanho, hash, data, miniatura pequena)
    indice.dat.bak1..3    cópias do índice (a mais recente é a bak1)
    <id aleatório>.foto   uma por foto, cifrada, NUNCA regravada depois de criada (por isso sem .bak)

Chave das fotos: 256 bits aleatórios, independente da chave interna do cofre. Cifra em duas camadas (ChaCha20-Poly1305
dentro de AES-256-GCM, subchaves por HKDF com etiquetas próprias `cofre-fotos-*`). Dois modos:
    MODO_PADRAO  a chave fica guardada pelo CHAMADOR (dentro do cofre cifrado); este módulo a recebe para abrir.
    MODO_EXTRA   "dois de dois": a chave fica embrulhada no cabeçalho do índice por (a) uma chave derivada da SENHA DAS
                 FOTOS (Argon2id, sal próprio) JUNTO com um SEGREDO de 32 bytes guardado dentro do cofre cifrado (quem
                 copia só a pasta de fotos não consegue atacar a senha) e (b) um CÓDIGO DE RECUPERAÇÃO de 160 bits
                 (mostrado uma vez, para guardar em papel; abre sozinho, por ser longo demais para adivinhar).
Miniaturas ficam em arquivos próprios (<id>.mini), apagados junto com a foto: as cópias do índice não guardam imagem.
O índice tem um contador "seq" que sobe a cada gravação; o cofre guarda o último e avisa se aparecer um índice mais
velho (alguém voltou uma cópia antiga da pasta).
Senha errada nunca apaga nada aqui: só o custo do Argon2id (a espera crescente fica na etapa 3).
"""
import datetime
import hashlib
import json
import os
import re
import secrets
import struct
import threading
from collections import namedtuple

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

VERSAO = 1
MAGIC_INDICE = b"FOTOS01\x00"
MAGIC_FOTO = b"FOTO001\x00"
MAGIC_MINI = b"MINI001\x00"
MODO_PADRAO = 0
MODO_EXTRA = 1
TAM_BLOCO = 4096                          # tudo é preenchido até múltiplo disto (esconde o tamanho real)
MAX_FOTO = 25 * 1024 * 1024               # por foto (depois de reconstruída)
MAX_TOTAL = 2 * 1024 * 1024 * 1024        # soma das fotos da área
MAX_FOTOS = 20000
MAX_MINIATURA = 64 * 1024
LIMITE_INDICE = 64 * 1024 * 1024          # índice maior que isto é recusado sem tentar decifrar
NOME_INDICE = "indice.dat"
COPIAS_INDICE = 3
EXT_FOTO = ".foto"
EXT_MINI = ".mini"
TAM_SEGREDO = 32
TIPOS = ("jpeg", "png", "webp")
CUSTO_PADRAO = (4, 262144, 2)             # Argon2id (t, m em KiB, p): o mesmo nível "alto" do cofre
_T_MAX, _M_MAX, _P_MAX = 16, 2 * 1024 * 1024, 8      # teto aceito ao LER (cabeçalho adulterado não pode pedir 1 TiB)

_INFO_CHA = b"cofre-fotos-chacha20"
_INFO_AES = b"cofre-fotos-aes256"
_INFO_SENHA = b"cofre-fotos-embrulho-senha"
_INFO_REC = b"cofre-fotos-embrulho-recuperacao"
_INFO_VERIF = b"cofre-fotos-verificador"
_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_HASH_RE = re.compile(r"^[0-9a-f]{64}$")

_TAM_BASE = 8 + 2 + 16 + 16                           # magic + versão/modo + id do cofre + id da área
_TAM_EXTRA = 1 + 4 + 1 + 16 + 12 + 48 + 16 + 12 + 48  # t,m,p + (sal,nonce,embrulho) da senha + (idem) do código
_TAM_FIM = 8 + 8                                      # verificador da chave + soma de conferência do cabeçalho

Dependencias = namedtuple("Dependencias", "derivar_chave gravar_atomico nova_chave_acesso ler_chave_acesso apagar")


class ErroFotos(Exception):
    """Base dos erros da área de fotos."""


class ErroAreaInexistente(ErroFotos):
    pass


class ErroFormato(ErroFotos):
    """Arquivo que não é da área de fotos (ou de uma versão que este programa não conhece)."""


class ErroChaveErrada(ErroFotos):
    """Chave (modo padrão), senha das fotos ou código de recuperação que não abrem a área. Nada é apagado."""


class ErroIndiceCorrompido(ErroFotos):
    """O índice (e as cópias) não passam na conferência: bit-rot ou adulteração."""


class ErroArquivoAdulterado(ErroFotos):
    """Um arquivo de foto sumiu, mudou ou foi trocado por outro."""


class ErroFotoInvalida(ErroFotos):
    pass


class ErroLimite(ErroFotos):
    pass


class ErroFotoInexistente(ErroFotos):
    pass


class ErroModo(ErroFotos):
    """A operação não vale para o modo desta área, ou a credencial é de outro modo."""


class ErroOutroCofre(ErroFotos):
    """A área pertence a outro cofre."""


class ErroAreaFechada(ErroFotos):
    pass


def apagar_simples(caminho):
    """Apagar padrão quando o chamador não passa o dele (o cofre passa o que sobrescreve antes de apagar)."""
    try:
        tam = os.path.getsize(caminho)
        with open(caminho, "r+b") as f:
            f.write(bytes(tam))
            f.flush()
            os.fsync(f.fileno())
    except OSError:
        pass
    try:
        os.remove(caminho)
    except FileNotFoundError:
        pass


def tipo_pelo_conteudo(dados):
    """'jpeg', 'png' ou 'webp' conforme os PRIMEIROS BYTES (nunca pela extensão); None para o resto."""
    d = bytes(dados[:12])
    if d[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        return "webp"
    return None


# ----------------------------------------------------------------------------------------------------------------------
# Peças de baixo nível
# ----------------------------------------------------------------------------------------------------------------------
def _hkdf(material, info, sal=None):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=sal, info=info).derive(bytes(material))


def _verificador(chave):
    return _hkdf(chave, _INFO_VERIF)[:8]


def _preencher(dados):
    """8 bytes com o tamanho + dados + zeros até múltiplo de TAM_BLOCO."""
    bruto = struct.pack("<Q", len(dados)) + bytes(dados)
    return bruto + bytes(-len(bruto) % TAM_BLOCO)


def _desfazer_preenchimento(bruto):
    if len(bruto) < 8:
        raise InvalidTag()
    (n,) = struct.unpack("<Q", bruto[:8])
    if n > len(bruto) - 8:
        raise InvalidTag()
    return bruto[8:8 + n]


def _cifrar(chave, aad, dados):
    """ChaCha20-Poly1305 dentro de AES-256-GCM, nonces novos a cada chamada. Devolve nonce_c + nonce_a + corpo."""
    k_cha, k_aes = _hkdf(chave, _INFO_CHA), _hkdf(chave, _INFO_AES)
    nonce_c, nonce_a = secrets.token_bytes(12), secrets.token_bytes(12)
    interno = ChaCha20Poly1305(k_cha).encrypt(nonce_c, _preencher(dados), aad)
    return nonce_c + nonce_a + AESGCM(k_aes).encrypt(nonce_a, interno, aad)


def _decifrar(chave, aad, blob):
    """Inverso de _cifrar; InvalidTag se a chave, o aad ou o conteúdo não baterem."""
    if len(blob) < 24 + 16:
        raise InvalidTag()
    k_cha, k_aes = _hkdf(chave, _INFO_CHA), _hkdf(chave, _INFO_AES)
    interno = AESGCM(k_aes).decrypt(blob[12:24], blob[24:], aad)
    return _desfazer_preenchimento(ChaCha20Poly1305(k_cha).decrypt(blob[:12], interno, aad))


def _embrulhar(kek, chave, aad):
    nonce = secrets.token_bytes(12)
    return nonce, AESGCM(kek).encrypt(nonce, bytes(chave), aad)


def _limpar_nome(nome):
    t = "".join(ch for ch in str(nome or "") if ch.isprintable()).strip()[:255]
    return t or "foto"


def _caminho_foto(pasta, id_foto, ext=EXT_FOTO):
    if not isinstance(id_foto, str) or not _ID_RE.match(id_foto):
        raise ErroFotoInexistente("identificador de foto inválido")
    return os.path.join(pasta, id_foto + ext)


def _segredo_ok(segredo):
    """O segredo do 'dois de dois' (guardado dentro do cofre): 32 bytes ou None."""
    if segredo is None:
        return None
    if not isinstance(segredo, (bytes, bytearray)) or len(segredo) != TAM_SEGREDO:
        raise ErroModo("segredo das fotos inválido (precisa ter 32 bytes)")
    return bytes(segredo)


def _kek_senha(deps, senha, sal, custo, segredo):
    """Chave que embrulha a chave das fotos na camada extra: Argon2id(senha) E o segredo do cofre (dois de dois)."""
    if segredo is None:
        raise ErroModo("a senha das fotos só funciona junto com o cofre (falta o segredo guardado nele)")
    ks = deps.derivar_chave(senha, sal, *custo)
    return _hkdf(bytes(ks) + segredo, _INFO_SENHA, sal)


def _montar_cabecalho(modo, id_cofre, id_area, extra, verificador):
    base = MAGIC_INDICE + struct.pack("<BB", VERSAO, modo) + id_cofre + id_area + extra + verificador
    return base + hashlib.sha256(base).digest()[:8]


def _ler_cabecalho(dados):
    """Confere o cabeçalho do índice (sem chave) e devolve seus campos. ErroFormato / ErroIndiceCorrompido."""
    if len(dados) < _TAM_BASE + _TAM_FIM or dados[:8] != MAGIC_INDICE:
        raise ErroFormato("não é um índice de fotos deste cofre")
    versao, modo = struct.unpack("<BB", dados[8:10])
    if versao != VERSAO or modo not in (MODO_PADRAO, MODO_EXTRA):
        raise ErroFormato("versão ou modo do índice de fotos desconhecido")
    tam_extra = _TAM_EXTRA if modo == MODO_EXTRA else 0
    tam_cab = _TAM_BASE + tam_extra + _TAM_FIM
    if len(dados) < tam_cab + 24 + 16:
        raise ErroIndiceCorrompido("índice de fotos truncado")
    cab = dados[:tam_cab]
    if not secrets.compare_digest(hashlib.sha256(cab[:-8]).digest()[:8], cab[-8:]):
        raise ErroIndiceCorrompido("o cabeçalho do índice de fotos não confere")
    r = {"modo": modo, "id_cofre": cab[10:26], "id_area": cab[26:42], "cabecalho": cab,
         "verificador": cab[_TAM_BASE + tam_extra:_TAM_BASE + tam_extra + 8], "blob": dados[tam_cab:]}
    if modo == MODO_EXTRA:
        e = cab[_TAM_BASE:_TAM_BASE + _TAM_EXTRA]
        t, m, p = struct.unpack("<BIB", e[:6])
        if not (1 <= t <= _T_MAX and 8 <= m <= _M_MAX and 1 <= p <= _P_MAX):
            raise ErroIndiceCorrompido("parâmetros de derivação fora do aceitável")
        r.update(custo=(t, m, p), sal_s=e[6:22], nonce_s=e[22:34], wrap_s=e[34:82],
                 sal_r=e[82:98], nonce_r=e[98:110], wrap_r=e[110:158])
    return r


# ----------------------------------------------------------------------------------------------------------------------
# A área
# ----------------------------------------------------------------------------------------------------------------------
def _com_trava(funcao):
    """Serializa as operações da área (uma thread por vez): o índice é regravado inteiro a cada mudança."""
    def interno(self, *args, **kwargs):
        with self._trava:
            return funcao(self, *args, **kwargs)
    interno.__name__, interno.__doc__ = funcao.__name__, funcao.__doc__
    return interno


class AreaFotos:
    """Área de fotos aberta. Use criar_area() ou abrir_area(); feche com fechar() (apaga a chave da memória)."""

    def __init__(self, pasta, id_cofre, deps, modo, id_area, chave, extra, indice, restaurado_de=None, segredo=None):
        self.pasta, self.id_cofre, self.deps, self.modo = pasta, id_cofre, deps, modo
        self._segredo = bytearray(segredo) if segredo else None
        self.ao_gravar = None                   # chamado com o novo "seq" depois de cada gravação do índice
        self._id_area, self._chave, self._extra, self._indice = id_area, bytearray(chave), extra, indice
        self.restaurado_de = restaurado_de      # nome da cópia usada quando o índice principal estava estragado
        self._aberta = True
        self._trava = threading.RLock()

    # ----- estado -----
    def _exigir_aberta(self):
        if not self._aberta:
            raise ErroAreaFechada("a área de fotos está fechada")

    @_com_trava
    def fechar(self):
        """Apaga a chave e o índice da memória. Depois disto nenhuma operação funciona."""
        if self._aberta:
            self._chave[:] = bytes(len(self._chave))
            if self._segredo:
                self._segredo[:] = bytes(len(self._segredo))
            self._segredo = None
            self._indice = {"v": VERSAO, "seq": 0, "fotos": []}
            self._extra = None
            self._aberta = False

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.fechar()

    @_com_trava
    def chave_para_guardar(self):
        """Cópia da chave das fotos (32 bytes) para o chamador guardar DENTRO DO COFRE (modo padrão). Apague a cópia."""
        self._exigir_aberta()
        if self.modo != MODO_PADRAO:
            raise ErroModo("no modo com senha própria a chave não é guardada no cofre")
        return bytes(self._chave)

    # ----- consulta -----
    @property
    def seq(self):
        """Contador de gravações do índice (anti-volta-de-cópia-antiga)."""
        return int(self._indice.get("seq", 0))

    @_com_trava
    def listar(self):
        """Só metadados (nome, tipo, tamanho, data). A miniatura vem de miniatura(id), arquivo próprio."""
        self._exigir_aberta()
        return [{"id": f["id"], "nome": f["nome"], "tipo": f["tipo"], "tam": f["tam"], "data": f["data"],
                 "tem_mini": bool(f.get("mini"))} for f in self._indice["fotos"]]

    @_com_trava
    def miniatura(self, id_foto):
        """Bytes da miniatura (JPEG pequeno) ou b"" se a foto não tem. ErroArquivoAdulterado se mexeram nela."""
        self._exigir_aberta()
        if not self._entrada(id_foto).get("mini"):
            return b""
        caminho = _caminho_foto(self.pasta, id_foto, EXT_MINI)
        try:
            if os.path.getsize(caminho) > MAX_MINIATURA + 3 * TAM_BLOCO:
                raise ErroArquivoAdulterado("miniatura maior do que o possível")
            with open(caminho, "rb") as f:
                bruto = f.read()
        except FileNotFoundError as ex:
            raise ErroArquivoAdulterado("a miniatura sumiu") from ex
        cab = MAGIC_MINI + bytes([VERSAO]) + bytes.fromhex(id_foto)
        if bruto[:len(cab)] != cab:
            raise ErroArquivoAdulterado("o arquivo não é desta miniatura")
        try:
            return _decifrar(self._chave, cab[:9] + self.id_cofre + cab[9:], bruto[len(cab):])
        except InvalidTag as ex:
            raise ErroArquivoAdulterado("a miniatura foi alterada ou trocada") from ex

    @_com_trava
    def total_bytes(self):
        self._exigir_aberta()
        return sum(f["tam"] for f in self._indice["fotos"])

    def _entrada(self, id_foto):
        for f in self._indice["fotos"]:
            if f["id"] == id_foto:
                return f
        raise ErroFotoInexistente("não há foto com esse identificador")

    # ----- gravação do índice -----
    def _extra_bytes(self):
        if self.modo != MODO_EXTRA:
            return b""
        e = self._extra
        t, m, p = e["custo"]
        return (struct.pack("<BIB", t, m, p) + e["sal_s"] + e["nonce_s"] + e["wrap_s"]
                + e["sal_r"] + e["nonce_r"] + e["wrap_r"])

    def _gravar_indice(self):
        """Cifra e grava o índice (cópias bak1..3 primeiro, depois troca atômica do principal)."""
        cab = _montar_cabecalho(self.modo, self.id_cofre, self._id_area, self._extra_bytes(), _verificador(self._chave))
        self._indice["seq"] = self.seq + 1
        texto = json.dumps(self._indice, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        dados = cab + _cifrar(self._chave, cab, texto)
        principal = os.path.join(self.pasta, NOME_INDICE)
        if os.path.exists(principal):
            for i in range(COPIAS_INDICE, 1, -1):
                origem = f"{principal}.bak{i - 1}"
                if os.path.exists(origem):
                    with open(origem, "rb") as f:
                        self.deps.gravar_atomico(f"{principal}.bak{i}", f.read())
            with open(principal, "rb") as f:
                self.deps.gravar_atomico(principal + ".bak1", f.read())
        self.deps.gravar_atomico(principal, dados)
        if self.ao_gravar is not None:
            try:
                self.ao_gravar(self.seq)
            except Exception:  # noqa: BLE001 - o índice já está gravado; o cofre só deixa de registrar o contador
                pass

    # ----- fotos -----
    @_com_trava
    def adicionar(self, dados, nome, miniatura=b"", data=None):
        """Cifra e grava uma foto JÁ VALIDADA (a validação/reconstrução é da etapa 2). Devolve o id."""
        self._exigir_aberta()
        dados = bytes(dados)
        if not dados:
            raise ErroFotoInvalida("foto vazia")
        if len(dados) > MAX_FOTO:
            raise ErroLimite(f"a foto passa do limite de {MAX_FOTO // (1024 * 1024)} MB")
        tipo = tipo_pelo_conteudo(dados)
        if tipo is None:
            raise ErroFotoInvalida("só JPEG, PNG e WebP (conferido pelo conteúdo, não pela extensão)")
        miniatura = bytes(miniatura or b"")
        if len(miniatura) > MAX_MINIATURA:
            raise ErroFotoInvalida("miniatura grande demais")
        if len(self._indice["fotos"]) >= MAX_FOTOS:
            raise ErroLimite("número máximo de fotos atingido")
        if self.total_bytes() + len(dados) > MAX_TOTAL:
            raise ErroLimite("a área de fotos passaria do limite total de 2 GB")
        id_foto = secrets.token_hex(16)
        caminho = _caminho_foto(self.pasta, id_foto)
        if os.path.exists(caminho):
            raise ErroFotos("colisão de identificador (tente de novo)")
        aad = MAGIC_FOTO + bytes([VERSAO]) + self.id_cofre + bytes.fromhex(id_foto)
        self.deps.gravar_atomico(caminho, MAGIC_FOTO + bytes([VERSAO]) + bytes.fromhex(id_foto)
                                 + _cifrar(self._chave, aad, dados))
        caminho_mini = _caminho_foto(self.pasta, id_foto, EXT_MINI)
        try:
            if miniatura:
                aad_m = MAGIC_MINI + bytes([VERSAO]) + self.id_cofre + bytes.fromhex(id_foto)
                self.deps.gravar_atomico(caminho_mini, MAGIC_MINI + bytes([VERSAO]) + bytes.fromhex(id_foto)
                                         + _cifrar(self._chave, aad_m, miniatura))
        except Exception:
            self.deps.apagar(caminho)
            raise
        entrada = {"id": id_foto, "nome": _limpar_nome(nome), "tipo": tipo, "tam": len(dados),
                   "hash": hashlib.sha256(dados).hexdigest(),
                   "data": data or datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "mini": bool(miniatura)}
        self._indice["fotos"].append(entrada)
        try:
            self._gravar_indice()
        except Exception:
            self._indice["fotos"].remove(entrada)
            self.deps.apagar(caminho)
            if miniatura:
                self.deps.apagar(caminho_mini)
            raise
        return id_foto

    @_com_trava
    def ler(self, id_foto):
        """Decifra e devolve os bytes da foto. ErroArquivoAdulterado se sumiu, mudou ou foi trocada."""
        self._exigir_aberta()
        entrada = self._entrada(id_foto)
        caminho = _caminho_foto(self.pasta, id_foto)
        try:
            if os.path.getsize(caminho) > MAX_FOTO + 3 * TAM_BLOCO:
                raise ErroArquivoAdulterado("arquivo de foto maior do que o possível")
            with open(caminho, "rb") as f:
                bruto = f.read()
        except FileNotFoundError as ex:
            raise ErroArquivoAdulterado("o arquivo da foto sumiu") from ex
        cab_foto = MAGIC_FOTO + bytes([VERSAO]) + bytes.fromhex(id_foto)
        if bruto[:len(cab_foto)] != cab_foto:
            raise ErroArquivoAdulterado("o arquivo não é desta foto (cabeçalho diferente)")
        try:
            dados = _decifrar(self._chave, cab_foto[:9] + self.id_cofre + cab_foto[9:], bruto[len(cab_foto):])
        except InvalidTag as ex:
            raise ErroArquivoAdulterado("o arquivo da foto foi alterado ou trocado") from ex
        if len(dados) != entrada["tam"] or hashlib.sha256(dados).hexdigest() != entrada["hash"]:
            raise ErroArquivoAdulterado("o conteúdo da foto não bate com o índice")
        return dados

    @_com_trava
    def excluir(self, id_foto):
        """Tira a foto do índice (gravado primeiro) e depois sobrescreve e apaga o arquivo dela."""
        self._exigir_aberta()
        entrada = self._entrada(id_foto)
        caminho = _caminho_foto(self.pasta, id_foto)
        posicao = self._indice["fotos"].index(entrada)
        self._indice["fotos"].remove(entrada)
        try:
            self._gravar_indice()
        except Exception:
            self._indice["fotos"].insert(posicao, entrada)
            raise
        self.deps.apagar(caminho)
        mini = _caminho_foto(self.pasta, id_foto, EXT_MINI)
        if os.path.lexists(mini):
            self.deps.apagar(mini)

    # ----- modos, senha e código de recuperação -----
    def _kek_senha(self, senha, sal, custo):
        return _kek_senha(self.deps, senha, sal, custo, bytes(self._segredo) if self._segredo else None)

    @_com_trava
    def definir_segredo(self, segredo):
        """Entrega à área o segredo do cofre (dois de dois) antes de ligar a senha própria."""
        self._exigir_aberta()
        self._segredo = bytearray(_segredo_ok(segredo))

    def _aad_embrulho(self):
        return MAGIC_INDICE + self.id_cofre + self._id_area

    def _conferir_senha_atual(self, senha_atual):
        e = self._extra
        try:
            AESGCM(self._kek_senha(senha_atual, e["sal_s"], e["custo"])).decrypt(e["nonce_s"], e["wrap_s"],
                                                                                 self._aad_embrulho())
        except InvalidTag as ex:
            raise ErroChaveErrada("senha das fotos errada") from ex

    def _novo_embrulho_senha(self, senha, custo):
        sal = secrets.token_bytes(16)
        nonce, wrap = _embrulhar(self._kek_senha(senha, sal, custo), self._chave, self._aad_embrulho())
        return {"custo": custo, "sal_s": sal, "nonce_s": nonce, "wrap_s": wrap}

    def _novo_embrulho_codigo(self, sal=None):
        rec_b, codigo = self.deps.nova_chave_acesso()
        sal = secrets.token_bytes(16)
        nonce, wrap = _embrulhar(_hkdf(rec_b, _INFO_REC, sal), self._chave, self._aad_embrulho())
        return {"sal_r": sal, "nonce_r": nonce, "wrap_r": wrap}, codigo

    def _regravar_com(self, modo, extra):
        """Troca modo/embrulhos e regrava o índice; se falhar, volta ao que era (a chave das fotos NÃO muda)."""
        antes = (self.modo, self._extra)
        self.modo, self._extra = modo, extra
        try:
            self._gravar_indice()
        except Exception:
            self.modo, self._extra = antes
            raise

    @_com_trava
    def para_modo_extra(self, senha):
        """Padrão -> camada extra: embrulha a chave com a senha das fotos e devolve o CÓDIGO DE RECUPERAÇÃO (texto,
        mostrar uma vez). As fotos não são recifradas. Depois o chamador deve apagar a chave de dentro do cofre."""
        self._exigir_aberta()
        if self.modo != MODO_PADRAO:
            raise ErroModo("a área já usa senha própria")
        if not isinstance(senha, str) or not senha:
            raise ErroFotoInvalida("a senha das fotos não pode ficar vazia")
        extra = self._novo_embrulho_senha(senha, CUSTO_PADRAO if not self._extra else self._extra["custo"])
        rec, codigo = self._novo_embrulho_codigo()
        extra.update(rec)
        self._regravar_com(MODO_EXTRA, extra)
        return codigo

    @_com_trava
    def para_modo_padrao(self, senha_atual):
        """Camada extra -> padrão: confere a senha atual das fotos e devolve a chave (32 bytes) para o chamador
        guardar no cofre. Apaga a senha e o código de recuperação das fotos (o arquivo deixa de tê-los)."""
        self._exigir_aberta()
        if self.modo != MODO_EXTRA:
            raise ErroModo("a área já usa a chave do cofre")
        self._conferir_senha_atual(senha_atual)
        self._regravar_com(MODO_PADRAO, None)
        return bytes(self._chave)

    @_com_trava
    def trocar_senha(self, senha_atual, senha_nova):
        """Só re-embrulha a chave (as fotos não são recifradas). O código de recuperação continua valendo."""
        self._exigir_aberta()
        if self.modo != MODO_EXTRA:
            raise ErroModo("a área não usa senha própria")
        if not isinstance(senha_nova, str) or not senha_nova:
            raise ErroFotoInvalida("a senha nova não pode ficar vazia")
        self._conferir_senha_atual(senha_atual)
        extra = dict(self._extra)
        extra.update(self._novo_embrulho_senha(senha_nova, extra["custo"]))
        self._regravar_com(MODO_EXTRA, extra)

    @_com_trava
    def novo_codigo_recuperacao(self, senha_atual):
        """Gera outro código de recuperação (o antigo deixa de valer) e devolve o texto dele."""
        self._exigir_aberta()
        if self.modo != MODO_EXTRA:
            raise ErroModo("a área não usa senha própria")
        self._conferir_senha_atual(senha_atual)
        extra = dict(self._extra)
        rec, codigo = self._novo_embrulho_codigo()
        extra.update(rec)
        self._regravar_com(MODO_EXTRA, extra)
        return codigo


# ----------------------------------------------------------------------------------------------------------------------
# Criar e abrir
# ----------------------------------------------------------------------------------------------------------------------
def criar_area(pasta, id_cofre, deps, modo, senha=None, custo=CUSTO_PADRAO, segredo=None):
    """Cria a pasta e o índice vazio. Devolve (area, codigo_de_recuperacao); o código só existe no MODO_EXTRA e deve ser
    mostrado UMA vez. No MODO_PADRAO, pegue a chave com area.chave_para_guardar() e guarde-a dentro do cofre."""
    if modo not in (MODO_PADRAO, MODO_EXTRA):
        raise ErroModo("modo inválido")
    if len(id_cofre) != 16:
        raise ErroFotos("o id do cofre precisa ter 16 bytes")
    if os.path.exists(os.path.join(pasta, NOME_INDICE)):
        raise ErroFotos("já existe uma área de fotos nesta pasta")
    os.makedirs(pasta, exist_ok=True)
    area = AreaFotos(pasta, bytes(id_cofre), deps, MODO_PADRAO, secrets.token_bytes(16), secrets.token_bytes(32),
                     None, {"v": VERSAO, "seq": 0, "fotos": []}, segredo=_segredo_ok(segredo))
    codigo = None
    try:
        if modo == MODO_EXTRA:
            if not isinstance(senha, str) or not senha:
                raise ErroFotoInvalida("a senha das fotos não pode ficar vazia")
            t, m, p = custo
            if not (1 <= t <= _T_MAX and 8 <= m <= _M_MAX and 1 <= p <= _P_MAX):
                raise ErroFotos("custo do Argon2id fora do aceitável")
            extra = area._novo_embrulho_senha(senha, tuple(custo))
            rec, codigo = area._novo_embrulho_codigo()
            extra.update(rec)
            area.modo, area._extra = MODO_EXTRA, extra
        area._gravar_indice()
    except Exception:
        area.fechar()
        raise
    return area, codigo


def _abrir_um_indice(caminho, id_cofre, deps, chave, senha, codigo, segredo=None):
    """Abre UM arquivo de índice. Devolve (modo, id_area, chave, extra, indice)."""
    if os.path.getsize(caminho) > LIMITE_INDICE:
        raise ErroIndiceCorrompido("índice de fotos grande demais")
    with open(caminho, "rb") as f:
        c = _ler_cabecalho(f.read())
    if not secrets.compare_digest(c["id_cofre"], id_cofre):
        raise ErroOutroCofre("esta área de fotos pertence a outro cofre")
    aad_embrulho = MAGIC_INDICE + c["id_cofre"] + c["id_area"]
    extra = None
    if c["modo"] == MODO_PADRAO:
        if chave is None:
            raise ErroModo("esta área usa a chave guardada no cofre")
        chave_fotos = bytes(chave)
    else:
        extra = {k: c[k] for k in ("custo", "sal_s", "nonce_s", "wrap_s", "sal_r", "nonce_r", "wrap_r")}
        try:
            if senha is not None:
                kek = _kek_senha(deps, senha, c["sal_s"], c["custo"], segredo)
                chave_fotos = AESGCM(kek).decrypt(c["nonce_s"], c["wrap_s"], aad_embrulho)
            elif codigo is not None:
                rec_b = deps.ler_chave_acesso(codigo)
                chave_fotos = AESGCM(_hkdf(rec_b, _INFO_REC, c["sal_r"])).decrypt(c["nonce_r"], c["wrap_r"], aad_embrulho)
            else:
                raise ErroModo("esta área pede a senha das fotos (ou o código de recuperação)")
        except InvalidTag as ex:
            raise ErroChaveErrada("senha das fotos ou código de recuperação errado") from ex
    if len(chave_fotos) != 32 or not secrets.compare_digest(_verificador(chave_fotos), c["verificador"]):
        raise ErroChaveErrada("chave das fotos errada")
    try:
        texto = _decifrar(chave_fotos, c["cabecalho"], c["blob"])
        indice = json.loads(texto.decode("utf-8"))
    except (InvalidTag, ValueError, UnicodeDecodeError) as ex:
        raise ErroIndiceCorrompido("o índice de fotos não passou na conferência") from ex
    _validar_indice(indice)
    return c["modo"], c["id_area"], chave_fotos, extra, indice


def _validar_indice(indice):
    """Formato do índice já decifrado; qualquer coisa fora do esperado é tratada como índice corrompido."""
    ruim = ErroIndiceCorrompido("o índice de fotos está fora do formato esperado")
    if not isinstance(indice, dict) or indice.get("v") != VERSAO or not isinstance(indice.get("fotos"), list):
        raise ruim
    seq = indice.get("seq", 0)
    if not isinstance(seq, int) or isinstance(seq, bool) or not 0 <= seq < 2 ** 53:
        raise ruim
    if len(indice["fotos"]) > MAX_FOTOS:
        raise ruim
    ids = set()
    for f in indice["fotos"]:
        if not isinstance(f, dict):
            raise ruim
        if not (isinstance(f.get("id"), str) and _ID_RE.match(f["id"]) and f["id"] not in ids):
            raise ruim
        ids.add(f["id"])
        if not (isinstance(f.get("nome"), str) and len(f["nome"]) <= 255 and f.get("tipo") in TIPOS):
            raise ruim
        if not (isinstance(f.get("tam"), int) and not isinstance(f["tam"], bool) and 0 < f["tam"] <= MAX_FOTO):
            raise ruim
        if not (isinstance(f.get("hash"), str) and _HASH_RE.match(f["hash"]) and isinstance(f.get("data"), str)):
            raise ruim
        if not isinstance(f.get("mini", False), bool):
            raise ruim


def abrir_area(pasta, id_cofre, deps, chave=None, senha=None, codigo=None, segredo=None):
    """Abre a área. Modo padrão: passe `chave` (a que estava dentro do cofre). Camada extra: passe `senha` OU `codigo`.
    Se o índice principal estiver estragado, tenta indice.dat.bak1..3 (area.restaurado_de diz qual foi usada).
    ErroChaveErrada nunca apaga nada."""
    principal = os.path.join(pasta, NOME_INDICE)
    candidatos = [principal] + [f"{principal}.bak{i}" for i in range(1, COPIAS_INDICE + 1)]
    existentes = [c for c in candidatos if os.path.isfile(c)]
    if not existentes:
        raise ErroAreaInexistente("não há área de fotos nesta pasta")
    segredo = _segredo_ok(segredo)
    erros = []
    for cand in existentes:
        try:
            modo, id_area, chave_fotos, extra, indice = _abrir_um_indice(cand, bytes(id_cofre), deps, chave, senha,
                                                                         codigo, segredo)
        except (ErroIndiceCorrompido, ErroFormato) as ex:
            erros.append(ex)
            continue
        except (ErroChaveErrada, ErroModo) as ex:
            if cand == principal:
                raise                 # o principal está íntegro e a credencial não abre: nunca "pular" para cópia velha
            erros.append(ex)          # cópia antiga (outra senha/chave/modo, antes de uma troca): só registra
            continue
        return AreaFotos(pasta, bytes(id_cofre), deps, modo, id_area, chave_fotos, extra, indice,
                         None if cand == principal else os.path.basename(cand), segredo=segredo)
    for erro_antigo in erros:
        if isinstance(erro_antigo, (ErroChaveErrada, ErroModo)):
            raise erro_antigo
    raise ErroIndiceCorrompido("o índice de fotos e as cópias estão estragados") from (erros[0] if erros else None)
