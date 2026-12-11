"""Área de fotos, ETAPA 2 do PLANO_AREA_DE_FOTOS.md: validar, limpar e decodificar imagens num PROCESSO SEPARADO.

Por quê: o decodificador de imagem (Pillow, com código em C) é a parte mais exposta a arquivos maliciosos. Ele nunca
roda no processo do cofre. O processo principal só:
    1) confere tamanho e tipo PELO CONTEÚDO (JPEG, PNG, WebP; nunca pela extensão);
    2) manda os bytes pela entrada padrão a um processo novo (lista de argumentos, sem shell, ambiente mínimo);
    3) espera com limite de tempo; se passar, mata o processo;
    4) confere de novo o que voltou (tipo, tamanho, dimensões) antes de usar.

O processo separado NÃO recebe chave, senha, caminho de arquivo nem variável de ambiente do usuário, e não grava nada.
Ele limita a própria memória (Windows: Job Object, que também o impede de abrir outros processos; Linux: RLIMIT_AS),
recusa imagem com mais de MAX_PIXELS, truncada, animada/com vários quadros, aplica a rotação do EXIF e RECRIA a imagem
a partir dos pixels: todos os metadados (GPS, câmera, miniatura embutida, perfil de cor, comentários) e qualquer coisa
colada depois do fim da imagem (ex.: um executável) ficam para trás.

Limite honesto: o processo separado roda com os direitos do seu usuário; ele REDUZ o estrago de uma falha no Pillow,
não é uma caixa trancada. Por isso nada secreto entra nele.

Este módulo não importa o cofre_senhas.py nem o fotos_cofre.py (o processo separado carrega só a biblioteca padrão
e o Pillow).
"""
import io

import processo_isolado as _pi

MAX_ENTRADA = 25 * 1024 * 1024            # arquivo recebido do usuário (mesmo limite por foto do fotos_cofre)
MAX_SAIDA = 25 * 1024 * 1024              # foto reconstruída
MAX_PIXELS = 50_000_000                   # 50 megapixels
MAX_LADO = 30000                          # nenhum lado maior que isto (evita faixas finíssimas e enormes)
MAX_MINIATURA = 64 * 1024                 # igual ao fotos_cofre.MAX_MINIATURA
LADO_MINIATURA = 160
LADO_TELA = 1600                          # maior lado entregue para mostrar na tela
LADO_MAX_TELA = 4096                      # maior lado que o processo separado pode devolver em pixels crus
TEMPO_PADRAO = _pi.TEMPO_PADRAO
LIMITE_MEMORIA = _pi.LIMITE_MEMORIA
ARG_WORKER = _pi.ARG_WORKER
# Teto do que o processo separado pode devolver (um processo comprometido não consegue encher a memória do cofre).
MAX_RESPOSTA = 4 + 4096 + max(MAX_SAIDA + MAX_MINIATURA, LADO_MAX_TELA * LADO_MAX_TELA * 4)
TIPOS = ("jpeg", "png", "webp")
_FORMATO_PIL = {"jpeg": "JPEG", "png": "PNG", "webp": "WEBP"}

ErroValidacao = _pi.ErroRecusa            # a imagem foi recusada (motivo em português simples)
ErroWorker = _pi.ErroProcesso             # o processo separado falhou, demorou demais ou devolveu algo estranho
_comando = _pi.comando
_ambiente = _pi.ambiente
_limitar_memoria = _pi.limitar_memoria


def tipo_pelo_conteudo(dados):
    """'jpeg', 'png', 'webp' ou None. Só olha os primeiros bytes; a extensão do arquivo nunca conta."""
    if dados[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if dados[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if len(dados) >= 12 and dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "webp"
    return None


# ----------------------------------------------------------------------------------------------- lado do cofre ----

def _executar(op, dados, tempo, comando=None):
    """Roda o processo separado (processo_isolado.py) e devolve (cabeçalho, carga)."""
    if not isinstance(dados, (bytes, bytearray)) or len(dados) > MAX_ENTRADA:
        raise ErroValidacao("A foto passa do limite de 25 MB.")
    return _pi.executar(op, dados, tempo, comando, MAX_RESPOSTA, "verificador de fotos")


def _inteiro(cab, chave, minimo, maximo):
    v = cab.get(chave)
    if not isinstance(v, int) or isinstance(v, bool) or not minimo <= v <= maximo:
        raise ErroWorker("Resposta inválida do verificador de fotos.")
    return v


def validar_e_reconstruir(dados, tempo=TEMPO_PADRAO, comando=None):
    """Recebe os bytes do arquivo escolhido pelo usuário. Devolve dict com 'dados' (foto RECRIADA, sem metadados),
    'tipo', 'largura', 'altura' e 'miniatura' (JPEG pequeno). Levanta ErroValidacao se a imagem for recusada."""
    if len(dados) > MAX_ENTRADA:
        raise ErroValidacao("A foto passa do limite de 25 MB.")
    tipo = tipo_pelo_conteudo(dados)
    if tipo is None:
        raise ErroValidacao("Só são aceitas fotos JPEG, PNG ou WebP (o conteúdo do arquivo não é nenhum deles).")
    cab, carga = _executar("reconstruir", dados, tempo, comando)
    tam_foto = _inteiro(cab, "tam_foto", 1, MAX_SAIDA)
    tam_mini = _inteiro(cab, "tam_mini", 0, MAX_MINIATURA)
    largura = _inteiro(cab, "largura", 1, MAX_LADO)
    altura = _inteiro(cab, "altura", 1, MAX_LADO)
    if largura * altura > MAX_PIXELS or len(carga) != tam_foto + tam_mini or cab.get("tipo") != tipo:
        raise ErroWorker("Resposta inválida do verificador de fotos.")
    foto, mini = carga[:tam_foto], carga[tam_foto:]
    if tipo_pelo_conteudo(foto) != tipo or (mini and tipo_pelo_conteudo(mini) != "jpeg"):
        raise ErroWorker("Resposta inválida do verificador de fotos.")
    return {"dados": foto, "tipo": tipo, "largura": largura, "altura": altura, "miniatura": mini}


def decodificar_para_tela(dados, lado=LADO_TELA, tempo=TEMPO_PADRAO, comando=None):
    """Bytes de uma foto (já decifrada) -> (modo, largura, altura, pixels crus) reduzidos a `lado`. O processo
    principal só chama Image.frombytes nisso: o decodificador de imagem nunca roda perto das senhas."""
    if tipo_pelo_conteudo(dados) is None:
        raise ErroValidacao("Formato de foto desconhecido.")
    lado = max(16, min(int(lado), LADO_MAX_TELA))
    cab, carga = _executar(f"decodificar:{lado}", dados, tempo, comando)
    modo = cab.get("modo")
    if modo not in ("RGB", "RGBA"):
        raise ErroWorker("Resposta inválida do verificador de fotos.")
    largura = _inteiro(cab, "largura", 1, lado)
    altura = _inteiro(cab, "altura", 1, lado)
    if len(carga) != largura * altura * len(modo):
        raise ErroWorker("Resposta inválida do verificador de fotos.")
    return modo, largura, altura, carga


# --------------------------------------------------------------------------------------- processo separado ----

def _abrir(dados):
    """Abre com Pillow conferindo tudo ANTES de decodificar os pixels."""
    import warnings
    from PIL import Image, ImageFile, PngImagePlugin
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    PngImagePlugin.MAX_TEXT_CHUNK = 64 * 1024       # blocos de texto do PNG: pequenos (são jogados fora mesmo)
    PngImagePlugin.MAX_TEXT_MEMORY = 256 * 1024
    ImageFile.LOAD_TRUNCATED_IMAGES = False
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    tipo = tipo_pelo_conteudo(dados)
    if tipo is None:
        raise ErroValidacao("Só são aceitas fotos JPEG, PNG ou WebP.")
    try:
        im = Image.open(io.BytesIO(dados), formats=[_FORMATO_PIL[tipo]])
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ErroValidacao("A foto tem pixels demais (limite: 50 megapixels).") from None
    if im.format != _FORMATO_PIL[tipo]:
        raise ErroValidacao("O conteúdo do arquivo não bate com o tipo da foto.")
    largura, altura = im.size
    if largura < 1 or altura < 1 or largura > MAX_LADO or altura > MAX_LADO or largura * altura > MAX_PIXELS:
        raise ErroValidacao("A foto tem pixels demais (limite: 50 megapixels).")
    if getattr(im, "is_animated", False) or getattr(im, "n_frames", 1) != 1:
        raise ErroValidacao("Fotos animadas ou com vários quadros não são aceitas.")
    if tipo == "png":                               # PNG: confere a soma (CRC) de cada pedaço até o fim (IEND)
        Image.open(io.BytesIO(dados), formats=["PNG"]).verify()
    im.load()                                       # truncada ou danificada -> OSError/SyntaxError aqui
    return tipo, im


def _recriar(im, tipo):
    """Imagem NOVA só com os pixels (Image.frombytes): nenhum dado do arquivo original vem junto."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(im)
    tem_alfa = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
    if tipo == "jpeg" or not tem_alfa:
        modo = "L" if (tipo == "jpeg" and im.mode in ("L", "1")) else "RGB"
    else:
        modo = "RGBA"
    im = im.convert(modo)
    return Image.frombytes(modo, im.size, im.tobytes())


def _codificar(im, tipo):
    buf = io.BytesIO()
    if tipo == "jpeg":
        im.save(buf, "JPEG", quality=92)
    elif tipo == "png":
        im.save(buf, "PNG", compress_level=6)
    else:
        im.save(buf, "WEBP", quality=90, method=4)
    return buf.getvalue()


def _miniatura(im):
    mini = im.convert("RGB")
    mini.thumbnail((LADO_MINIATURA, LADO_MINIATURA))
    for qualidade in (80, 60, 40):
        buf = io.BytesIO()
        mini.save(buf, "JPEG", quality=qualidade)
        if buf.tell() <= MAX_MINIATURA:
            return buf.getvalue()
    return b""


def tarefa(op, dados):
    """Roda NO PROCESSO SEPARADO (chamada pelo processo_isolado.rodar_worker)."""
    tipo, im = _abrir(dados)
    if op == "reconstruir":
        nova = _recriar(im, tipo)
        foto = _codificar(nova, tipo)
        if len(foto) > MAX_SAIDA:
            raise ErroValidacao("A foto passa do limite de 25 MB depois de limpa.")
        mini = _miniatura(nova)
        return ({"ok": True, "tipo": tipo, "largura": nova.width, "altura": nova.height,
                 "tam_foto": len(foto), "tam_mini": len(mini)}, foto, mini)
    if op.startswith("decodificar:"):
        lado = max(16, min(int(op.split(":", 1)[1]), LADO_MAX_TELA))
        tem_alfa = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
        im = im.convert("RGBA" if tem_alfa else "RGB")
        im.thumbnail((lado, lado))
        return {"ok": True, "modo": im.mode, "largura": im.width, "altura": im.height}, im.tobytes()
    raise ErroValidacao("Operação desconhecida.")
