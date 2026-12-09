"""Ícones locais de marcas e sugestões offline para o Cofre."""
import hashlib
import io
import typing
import struct
import os
import re
import unicodedata

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk
import tkinter as tk


def normalizar(texto):
    """Converte texto em minúsculas ASCII e remove acentos, espaços e símbolos."""
    sem_acentos = unicodedata.normalize("NFKD", str(texto or ""))
    return re.sub(r"[^a-z0-9]+", "", sem_acentos.encode("ascii", "ignore").decode().casefold())

MARCAS = {
    "nubank": ("#820AD1", "Nu"), "itau": ("#EC7000", "Itaú"), "bradesco": ("#CC092F", "B"),
    "bancodobrasil": ("#F7D117", "BB"), "caixa": ("#005CA9", "CX"), "santander": ("#EC0000", "S"),
    "inter": ("#FF7A00", "I"), "c6bank": ("#242424", "C6"), "btgpactual": ("#001E62", "BTG"),
    "safra": ("#00205B", "S"), "sicredi": ("#3FA110", "Si"), "sicoob": ("#003641", "So"),
    "banrisul": ("#004B8D", "B"), "bancooriginal": ("#00A859", "O"), "neon": ("#00C8E6", "N"),
    "next": ("#00D95F", "N"), "willbank": ("#FFD400", "W"), "pagbank": ("#00A859", "PB"),
    "pagseguro": ("#00A859", "PS"), "picpay": ("#21C25E", "PP"), "mercadopago": ("#009EE3", "MP"),
    "paypal": ("#003087", "PP"), "pix": ("#32BCAD", "Pix"), "wise": ("#9FE870", "W"),
    "revolut": ("#0075EB", "R"), "bancopan": ("#0087CD", "P"), "banco24horas": ("#E30613", "24"),
    "ame": ("#E6007E", "A"), "recargapay": ("#00B1A9", "RP"), "99pay": ("#FFC20E", "99"),
    "stone": ("#00A868", "St"), "cielo": ("#00A3E0", "C"), "ton": ("#00D000", "T"),
    "sumup": ("#1D1F20", "SU"), "infinitepay": ("#00B140", "IP"),
    "xp": ("#111111", "XP"), "rico": ("#F26B21", "R"), "clear": ("#00A1E0", "C"),
    "nuinvest": ("#820AD1", "NI"), "genialinvestimentos": ("#00B2A9", "G"),
    "binance": ("#F0B90B", "B"), "mercadobitcoin": ("#F7931A", "MB"), "coinbase": ("#0052FF", "C"),
    "bitso": ("#2D9CDB", "B"), "metamask": ("#F6851B", "M"), "tradingview": ("#2962FF", "TV"),
    "instagram": ("#E4405F", "I"), "facebook": ("#1877F2", "f"), "whatsapp": ("#25D366", "W"),
    "telegram": ("#26A5E4", "T"), "x": ("#111111", "X"), "twitter": ("#1DA1F2", "T"),
    "tiktok": ("#111111", "TT"), "youtube": ("#FF0000", "YT"), "linkedin": ("#0A66C2", "in"),
    "pinterest": ("#E60023", "P"), "snapchat": ("#FFFC00", "S"), "reddit": ("#FF4500", "R"),
    "discord": ("#5865F2", "D"), "twitch": ("#9146FF", "T"), "threads": ("#111111", "@"),
    "kwai": ("#FF5000", "K"), "bluesky": ("#0085FF", "B"), "tumblr": ("#36465D", "t"),
    "signal": ("#3A76F0", "S"), "skype": ("#00AFF0", "S"), "messenger": ("#0084FF", "M"),
    "wechat": ("#07C160", "W"), "line": ("#06C755", "L"), "viber": ("#7360F2", "V"),
    "kick": ("#53FC18", "K"), "vk": ("#0077FF", "VK"), "quora": ("#B92B27", "Q"),
    "medium": ("#111111", "M"), "tinder": ("#FE3C72", "T"), "bumble": ("#FFC629", "B"),
    "badoo": ("#783BF9", "B"),
    "netflix": ("#E50914", "N"), "primevideo": ("#00A8E1", "PV"), "disneyplus": ("#113CCF", "D+"),
    "max": ("#002BE7", "max"), "hbomax": ("#5822B4", "HBO"), "globoplay": ("#F5253A", "G"),
    "paramountplus": ("#0064FF", "P+"), "appletv": ("#111111", "TV"), "crunchyroll": ("#F47521", "C"),
    "starplus": ("#0C1B3A", "S+"), "telecine": ("#E30613", "T"), "premiere": ("#00A859", "P"),
    "mubi": ("#111111", "M"), "plutotv": ("#FFD400", "P"), "tubi": ("#FA382F", "T"),
    "clarotv": ("#DA291C", "C"), "directv": ("#00A7E1", "D"), "skyplus": ("#E8003D", "S"),
    "vimeo": ("#1AB7EA", "V"), "dazn": ("#111111", "DZ"), "espn": ("#D00000", "E"),
    "looke": ("#E6007E", "L"), "univer": ("#00A3E0", "U"),
    "spotify": ("#1DB954", "S"), "deezer": ("#A238FF", "D"), "applemusic": ("#FA243C", "♪"),
    "youtubemusic": ("#FF0000", "YM"), "amazonmusic": ("#25D1DA", "AM"), "tidal": ("#111111", "T"),
    "soundcloud": ("#FF5500", "SC"), "audible": ("#F8991C", "A"), "napster": ("#111111", "N"),
    "google": ("#4285F4", "G"), "gmail": ("#EA4335", "M"), "googledrive": ("#1FA463", "D"),
    "googlecloud": ("#4285F4", "GC"), "outlook": ("#0078D4", "O"), "hotmail": ("#0078D4", "H"),
    "microsoft": ("#00A4EF", "MS"), "office365": ("#D83B01", "365"), "onedrive": ("#0078D4", "OD"),
    "teams": ("#6264A7", "T"), "azure": ("#0078D4", "Az"), "yahoo": ("#6001D2", "Y!"),
    "icloud": ("#3693F5", "iC"), "apple": ("#111111", "A"), "protonmail": ("#6D4AFF", "P"),
    "dropbox": ("#0061FF", "D"), "mega": ("#D9272E", "M"), "mediafire": ("#1299F3", "M"),
    "aws": ("#FF9900", "AWS"), "cloudflare": ("#F38020", "CF"), "digitalocean": ("#0080FF", "DO"),
    "github": ("#181717", "GH"), "gitlab": ("#FC6D26", "GL"), "bitbucket": ("#0052CC", "BB"),
    "stackoverflow": ("#F48024", "SO"), "npm": ("#CB3837", "npm"), "docker": ("#2496ED", "D"),
    "vercel": ("#111111", "▲"), "netlify": ("#00C7B7", "N"), "heroku": ("#430098", "H"),
    "chatgpt": ("#10A37F", "GPT"), "openai": ("#10A37F", "AI"), "claude": ("#D97757", "C"),
    "anthropic": ("#D97757", "A"), "gemini": ("#4285F4", "G"), "perplexity": ("#20808D", "P"),
    "midjourney": ("#111111", "MJ"), "huggingface": ("#FFD21E", "HF"),
    "notion": ("#111111", "N"), "slack": ("#4A154B", "S"), "zoom": ("#2D8CFF", "Z"),
    "canva": ("#00C4CC", "C"), "adobe": ("#FA0F00", "A"), "figma": ("#F24E1E", "F"),
    "trello": ("#0079BF", "T"), "asana": ("#F06A6A", "A"), "evernote": ("#00A82D", "E"),
    "googlemeet": ("#00897B", "M"), "calendly": ("#006BFF", "C"), "wordpress": ("#21759B", "W"),
    "wix": ("#0C6EFC", "W"), "shopify": ("#7AB55C", "S"), "godaddy": ("#1BDBDB", "G"),
    "hostinger": ("#673DE6", "H"), "registrobr": ("#00A859", "R"), "hostgator": ("#FFB300", "H"),
    "locaweb": ("#E30613", "L"), "umbler": ("#1E88E5", "U"), "kinghost": ("#F57C00", "K"),
    "amazon": ("#FF9900", "a"), "mercadolivre": ("#FFE600", "ML"), "shopee": ("#EE4D2D", "S"),
    "aliexpress": ("#E62E04", "Ali"), "magalu": ("#0086FF", "M"), "americanas": ("#E60014", "A"),
    "casasbahia": ("#0033A0", "CB"), "shein": ("#111111", "S"), "kabum": ("#FF6500", "K"),
    "olx": ("#6E0AD6", "OLX"), "temu": ("#FB7701", "T"), "amazonbr": ("#FF9900", "a"),
    "ifood": ("#EA1D2C", "iF"), "rappi": ("#FF441F", "R"), "ubereats": ("#06C167", "UE"),
    "ze": ("#FFC600", "Zé"), "americanasmarket": ("#E60014", "AM"), "carrefour": ("#004E9F", "C"),
    "pontofrio": ("#E30613", "PF"), "fastshop": ("#E30613", "FS"), "netshoes": ("#6A1B9A", "N"),
    "centauro": ("#E30613", "C"), "renner": ("#E30613", "R"), "zara": ("#111111", "Z"),
    "uber": ("#111111", "U"), "99": ("#FFC20E", "99"), "airbnb": ("#FF5A5F", "A"),
    "booking": ("#003B95", "B"), "decolar": ("#6A1B9A", "D"), "latam": ("#E30613", "L"),
    "gol": ("#FF7020", "G"), "azul": ("#0033A0", "Az"), "tripadvisor": ("#00AF87", "T"),
    "semparar": ("#00A859", "SP"), "conectcar": ("#E30613", "CC"), "waze": ("#33CCFF", "W"),
    "steam": ("#1B2838", "S"), "epicgames": ("#313131", "E"), "playstation": ("#003791", "PS"),
    "xbox": ("#107C10", "X"), "nintendo": ("#E60012", "N"), "riotgames": ("#D13639", "R"),
    "battlenet": ("#00AEFF", "B"), "ea": ("#FF4747", "EA"), "ubisoft": ("#0070FF", "U"),
    "roblox": ("#E2231A", "R"), "minecraft": ("#62B47A", "M"), "garena": ("#E31B23", "G"),
    "gog": ("#86328A", "G"), "origin": ("#F56C2D", "O"),
    "govbr": ("#1351B4", "gov"), "inss": ("#1351B4", "INSS"), "receitafederal": ("#1351B4", "RF"),
    "detran": ("#1351B4", "DT"), "sus": ("#1351B4", "SUS"), "cnh": ("#1351B4", "CNH"),
    "fgts": ("#005CA9", "FGTS"), "carteiradetrabalho": ("#1351B4", "CT"),
    "cartorio": ("#6B4F2A", "C"), "serasa": ("#C8102E", "S"), "spc": ("#0057A8", "SPC"),
    "sefaz": ("#1351B4", "SF"),
    "vivo": ("#660099", "V"), "claro": ("#DA291C", "C"), "tim": ("#004691", "TIM"),
    "oi": ("#FF6600", "oi"), "net": ("#F47920", "N"), "sabesp": ("#0072BC", "S"),
    "enel": ("#E30613", "E"), "cpfl": ("#00923F", "C"), "light": ("#F5A800", "L"),
    "equatorial": ("#00923F", "E"), "copel": ("#0072BC", "C"), "cemig": ("#00923F", "C"),
    "gympass": ("#FF5A00", "G"), "totalpass": ("#00A859", "TP"), "smartfit": ("#FFC400", "SF"),
    "unimed": ("#00995D", "U"), "amil": ("#00A3E0", "A"), "sulamerica": ("#FF6A00", "SA"),
    "hapvida": ("#00A859", "H"), "duolingo": ("#58CC02", "D"), "udemy": ("#A435F0", "U"),
    "coursera": ("#0056D2", "C"), "alura": ("#1C4DA1", "A"), "hotmart": ("#F04E23", "H"),
    "kiwify": ("#00A859", "K"), "eduzz": ("#FF6A00", "E"), "moodle": ("#F98012", "M"),
}

MARCAS_EXTRA = {
    "crefisa": ("#00A859", "Cr"), "bmg": ("#F26B21", "BMG"), "agibank": ("#00A3E0", "Agi"),
    "daycoval": ("#003B71", "Day"), "bancomercantil": ("#E30613", "Me"), "bancopine": ("#00A859", "Pi"),
    "bancobv": ("#0051A5", "BV"), "bancovotorantim": ("#0051A5", "BV"), "bancomaster": ("#1D1F20", "Ma"),
    "bancopaulista": ("#E30613", "BP"), "bancobradescard": ("#CC092F", "Bc"), "bancofibra": ("#00205B", "Fi"),
    "bancoabc": ("#00205B", "ABC"), "bancomodal": ("#1D1F20", "Mo"), "bancoc6": ("#242424", "C6"),
    "banese": ("#00A859", "Bn"), "banestes": ("#0051A5", "Bs"), "bancodonordeste": ("#E30613", "BNB"),
    "bancodaamazonia": ("#00A859", "BA"), "brb": ("#0051A5", "BRB"), "bancoarbi": ("#E30613", "Ar"),
    "facta": ("#00A859", "Fa"), "omni": ("#F26B21", "Om"), "solfacil": ("#00B140", "Sf"),
    "creditas": ("#00C896", "Cr"), "geru": ("#00A3E0", "Ge"), "simplic": ("#1D1F20", "Si"),
    "serasaemprestimos": ("#C8102E", "SE"), "consignado": ("#1351B4", "Con"),
    "visa": ("#1A1F71", "Vi"), "mastercard": ("#EB001B", "MC"), "elo": ("#00A4E0", "Elo"),
    "americanexpress": ("#006FCF", "Ax"), "hipercard": ("#B3131B", "Hi"), "alelo": ("#00A859", "Al"),
    "sodexo": ("#E30613", "So"), "ticket": ("#E30613", "Ti"), "vr": ("#00A859", "VR"),
    "ben": ("#6A1B9A", "Be"), "flash": ("#FF5A00", "Fl"), "pluxee": ("#E30613", "Pl"),
    "applepay": ("#111111", "Pay"), "googlepay": ("#4285F4", "GPay"), "samsungpay": ("#1428A0", "SP"),
    "mercadocredito": ("#009EE3", "MC"), "bancointer": ("#FF7A00", "I"), "nubankcartao": ("#820AD1", "Nu"),
    "portoseguro": ("#0051A5", "Po"), "azulseguros": ("#0033A0", "Az"), "tokiomarine": ("#E30613", "TM"),
    "allianz": ("#003781", "Al"), "liberty": ("#1D1F20", "Li"), "mapfre": ("#E30613", "Ma"),
    "bradescoseguros": ("#CC092F", "BS"), "itauseguros": ("#EC7000", "IS"), "youse": ("#00B2A9", "Yo"),
    "qualicorp": ("#E30613", "Qu"), "notredame": ("#00A3E0", "ND"), "prevent": ("#00A859", "PS"),
    "loterias": ("#005CA9", "LC"), "megasena": ("#209869", "MS"), "lotofacil": ("#930089", "LF"),
    "betano": ("#FF6A00", "Be"), "bet365": ("#027B5B", "365"), "betnacional": ("#00A859", "BN"),
    "blaze": ("#E30613", "Bl"), "pixbet": ("#00A859", "Px"), "sportingbet": ("#0051A5", "Sp"),
    "estrelabet": ("#FFC400", "Es"), "superbet": ("#E30613", "Su"), "novibet": ("#0051A5", "No"),
    "onlyfans": ("#00AFF0", "OF"), "patreon": ("#FF424D", "Pa"), "kofi": ("#FF5E5B", "Ko"),
    "tiktokshop": ("#111111", "TS"), "shopeeseller": ("#EE4D2D", "Sh"), "olxpay": ("#6E0AD6", "OP"),
    "imo": ("#0084FF", "imo"), "zalo": ("#0068FF", "Za"), "clubhouse": ("#F2E8D5", "Ch"),
    "linktree": ("#43E660", "Lt"), "behance": ("#1769FF", "Be"), "dribbble": ("#EA4C89", "Dr"),
    "deviantart": ("#05CC47", "DA"), "flickr": ("#0063DC", "Fl"), "goodreads": ("#553B08", "Gr"),
    "letterboxd": ("#00E054", "Lb"), "imdb": ("#F5C518", "IM"), "rottentomatoes": ("#FA320A", "RT"),
    "globoplayplus": ("#F5253A", "G+"), "sportv": ("#00A859", "Sp"), "combate": ("#E30613", "Co"),
    "bandplay": ("#0051A5", "Bp"), "recordplus": ("#E30613", "R+"), "sbtvideos": ("#FFC400", "SB"),
    "nowonline": ("#E30613", "Now"), "sky": ("#E8003D", "Sk"), "oitv": ("#FF6600", "Oi"),
    "vivotv": ("#660099", "VT"), "meliplus": ("#FFE600", "M+"), "nick": ("#FF6600", "Ni"),
    "discoveryplus": ("#2175D9", "D+"), "amcplus": ("#111111", "AMC"), "peacock": ("#111111", "Pe"),
    "hulu": ("#1CE783", "Hu"), "viki": ("#00A4E0", "Vi"), "kocowa": ("#E30613", "Ko"),
    "bandcamp": ("#629AA9", "Bc"), "twitchprime": ("#9146FF", "Tp"), "kindle": ("#F8991C", "Ki"),
    "kobo": ("#BF0000", "Ko"), "skeelo": ("#E30613", "Sk"), "scribd": ("#1E7B85", "Sc"),
    "epicgamesstore": ("#313131", "E"), "eaplay": ("#FF4747", "EA"), "xboxlive": ("#107C10", "X"),
    "psplus": ("#003791", "PS+"), "nintendoswitch": ("#E60012", "NS"), "rockstar": ("#FCAF17", "R*"),
    "bethesda": ("#111111", "Be"), "blizzard": ("#00AEFF", "Bz"), "valorant": ("#FD4556", "Va"),
    "freefire": ("#FFC400", "FF"), "pubg": ("#F2A900", "PU"), "fortnite": ("#3A1C71", "Fn"),
    "genshin": ("#5C8DFF", "Ge"), "mobilelegends": ("#E30613", "ML"), "clashroyale": ("#0F6FCF", "CR"),
    "clashofclans": ("#2E8B57", "CoC"), "supercell": ("#1D1F20", "Su"), "wargaming": ("#E30613", "Wg"),
    "gamersclub": ("#FF6A00", "GC"), "faceit": ("#FF5500", "Fa"), "hltv": ("#111111", "HL"),
    "cs2": ("#F2A900", "CS"), "dota2": ("#E30613", "D2"), "leagueoflegends": ("#C89B3C", "LoL"),
    "correios": ("#FFC400", "Co"), "totalexpress": ("#E30613", "TE"), "jadlog": ("#E30613", "Ja"),
    "loggi": ("#00A3E0", "Lo"), "melhorenvio": ("#0051A5", "ME"), "mercadoenvios": ("#FFE600", "ME"),
    "rastreamento": ("#FFC400", "Ra"), "azulcargo": ("#0033A0", "AC"), "gollog": ("#FF7020", "GL"),
    "tembici": ("#E30613", "Te"), "yellow": ("#FFE600", "Ye"), "bird": ("#111111", "Bi"),
    "maxima": ("#FFC400", "Mx"), "estapar": ("#E30613", "Es"), "zonaazul": ("#0051A5", "ZA"),
    "dpvat": ("#1351B4", "DP"), "cnhdigital": ("#1351B4", "CNHD"),
    "carteiradigitaldetransito": ("#1351B4", "CDT"), "detranmg": ("#1351B4", "DT"),
    "detransp": ("#1351B4", "DT"), "detranrj": ("#1351B4", "DT"), "ipva": ("#1351B4", "IPVA"),
    "iptu": ("#1351B4", "IPTU"), "prefeitura": ("#1351B4", "Pf"), "tribunal": ("#1351B4", "TJ"),
    "tjsp": ("#1351B4", "TJ"), "pje": ("#1351B4", "PJe"), "esaj": ("#1351B4", "eSAJ"),
    "certidao": ("#6B4F2A", "Cert"), "cartoriodigital": ("#6B4F2A", "CD"),
    "registrocivil": ("#6B4F2A", "RC"), "receitaws": ("#1351B4", "RW"), "cpf": ("#1351B4", "CPF"),
    "cnpj": ("#1351B4", "CNPJ"), "mei": ("#1351B4", "MEI"), "simplesnacional": ("#1351B4", "SN"),
    "nfe": ("#1351B4", "NFe"), "nfce": ("#1351B4", "NFCe"), "esocial": ("#1351B4", "eS"),
    "caixatem": ("#005CA9", "CT"), "bolsafamilia": ("#005CA9", "BF"), "cadunico": ("#1351B4", "CU"),
    "meuinss": ("#1351B4", "MI"),
}
MARCAS = {**MARCAS_EXTRA, **MARCAS}

ALIASES = {
    "bb": "bancodobrasil", "bancodobrasil": "bancodobrasil", "itauunibanco": "itau",
    "caixaeconomica": "caixa", "caixaeconomicafederal": "caixa", "cef": "caixa", "c6": "c6bank",
    "btg": "btgpactual", "mp": "mercadopago", "mercadolivre": "mercadolivre", "meli": "mercadolivre",
    "ml": "mercadolivre", "hbo": "hbomax", "gov": "govbr", "governo": "govbr", "yt": "youtube",
    "fb": "facebook", "insta": "instagram", "zap": "whatsapp", "wpp": "whatsapp", "tt": "tiktok",
    "primevideo": "primevideo", "amazonprime": "primevideo", "prime": "primevideo", "disney": "disneyplus",
    "paramount": "paramountplus", "star": "starplus", "apple tv": "appletv", "gdrive": "googledrive",
    "drive": "googledrive", "gcloud": "googlecloud", "ms": "microsoft", "office": "office365",
    "m365": "office365", "gpt": "chatgpt", "epic": "epicgames", "psn": "playstation",
    "ps": "playstation", "riot": "riotgames", "receita": "receitafederal",
    "ir": "receitafederal", "carteira": "carteiradetrabalho", "ctps": "carteiradetrabalho",
    "ifoods": "ifood", "ubere": "ubereats", "noventaenove": "99",
}

ALIASES_EXTRA = {
    "bancobmg": "bmg", "bancocrefisa": "crefisa", "agi": "agibank", "bancoagibank": "agibank",
    "bancodaycoval": "daycoval", "pan": "bancopan", "bv": "bancobv", "mastercardbr": "mastercard",
    "amex": "americanexpress", "gpay": "googlepay", "porto": "portoseguro", "tokio": "tokiomarine",
    "notre": "notredame", "prevent": "prevent", "bet": "bet365", "betnac": "betnacional",
    "ml": "mercadolivre", "ps5": "playstation", "ps4": "playstation", "ff": "freefire",
    "lol": "leagueoflegends", "valo": "valorant", "cs": "cs2", "csgo": "cs2", "dota": "dota2",
    "coc": "clashofclans", "cr": "clashroyale", "gc": "gamersclub", "eaf": "ea",
    "correio": "correios", "ect": "correios", "mercadoenvio": "mercadoenvios",
    "e-social": "esocial", "pjeweb": "pje", "tjrj": "tribunal", "tjmg": "tribunal", "trf": "tribunal",
}
ALIASES = {**ALIASES_EXTRA, **ALIASES}

# Entradas que eram SEPARADAS para o MESMO serviço (ex.: "twitter" e "x"): viram um item único. O nome antigo continua
# funcionando como apelido (digitar "Twitter" acha o "X"), mas não aparece mais como sugestão repetida.
UNIFICAR = {
    "twitter": "x", "amazonbr": "amazon", "bancointer": "inter", "bancoc6": "c6bank",
    "bancovotorantim": "bancobv", "nubankcartao": "nubank", "epicgamesstore": "epicgames",
    "xboxlive": "xbox", "psplus": "playstation", "nintendoswitch": "nintendo", "eaplay": "ea",
    "globoplayplus": "globoplay", "skyplus": "sky", "pagseguro": "pagbank", "mercadocredito": "mercadopago",
    "cnhdigital": "cnh", "carteiradigitaldetransito": "cnh", "detranmg": "detran", "detransp": "detran",
    "detranrj": "detran", "cartoriodigital": "cartorio", "meuinss": "inss",
}
for _duplicada, _unica in UNIFICAR.items():
    MARCAS.pop(_duplicada, None)
    ALIASES[_duplicada] = _unica
ALIASES.update({"xtwitter": "x", "xcom": "x", "twitterx": "x"})

# GRUPO de cada marca: UMA fonte só (antes havia outra lista de palavras no cofre_senhas.py e as duas divergiam:
# 177 de 438 marcas sugeridas ficavam sem grupo). O teste teste_marcas_grupos.py garante que TODA marca tem grupo.
GRUPOS = {
    "Banco": (
        "nubank itau bradesco bancodobrasil caixa santander inter c6bank btgpactual safra sicredi sicoob banrisul "
        "bancooriginal neon next willbank pagbank picpay mercadopago paypal pix wise revolut bancopan banco24horas "
        "ame recargapay 99pay stone cielo ton sumup infinitepay xp rico clear nuinvest genialinvestimentos binance "
        "mercadobitcoin coinbase bitso metamask tradingview crefisa bmg agibank daycoval bancomercantil bancopine "
        "bancobv bancomaster bancopaulista bancobradescard bancofibra bancoabc bancomodal banese banestes "
        "bancodonordeste bancodaamazonia brb bancoarbi facta omni solfacil creditas geru simplic serasaemprestimos "
        "consignado visa mastercard elo americanexpress hipercard alelo sodexo ticket vr ben flash pluxee applepay "
        "googlepay samsungpay portoseguro azulseguros tokiomarine allianz liberty mapfre bradescoseguros "
        "itauseguros youse"),
    "Redes sociais": (
        "instagram facebook whatsapp telegram x tiktok linkedin pinterest snapchat reddit discord twitch threads "
        "kwai bluesky tumblr signal skype messenger wechat line viber kick vk quora medium tinder bumble badoo "
        "onlyfans patreon kofi imo zalo clubhouse linktree behance dribbble deviantart flickr goodreads letterboxd"),
    "E-mail": (
        "google gmail googledrive outlook hotmail microsoft office365 onedrive yahoo icloud apple protonmail "
        "dropbox mega mediafire"),
    "Trabalho": (
        "github gitlab bitbucket stackoverflow npm docker vercel netlify heroku chatgpt openai claude anthropic "
        "gemini perplexity midjourney huggingface notion slack zoom canva adobe figma trello asana evernote "
        "googlemeet calendly wordpress wix shopify godaddy hostinger registrobr hostgator locaweb umbler kinghost "
        "teams azure aws cloudflare digitalocean googlecloud"),
    "Streaming": (
        "netflix primevideo disneyplus max hbomax globoplay paramountplus appletv crunchyroll starplus telecine "
        "premiere mubi plutotv tubi clarotv directv sky looke univer vimeo dazn espn youtube spotify deezer "
        "applemusic youtubemusic amazonmusic tidal soundcloud audible napster sportv combate bandplay recordplus "
        "sbtvideos nowonline oitv vivotv meliplus nick discoveryplus amcplus peacock hulu viki kocowa bandcamp "
        "twitchprime kindle kobo skeelo scribd imdb rottentomatoes"),
    "Jogos": (
        "steam epicgames playstation xbox nintendo riotgames battlenet ea ubisoft roblox minecraft garena gog "
        "origin rockstar bethesda blizzard valorant freefire pubg fortnite genshin mobilelegends clashroyale "
        "clashofclans supercell wargaming gamersclub faceit hltv cs2 dota2 leagueoflegends betano bet365 "
        "betnacional blaze pixbet sportingbet estrelabet superbet novibet loterias megasena lotofacil"),
    "Compras": (
        "amazon mercadolivre shopee aliexpress magalu americanas casasbahia shein kabum olx temu ifood rappi "
        "ubereats ze americanasmarket carrefour pontofrio fastshop netshoes centauro renner zara tiktokshop "
        "shopeeseller olxpay correios totalexpress jadlog loggi melhorenvio mercadoenvios rastreamento azulcargo "
        "gollog"),
    "Governo": (
        "govbr inss receitafederal detran sus cnh fgts carteiradetrabalho cartorio serasa spc sefaz dpvat ipva "
        "iptu prefeitura tribunal tjsp pje esaj certidao registrocivil receitaws cpf cnpj mei simplesnacional "
        "nfe nfce esocial caixatem bolsafamilia cadunico"),
    "Viagens e transporte": (
        "uber 99 airbnb booking decolar latam gol azul tripadvisor semparar conectcar waze tembici yellow bird "
        "maxima estapar zonaazul"),
    "Contas e serviços": "vivo claro tim oi net sabesp enel cpfl light equatorial copel cemig",
    "Saúde e bem-estar": (
        "gympass totalpass smartfit unimed amil sulamerica hapvida notredame prevent qualicorp"),
    "Educação": "duolingo udemy coursera alura hotmart kiwify eduzz moodle",
}
GRUPO_DA_MARCA = {chave: grupo for grupo, chaves in GRUPOS.items() for chave in chaves.split()}

NOMES = {
    "bancodobrasil": "Banco do Brasil", "mercadopago": "Mercado Pago", "primevideo": "Prime Video",
    "disneyplus": "Disney+", "hbomax": "HBO Max", "googledrive": "Google Drive",
    "receitafederal": "Receita Federal", "govbr": "Gov.br", "ifood": "iFood",
    "youtubemusic": "YouTube Music", "c6bank": "C6 Bank", "btgpactual": "BTG Pactual",
    "bancooriginal": "Banco Original", "bancopan": "Banco Pan", "banco24horas": "Banco24Horas",
    "genialinvestimentos": "Genial Investimentos", "mercadobitcoin": "Mercado Bitcoin",
    "paramountplus": "Paramount+", "appletv": "Apple TV", "crunchyroll": "Crunchyroll",
    "starplus": "Star+", "googlecloud": "Google Cloud", "office365": "Office 365",
    "protonmail": "Proton Mail", "digitalocean": "DigitalOcean", "stackoverflow": "Stack Overflow",
    "epicgames": "Epic Games", "riotgames": "Riot Games", "ubereats": "Uber Eats",
    "americanasmarket": "Americanas Market", "tripadvisor": "Tripadvisor",
    "semparar": "Sem Parar", "conectcar": "ConectCar", "govbr": "Gov.br",
    "receitafederal": "Receita Federal", "carteiradetrabalho": "Carteira de Trabalho",
    "totalpass": "TotalPass", "smartfit": "Smart Fit",
}
NOMES.update({
    "x": "X (Twitter)", "whatsapp": "WhatsApp", "youtube": "YouTube", "tiktok": "TikTok", "linkedin": "LinkedIn",
    "paypal": "PayPal", "picpay": "PicPay", "pagbank": "PagBank", "itau": "Itaú", "inter": "Banco Inter",
    "bancobv": "Banco BV", "playstation": "PlayStation", "ea": "EA", "gog": "GOG", "pubg": "PUBG",
    "cs2": "Counter-Strike 2", "dota2": "Dota 2", "leagueoflegends": "League of Legends", "freefire": "Free Fire",
    "clashroyale": "Clash Royale", "clashofclans": "Clash of Clans", "mobilelegends": "Mobile Legends",
    "gamersclub": "Gamers Club", "faceit": "FACEIT", "hltv": "HLTV", "battlenet": "Battle.net",
    "github": "GitHub", "gitlab": "GitLab", "chatgpt": "ChatGPT", "openai": "OpenAI", "huggingface": "Hugging Face",
    "googlemeet": "Google Meet", "wordpress": "WordPress", "godaddy": "GoDaddy", "hostgator": "HostGator",
    "registrobr": "Registro.br", "kinghost": "KingHost", "icloud": "iCloud", "onedrive": "OneDrive",
    "mediafire": "MediaFire", "teams": "Microsoft Teams", "aws": "AWS", "mega": "MEGA",
    "aliexpress": "AliExpress", "casasbahia": "Casas Bahia", "pontofrio": "Ponto Frio", "fastshop": "Fast Shop",
    "kabum": "KaBuM!", "ze": "Zé Delivery", "olx": "OLX", "shopeeseller": "Shopee Seller",
    "tiktokshop": "TikTok Shop", "olxpay": "OLX Pay", "totalexpress": "Total Express",
    "melhorenvio": "Melhor Envio", "mercadoenvios": "Mercado Envios", "azulcargo": "Azul Cargo",
    "zonaazul": "Zona Azul", "latam": "LATAM", "gol": "GOL", "booking": "Booking.com", "inss": "INSS",
    "fgts": "FGTS", "sus": "SUS", "cnh": "CNH", "spc": "SPC", "sefaz": "Sefaz", "dpvat": "DPVAT", "ipva": "IPVA",
    "iptu": "IPTU", "tjsp": "TJSP", "pje": "PJe", "esaj": "e-SAJ", "cpf": "CPF", "cnpj": "CNPJ", "mei": "MEI",
    "simplesnacional": "Simples Nacional", "nfe": "NF-e", "nfce": "NFC-e", "esocial": "eSocial",
    "caixatem": "Caixa Tem", "bolsafamilia": "Bolsa Família", "cadunico": "CadÚnico",
    "registrocivil": "Registro Civil", "receitaws": "ReceitaWS", "cartorio": "Cartório", "certidao": "Certidão",
    "serasaemprestimos": "Serasa Empréstimos", "tim": "TIM", "cpfl": "CPFL", "sulamerica": "SulAmérica",
    "notredame": "NotreDame Intermédica", "bancodonordeste": "Banco do Nordeste",
    "bancodaamazonia": "Banco da Amazônia", "bancomercantil": "Banco Mercantil", "bancopine": "Banco Pine",
    "bancomaster": "Banco Master", "bancopaulista": "Banco Paulista", "bancobradescard": "Bradescard",
    "bancofibra": "Banco Fibra", "bancoabc": "Banco ABC", "bancomodal": "Banco Modal", "bancoarbi": "Banco Arbi",
    "brb": "BRB", "bmg": "Banco BMG", "solfacil": "Solfácil", "vr": "VR", "applepay": "Apple Pay",
    "googlepay": "Google Pay", "samsungpay": "Samsung Pay", "americanexpress": "American Express",
    "portoseguro": "Porto Seguro", "azulseguros": "Azul Seguros", "tokiomarine": "Tokio Marine",
    "liberty": "Liberty Seguros", "bradescoseguros": "Bradesco Seguros", "itauseguros": "Itaú Seguros",
    "prevent": "Prevent Senior", "loterias": "Loterias Caixa", "megasena": "Mega-Sena", "lotofacil": "Lotofácil",
    "bet365": "bet365", "estrelabet": "Estrela Bet", "onlyfans": "OnlyFans", "kofi": "Ko-fi", "imo": "imo",
    "deviantart": "DeviantArt", "imdb": "IMDb", "rottentomatoes": "Rotten Tomatoes", "sportv": "SporTV",
    "bandplay": "Band Play", "recordplus": "Record Plus", "sbtvideos": "SBT Vídeos", "nowonline": "NOW",
    "oitv": "Oi TV", "vivotv": "Vivo TV", "meliplus": "Meli Plus", "discoveryplus": "Discovery+", "amcplus": "AMC+",
    "twitchprime": "Twitch Prime", "clarotv": "Claro TV", "directv": "DirecTV", "amazonmusic": "Amazon Music",
    "applemusic": "Apple Music", "plutotv": "Pluto TV", "dazn": "DAZN", "espn": "ESPN", "mubi": "MUBI",
    "soundcloud": "SoundCloud", "tidal": "TIDAL", "wechat": "WeChat", "vk": "VK", "metamask": "MetaMask",
    "tradingview": "TradingView", "infinitepay": "InfinitePay", "recargapay": "RecargaPay", "sumup": "SumUp",
    "99pay": "99Pay", "willbank": "Will Bank", "nuinvest": "NuInvest", "xp": "XP", "rockstar": "Rockstar Games",
    "genshin": "Genshin Impact", "bitbucket": "Bitbucket", "stackoverflow": "Stack Overflow", "npm": "npm",
    "oi": "Oi", "net": "Net", "light": "Light", "amazon": "Amazon", "nubank": "Nubank",
})

# todo nome de exibição também é um apelido: o que a sugestão escreve no campo sempre volta para a mesma marca
_ALIAS_NORMALIZADOS = {normalizar(alias): chave for alias, chave in ALIASES.items()
                       if normalizar(alias) and chave in MARCAS}
for _chave, _nome in NOMES.items():
    if _chave in MARCAS and normalizar(_nome):
        _ALIAS_NORMALIZADOS.setdefault(normalizar(_nome), _chave)


def _nome_exibicao(chave):
    if chave in NOMES:
        return NOMES[chave]
    return chave[:1].upper() + chave[1:]


def _chave_exata(nome):
    """Marca cujo apelido ou nome é exatamente este texto (já normalizado)."""
    chave = _ALIAS_NORMALIZADOS.get(nome)
    if chave:
        return chave
    return nome if nome in MARCAS else None


def achar_marca(texto):
    """Resolve uma marca: apelido/nome exato; senão, nome que COMEÇA ou TERMINA com uma marca de 4+ letras
    ('Netflix Brasil', 'Meu Itaú'); senão, o começo digitado de uma marca ('spot' -> Spotify). Trecho curto no
    meio do texto não vale (antes, qualquer nome com um 'x' virava o ícone do X)."""
    nome = normalizar(texto)
    if not nome:
        return None
    chave = _chave_exata(nome)
    if chave:
        return chave
    if len(nome) < 3:
        return None
    contida = None
    for marca in MARCAS:
        if len(marca) >= 4 and (nome.startswith(marca) or nome.endswith(marca)):
            if contida is None or len(marca) > len(contida):
                contida = marca
    if contida:
        return contida
    comeco = None
    for marca in MARCAS:
        if marca.startswith(nome) and (comeco is None or len(marca) < len(comeco)):
            comeco = marca
    return comeco


def grupo_da_marca(texto):
    """Grupo recomendado para o nome digitado ('PlayStation' -> 'Jogos'), ou None se não reconhece. Só vale
    reconhecimento EXATO (nome inteiro, ou uma palavra / duas palavras seguidas do texto); nunca por trecho."""
    nome = normalizar(texto)
    if not nome:
        return None
    chave = _chave_exata(nome)
    if chave is None:
        palavras = [p for p in (normalizar(x) for x in re.split(r"[\W_]+", str(texto or ""))) if p]
        for a, b in zip(palavras, palavras[1:]):
            chave = _chave_exata(a + b)
            if chave:
                break
        if chave is None:
            for p in palavras:
                if len(p) >= 2:
                    chave = _chave_exata(p)
                    if chave:
                        break
    return GRUPO_DA_MARCA.get(chave) if chave else None


def sugerir(texto, limite=6):
    """Retorna marcas iniciadas pelo termo, depois marcas que o contêm e aliases iniciados."""
    busca = normalizar(texto)
    if not busca or limite <= 0:
        return []
    encontradas = []
    vistas = set()

    def incluir(chave):
        if chave in MARCAS and chave not in vistas and len(encontradas) < limite:
            vistas.add(chave)
            encontradas.append((chave, _nome_exibicao(chave)))

    exata = _chave_exata(busca)
    if exata:                                   # o que foi digitado por inteiro vem primeiro (x -> X, não XP)
        incluir(exata)
    for chave in MARCAS:
        if chave.startswith(busca):
            incluir(chave)
    if len(busca) > 1:
        for chave in MARCAS:
            if busca in chave:
                incluir(chave)
    for alias in _ALIAS_NORMALIZADOS:
        if alias.startswith(busca):
            incluir(_ALIAS_NORMALIZADOS[alias])
    return encontradas


_CACHE_ICONES: dict[typing.Any, typing.Any] = {}


def _cor_da_marca(nome, chave):
    if chave:
        return MARCAS[chave][0], MARCAS[chave][1]
    chave_hash = normalizar(nome)
    digest = hashlib.md5(chave_hash.encode("utf-8"), usedforsecurity=False).digest()  # só escolhe a cor do ícone; nada de segurança
    return "#{:02X}{:02X}{:02X}".format(*digest[:3]), (str(nome or "").strip()[:1].upper() or "?")


def _pasta_do_windows():
    """Pasta do Windows pela API (NÃO pela variável WINDIR, que qualquer um troca para apontar uma fonte forjada)."""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.kernel32.GetSystemWindowsDirectoryW(buf, 260):
            return buf.value
    except (AttributeError, OSError):
        pass
    return r"C:\Windows"


_FONTES_SIGLA = (
    os.path.join(_pasta_do_windows(), "Fonts", "arialbd.ttf") if os.name == "nt" else "",
    os.path.join(_pasta_do_windows(), "Fonts", "segoeuib.ttf") if os.name == "nt" else "",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
)
_FONTE_SIGLA: list[typing.Any] = []


def _fonte_da_sigla():
    """Primeira fonte negrito que existe neste computador (Arial, Segoe UI, DejaVu...), ou None. Procurada uma vez só."""
    if not _FONTE_SIGLA:
        _FONTE_SIGLA.append(next((f for f in _FONTES_SIGLA if f and os.path.isfile(f)), None))
    return _FONTE_SIGLA[0]


def icone(nome, tam=24, master=None):
    """Cria um ícone de marca desenhado localmente e mantém PhotoImage vivo no cache."""
    tamanho = max(1, int(tam))
    chave = achar_marca(nome)
    normalizado = chave or normalizar(nome)
    cor, sigla = _cor_da_marca(nome, chave)
    if master is None:
        try:
            import tkinter as tk
            master = tk._default_root
        except ImportError:
            master = None
    interprete = id(master.tk) if master is not None else None
    identificador = normalizado or (str(nome or "").strip()[:1] or "?")
    cache_key = (identificador, tamanho, interprete)
    if cache_key in _CACHE_ICONES:
        return _CACHE_ICONES[cache_key]

    escala = 4
    lado = tamanho * escala
    fundo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    draw = ImageDraw.Draw(fundo)
    rgb = tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))
    draw.rounded_rectangle((0, 0, lado - 1, lado - 1), radius=max(1, lado // 5), fill=rgb + (255,))
    luminancia = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2])
    tinta = (0, 0, 0, 255) if luminancia > 170 else (255, 255, 255, 255)
    caminho_fonte = _fonte_da_sigla()
    try:
        fonte = ImageFont.truetype(caminho_fonte, max(8, int(lado * 0.42))) if caminho_fonte else None
    except OSError:
        caminho_fonte = None
        fonte = None
    if fonte is None:
        # sem fonte TrueType conhecida: a fonte padrão do Pillow em tamanho de verdade (a antiga, sem tamanho, tinha
        # ~10 px e virava um PONTO no meio do quadrado: o "ícone que não aparece")
        try:
            fonte = ImageFont.load_default(size=max(8, int(lado * 0.42)))
        except TypeError:                     # Pillow antigo (< 10.1) não aceita size
            fonte = ImageFont.load_default()
    texto = sigla or "?"
    margem = lado * 0.12
    try:
        if caminho_fonte:
            for tamanho_fonte in range(max(8, int(lado * 0.42)), 7, -2):
                fonte = ImageFont.truetype(caminho_fonte, tamanho_fonte)
                caixa = draw.textbbox((0, 0), texto, font=fonte)
                largura = caixa[2] - caixa[0]
                altura = caixa[3] - caixa[1]
                if largura <= lado - 2 * margem and altura <= lado - 2 * margem:
                    break
        caixa = draw.textbbox((0, 0), texto, font=fonte)
        largura = caixa[2] - caixa[0]
        altura = caixa[3] - caixa[1]
        draw.text(((lado - largura) / 2 - caixa[0], (lado - altura) / 2 - caixa[1]),
                  texto, font=fonte, fill=tinta)
    except (OSError, UnicodeEncodeError):
        draw.text((lado * 0.3, lado * 0.25), "?", font=ImageFont.load_default(), fill=tinta)
    resampling = getattr(Image, "Resampling", Image)
    imagem = fundo.resize((tamanho, tamanho), resampling.LANCZOS)
    kwargs = {"master": master} if master is not None else {}
    foto = ImageTk.PhotoImage(imagem, **kwargs)
    _CACHE_ICONES[cache_key] = foto
    return foto


class AutocompletarMarcas:
    """Sugestões acessíveis por teclado e mouse, sem janelas ou conexões extras."""

    def __init__(self, campo, previsualizacao, lista, limite=6):
        self.campo = campo
        self.previsualizacao = previsualizacao
        self._previsualizacao_em_grade = previsualizacao.winfo_manager() == "grid"
        self.lista = lista
        self.limite = max(1, int(limite))
        self.resultados = []
        self.indice = -1
        self._fechar_pendente = None
        self.botoes = []
        self.lista.columnconfigure(0, weight=1)
        for indice in range(self.limite):
            botao = tk.Button(
                self.lista, text="", compound="left", anchor="w", takefocus=0,
                font=("Segoe UI", 10), relief="flat", bd=0, highlightthickness=0,
                padx=8, pady=4, bg="#202430", fg="#f0f2f8",
                activebackground="#30374a", activeforeground="#ffffff",
                command=lambda i=indice: self.escolher(i))
            botao.grid(row=indice, column=0, sticky="ew")
            botao.grid_remove()
            self.botoes.append(botao)
        self.lista.grid_remove()
        self.campo.bind("<KeyRelease>", self._ao_digitar, add="+")
        self.campo.bind("<Down>", lambda evento: self._navegar(evento, 1), add="+")
        self.campo.bind("<Up>", lambda evento: self._navegar(evento, -1), add="+")
        self.campo.bind("<Return>", self._ao_enter, add="+")
        self.campo.bind("<Escape>", self._ao_escape, add="+")
        self.campo.bind("<FocusOut>", self._ao_perder_foco, add="+")
        self.atualizar_previsualizacao()

    def atualizar_previsualizacao(self):
        texto = self.campo.get().strip()
        if not texto:
            self.previsualizacao.configure(image="")
            self.previsualizacao.image = None
            if self._previsualizacao_em_grade:
                self.previsualizacao.grid_remove()
            return
        foto = icone(texto, 24, master=self.previsualizacao)
        self.previsualizacao.configure(image=foto)
        self.previsualizacao.image = foto
        if self._previsualizacao_em_grade:
            self.previsualizacao.grid()

    def atualizar(self):
        self.atualizar_previsualizacao()
        self.resultados = sugerir(self.campo.get(), self.limite)
        self.indice = -1
        if not self.resultados:
            self.fechar()
            return
        for indice, botao in enumerate(self.botoes):
            if indice >= len(self.resultados):
                botao.grid_remove()
                continue
            chave, nome = self.resultados[indice]
            foto = icone(chave, 24, master=botao)
            botao.configure(text=" " + nome, image=foto, bg="#202430")
            botao.image = foto
            botao.grid()
        self.lista.grid()

    def fechar(self):
        self.lista.grid_remove()
        for botao in self.botoes:
            botao.grid_remove()
        self.indice = -1
        self.resultados = []

    def escolher(self, indice):
        if not 0 <= indice < len(self.resultados):
            return
        _, nome = self.resultados[indice]
        self.campo.delete(0, "end")
        self.campo.insert(0, nome)
        self.atualizar_previsualizacao()
        self.fechar()
        self.campo.focus_set()

    def _ao_digitar(self, evento=None):
        if evento is None or evento.keysym not in ("Up", "Down", "Return", "Escape"):
            self.atualizar()

    def _navegar(self, evento, passo):
        if not self.resultados:
            self.resultados = sugerir(self.campo.get(), self.limite)
            if not self.resultados:
                return None
            for indice, (chave, nome) in enumerate(self.resultados):
                botao = self.botoes[indice]
                foto = icone(chave, 24, master=botao)
                botao.configure(text=" " + nome, image=foto)
                botao.image = foto
                botao.grid()
            self.lista.grid()
        self.indice = min(len(self.resultados) - 1, max(0, self.indice + passo))
        for indice, botao in enumerate(self.botoes):
            if indice < len(self.resultados):
                botao.configure(bg="#343d54" if indice == self.indice else "#202430")
        return "break"

    def _ao_enter(self, evento=None):
        if not self.resultados:
            return None
        self.escolher(self.indice if self.indice >= 0 else 0)
        return "break"

    def _ao_escape(self, evento=None):
        if self.resultados:
            self.fechar()
            return "break"
        return None

    def _ao_perder_foco(self, evento=None):
        if self._fechar_pendente is not None:
            try:
                self.campo.after_cancel(self._fechar_pendente)
            except tk.TclError:
                pass
        try:
            self._fechar_pendente = self.campo.after(150, self._fechar_se_foco_fora)
        except tk.TclError:
            self._fechar_pendente = None

    def _fechar_se_foco_fora(self):
        self._fechar_pendente = None
        try:
            foco = self.campo.winfo_toplevel().focus_get()
        except tk.TclError:
            foco = None
        if foco is not self.campo and foco not in self.botoes:
            self.fechar()



# ----------------------------------------------------------------------------------------------------------------------
# Aparência discreta (opcional): ícones ORIGINAIS e simples para a janela e a barra de tarefas.
# Só muda o título e o ícone da janela; o programa, o arquivo e o processo continuam se chamando CofreSenhas, e a tela
# de desbloqueio continua dizendo que ali se digita a senha do cofre. Nenhum nome, logo ou desenho de outra empresa:
# cada ícone é um quadrado arredondado com degradê e um desenho genérico colorido com sombra, feito aqui com a Pillow.
# ----------------------------------------------------------------------------------------------------------------------
APARENCIAS_DISCRETAS = (            # (chave, nome mostrado no título, cor de fundo) -- a posição na lista é o número salvo
    ("calculadora", "Calculadora", "#334155"),
    ("notas", "Bloco de Notas", "#2563eb"),
    ("pdf", "Leitor de PDF", "#b91c1c"),
    ("planilha", "Planilha de Contas", "#15803d"),
    ("agenda", "Agenda", "#b91c1c"),
    ("limpeza", "Limpeza Profunda", "#1d4ed8"),
    ("fotos", "Visualizador de Fotos", "#0e7490"),
    ("musica", "Player de Música", "#1d4ed8"),
    ("conversor", "Conversor de Unidades", "#4338ca"),
    ("clima", "Clima", "#0369a1"),
    ("arquivos", "Arquivos", "#a16207"),
    ("gravador", "Gravador de Voz", "#1e40af"),
    ("documento", "Documento de Texto", "#2563eb"),         # estilo de pacote de escritório: discretos entre os outros
    ("sistema", "Informações do Sistema", "#374151"),
    ("slides", "Apresentação de Slides", "#ea580c"),
)
TAMANHOS_ICONE_DISCRETO = (16, 24, 32, 48, 64, 128, 256)


def _rgb_hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _misturar(h, alvo, t):
    """Mistura a cor 'h' (#rrggbb) com 'alvo' (tupla RGB) na proporção t (0 a 1)."""
    a = _rgb_hex(h)
    return tuple(int(a[i] + (alvo[i] - a[i]) * t) for i in range(3))


def _desenho_discreto(chave, d, s, cor):
    """Desenha o símbolo colorido de cada aparência (num quadro de lado 's', coordenadas em frações de s).
    'd' desenha numa camada transparente; o contorno e a sombra são acrescentados depois por 'icone_discreto'.
    Desenhos originais (sem logo nem marca de terceiros): degradês suaves, cantos arredondados, estilo Windows 11."""
    import math
    PAPEL, PAPEL2, CINZA, ESCURO = "#fbfbfd", "#e2e8f0", "#94a3b8", "#1e293b"
    lw = max(2, s // 16)
    fino = max(1, lw - 1)

    def r(x0, y0, x1, y1, raio=0.04, **kw):
        d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], radius=raio * s, **kw)

    def linha(x0, y0, x1, y1, w=lw, fill=PAPEL):
        d.line([x0 * s, y0 * s, x1 * s, y1 * s], fill=fill, width=w)

    def bola(x0, y0, x1, y1, **kw):
        d.ellipse([x0 * s, y0 * s, x1 * s, y1 * s], **kw)

    def poli(*pts, **kw):
        d.polygon([(x * s, y * s) for x, y in pts], **kw)

    def gr(tipo, c1, c2, *a, raio=0.04):
        """Forma com degradê vertical (c1 em cima, c2 embaixo). tipo: 'r' retângulo, 'o' elipse, 'p' polígono."""
        m = Image.new("L", (s, s), 0)
        md = ImageDraw.Draw(m)
        if tipo == "r":
            md.rounded_rectangle([a[0] * s, a[1] * s, a[2] * s, a[3] * s], radius=raio * s, fill=255)
        elif tipo == "o":
            md.ellipse([a[0] * s, a[1] * s, a[2] * s, a[3] * s], fill=255)
        else:
            md.polygon([(a[k] * s, a[k + 1] * s) for k in range(0, len(a), 2)], fill=255)
        gm = Image.linear_gradient("L").resize((s, s))
        g = Image.composite(Image.new("RGBA", (s, s), _rgb_hex(c2) + (255,)),
                            Image.new("RGBA", (s, s), _rgb_hex(c1) + (255,)), gm)
        d._image.paste(g, (0, 0), m)

    def texto(x, y, t, alt, cor_t):
        """Escreve 't' centralizado em (x, y) se houver uma fonte; sem fonte não escreve nada (devolve False)."""
        for nome in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
            try:
                f = ImageFont.truetype(nome, max(6, int(alt * s)))
            except Exception:
                continue
            d.text((x * s, y * s), t, font=f, fill=cor_t, anchor="mm")
            return True
        return False

    def folha(borda, c1="#ffffff", c2="#eef2f7"):
        """Folha de papel com a ponta dobrada (canto superior direito), borda na cor 'borda'."""
        poli((0.24, 0.10), (0.62, 0.10), (0.80, 0.28), (0.80, 0.90), (0.24, 0.90), fill=borda)
        gr("p", c1, c2, 0.27, 0.13, 0.60, 0.13, 0.77, 0.30, 0.77, 0.87, 0.27, 0.87)
        poli((0.62, 0.10), (0.62, 0.28), (0.80, 0.28), fill=borda)
        poli((0.64, 0.17), (0.64, 0.26), (0.73, 0.26), fill=c2)

    if chave == "calculadora":
        gr("r", "#7c8da6", "#334155", 0.20, 0.10, 0.80, 0.90, raio=0.08)
        r(0.27, 0.17, 0.73, 0.33, raio=0.025, fill="#cbd5e1")
        r(0.29, 0.19, 0.71, 0.31, raio=0.02, fill="#e8eef5")
        texto(0.66, 0.255, "0", 0.11, "#1e293b")
        for i in range(4):
            for j in range(3):
                x, y = 0.27 + j * 0.115, 0.39 + i * 0.12
                gr("r", "#e2e8f0", "#94a3b8", x, y, x + 0.095, y + 0.095, raio=0.02)
        gr("r", "#fdba74", "#ea580c", 0.615, 0.39, 0.73, 0.50, raio=0.02)
        gr("r", "#fdba74", "#ea580c", 0.615, 0.51, 0.73, 0.83, raio=0.02)
    elif chave == "notas":
        gr("r", "#bfdbfe", "#60a5fa", 0.20, 0.14, 0.80, 0.90, raio=0.05)
        gr("r", "#ffffff", "#e8f0fb", 0.23, 0.20, 0.77, 0.87, raio=0.035)
        for k in range(5):
            linha(0.30, 0.38 + k * 0.095, 0.70 - (0.14 if k == 4 else 0), 0.38 + k * 0.095, w=fino, fill="#93c5fd")
        for x in (0.30, 0.40, 0.50, 0.60, 0.70):
            r(x - 0.018, 0.10, x + 0.018, 0.25, raio=0.018, fill="#475569")
            r(x - 0.008, 0.13, x + 0.008, 0.22, raio=0.008, fill="#cbd5e1")
    elif chave == "pdf":
        folha("#dc2626")
        r(0.14, 0.34, 0.58, 0.52, raio=0.03, fill="#dc2626")
        if not texto(0.36, 0.43, "PDF", 0.13, "#ffffff"):
            for k in range(3):
                r(0.19 + k * 0.125, 0.40, 0.27 + k * 0.125, 0.46, raio=0.01, fill=PAPEL)
        for k in range(3):
            linha(0.32, 0.64 + k * 0.07, 0.70 - k * 0.10, 0.64 + k * 0.07, w=fino, fill="#fca5a5")
    elif chave == "planilha":
        folha("#15803d")
        gr("r", "#22c55e", "#15803d", 0.27, 0.13, 0.60, 0.42, raio=0.0)
        poli((0.60, 0.13), (0.77, 0.30), (0.77, 0.42), (0.60, 0.42), fill="#16a34a")
        poli((0.62, 0.17), (0.62, 0.26), (0.73, 0.26), fill="#bbf7d0")
        if not texto(0.40, 0.29, "$", 0.20, "#ffffff"):
            linha(0.34, 0.22, 0.46, 0.22, fill="#ffffff")
        r(0.30, 0.50, 0.74, 0.82, raio=0.0, fill="#ffffff", outline="#16a34a", width=fino)
        for k in (0.60, 0.71):
            linha(0.30, k, 0.74, k, w=max(1, fino - 1), fill="#16a34a")
        for k in (0.45, 0.60):
            linha(k, 0.50, k, 0.82, w=max(1, fino - 1), fill="#16a34a")
        r(0.30, 0.50, 0.45, 0.60, raio=0.0, fill="#bbf7d0")
    elif chave == "agenda":
        gr("r", "#ffffff", "#e5eaf2", 0.16, 0.20, 0.84, 0.88, raio=0.08)
        gr("r", "#f87171", "#dc2626", 0.16, 0.20, 0.84, 0.40, raio=0.08)
        r(0.16, 0.32, 0.84, 0.40, raio=0.0, fill="#dc2626")
        for x in (0.32, 0.68):
            r(x - 0.035, 0.12, x + 0.035, 0.30, raio=0.035, fill="#cbd5e1", outline="#94a3b8", width=fino)
        for i in range(3):
            for j in range(3):
                x, y = 0.26 + j * 0.17, 0.48 + i * 0.12
                r(x, y, x + 0.11, y + 0.08, raio=0.02, fill="#3b82f6" if (i, j) == (1, 1) else "#cbd5e1")
    elif chave == "limpeza":                    # disco rígido (HD) com uma vassoura: limpeza profunda
        gr("r", "#d1d5db", "#4b5563", 0.10, 0.36, 0.84, 0.88, raio=0.07)
        r(0.14, 0.40, 0.80, 0.78, raio=0.05, fill="#e5e7eb")
        bola(0.22, 0.42, 0.62, 0.78, fill="#374151")
        bola(0.27, 0.47, 0.57, 0.73, fill="#9ca3af")
        bola(0.38, 0.55, 0.46, 0.65, fill="#374151")
        linha(0.52, 0.45, 0.46, 0.57, w=fino, fill="#e5e7eb")
        bola(0.16, 0.82, 0.20, 0.86, fill="#22c55e")
        for x in (0.60, 0.68, 0.76):
            r(x, 0.80, x + 0.04, 0.86, raio=0.005, fill="#9ca3af")
        linha(0.60, 0.50, 0.84, 0.14, w=lw + 2, fill="#1d4ed8")           # cabo da vassoura
        linha(0.62, 0.47, 0.84, 0.14, w=lw, fill="#60a5fa")
        poli((0.50, 0.46), (0.66, 0.44), (0.74, 0.58), (0.60, 0.84), (0.36, 0.86), fill="#f59e0b")   # cerdas
        poli((0.52, 0.52), (0.64, 0.50), (0.70, 0.60), (0.58, 0.78), (0.44, 0.78), fill="#fcd34d")
        for k in range(3):
            linha(0.46 + k * 0.05, 0.62, 0.42 + k * 0.05, 0.80, w=max(1, fino - 1), fill="#d97706")
    elif chave == "fotos":
        poli((0.30, 0.16), (0.88, 0.16), (0.88, 0.62), (0.30, 0.62), fill="#bfdbfe")
        gr("r", "#93c5fd", "#bfdbfe", 0.32, 0.12, 0.88, 0.60, raio=0.05)
        gr("r", "#ffffff", "#e5e7eb", 0.12, 0.30, 0.74, 0.86, raio=0.05)
        gr("r", "#7dd3fc", "#e0f2fe", 0.16, 0.34, 0.70, 0.82, raio=0.03)
        bola(0.50, 0.40, 0.62, 0.52, fill="#fbbf24")
        poli((0.16, 0.82), (0.16, 0.66), (0.32, 0.50), (0.48, 0.70), (0.56, 0.62), (0.70, 0.74), (0.70, 0.82),
             fill="#22c55e")
        poli((0.16, 0.82), (0.16, 0.70), (0.28, 0.58), (0.42, 0.82), fill="#15803d")
    elif chave == "musica":
        folha("#3b82f6", "#ffffff", "#e0ecfb")
        bola(0.31, 0.64, 0.46, 0.76, fill="#2563eb")
        bola(0.54, 0.58, 0.69, 0.70, fill="#2563eb")
        linha(0.455, 0.69, 0.455, 0.35, w=lw, fill="#2563eb")
        linha(0.675, 0.63, 0.675, 0.29, w=lw, fill="#2563eb")
        poli((0.45, 0.33), (0.68, 0.27), (0.68, 0.38), (0.45, 0.44), fill="#2563eb")
    elif chave == "conversor":
        poli((0.58, 0.10), (0.70, 0.06), (0.92, 0.28), (0.86, 0.38), fill="#e2e8f0")      # régua
        for k in range(4):
            linha(0.68 + k * 0.05, 0.14 + k * 0.05, 0.72 + k * 0.05, 0.10 + k * 0.05, w=max(1, fino - 1),
                  fill="#64748b")
        d.arc([0.10 * s, 0.14 * s, 0.62 * s, 0.62 * s], start=190, end=340, fill="#2563eb", width=lw + 2)
        poli((0.52, 0.12), (0.66, 0.30), (0.46, 0.30), fill="#2563eb")                    # seta de cima
        d.arc([0.36 * s, 0.34 * s, 0.88 * s, 0.84 * s], start=10, end=160, fill="#8b5cf6", width=lw + 2)
        poli((0.46, 0.84), (0.32, 0.66), (0.54, 0.66), fill="#8b5cf6")                    # seta de baixo
    elif chave == "clima":                      # sol atrás de uma nuvem azul
        for k in range(8):
            ang = k * math.pi / 4
            linha(0.68 + 0.17 * math.sin(ang), 0.30 - 0.17 * math.cos(ang),
                  0.68 + 0.25 * math.sin(ang), 0.30 - 0.25 * math.cos(ang), w=lw, fill="#fbbf24")
        gr("o", "#fde68a", "#f59e0b", 0.52, 0.14, 0.84, 0.46)
        gr("o", "#bae6fd", "#38bdf8", 0.10, 0.50, 0.40, 0.84)
        gr("o", "#bae6fd", "#38bdf8", 0.24, 0.36, 0.62, 0.80)
        gr("o", "#bae6fd", "#38bdf8", 0.50, 0.48, 0.86, 0.84)
        gr("r", "#bae6fd", "#38bdf8", 0.25, 0.60, 0.72, 0.84, raio=0.0)
        gr("r", "#bae6fd", "#7dd3fc", 0.22, 0.68, 0.80, 0.86, raio=0.07)
    elif chave == "arquivos":                   # pasta amarela com papéis aparecendo
        gr("r", "#fbbf24", "#d97706", 0.10, 0.18, 0.50, 0.40, raio=0.04)
        r(0.16, 0.26, 0.84, 0.62, raio=0.02, fill="#ffffff")
        r(0.20, 0.30, 0.80, 0.60, raio=0.02, fill="#e5e7eb")
        gr("r", "#fde68a", "#f59e0b", 0.10, 0.38, 0.90, 0.84, raio=0.06)
        linha(0.14, 0.40, 0.86, 0.40, w=fino, fill="#fef3c7")
    elif chave == "gravador":
        gr("o", "#60a5fa", "#1d4ed8", 0.08, 0.08, 0.92, 0.92)
        gr("r", "#ffffff", "#dbeafe", 0.40, 0.22, 0.60, 0.56, raio=0.10)
        for k in range(3):
            linha(0.43, 0.30 + k * 0.07, 0.57, 0.30 + k * 0.07, w=max(1, fino - 1), fill="#93c5fd")
        d.arc([0.32 * s, 0.34 * s, 0.68 * s, 0.68 * s], start=0, end=180, fill="#ffffff", width=lw)
        linha(0.50, 0.68, 0.50, 0.78, w=lw)
        linha(0.40, 0.79, 0.60, 0.79, w=lw)
        for dx in (-1, 1):
            d.arc([(0.50 + dx * 0.24 - 0.10) * s, 0.30 * s, (0.50 + dx * 0.24 + 0.10) * s, 0.58 * s],
                  start=300 if dx < 0 else 120, end=60 if dx < 0 else 240, fill="#bfdbfe", width=max(1, fino - 1))
    elif chave == "documento":
        folha("#2563eb")
        gr("r", "#60a5fa", "#1d4ed8", 0.12, 0.34, 0.50, 0.66, raio=0.04)
        if not texto(0.31, 0.50, "T", 0.24, "#ffffff"):
            linha(0.20, 0.42, 0.42, 0.42)
            linha(0.31, 0.42, 0.31, 0.58)
        for k in range(5):
            linha(0.54, 0.40 + k * 0.09, 0.73, 0.40 + k * 0.09, w=fino, fill="#93c5fd")
        for k in range(2):
            linha(0.32, 0.74 + k * 0.07, 0.72 - k * 0.14, 0.74 + k * 0.07, w=fino, fill="#93c5fd")
    elif chave == "sistema":                    # processador (CPU): pinos nos quatro lados, corpo roxo e núcleo
        for k in range(5):
            p = 0.28 + k * 0.11
            r(p - 0.022, 0.10, p + 0.022, 0.26, raio=0.01, fill="#cbd5e1")
            r(p - 0.022, 0.74, p + 0.022, 0.90, raio=0.01, fill="#cbd5e1")
            r(0.10, p - 0.022, 0.26, p + 0.022, raio=0.01, fill="#cbd5e1")
            r(0.74, p - 0.022, 0.90, p + 0.022, raio=0.01, fill="#cbd5e1")
        gr("r", "#8b5cf6", "#4c1d95", 0.20, 0.20, 0.80, 0.80, raio=0.07)
        r(0.26, 0.26, 0.74, 0.74, raio=0.04, outline="#c4b5fd", width=fino)
        gr("r", "#6d28d9", "#312e81", 0.32, 0.32, 0.68, 0.68, raio=0.03)
        if not texto(0.50, 0.50, "CPU", 0.11, "#ede9fe"):
            r(0.40, 0.40, 0.60, 0.60, raio=0.02, fill="#a78bfa")
    elif chave == "slides":
        folha("#ea580c")
        gr("r", "#fb923c", "#c2410c", 0.12, 0.34, 0.50, 0.66, raio=0.04)
        bola(0.20, 0.38, 0.42, 0.62, fill="#ffffff")
        d.pieslice([0.20 * s, 0.38 * s, 0.42 * s, 0.62 * s], start=-90, end=0, fill="#fdba74")
        for k in range(4):
            linha(0.54, 0.42 + k * 0.09, 0.73 - (0.08 if k % 2 else 0), 0.42 + k * 0.09, w=fino, fill="#fdba74")
        r(0.34, 0.74, 0.46, 0.82, raio=0.01, fill="#fdba74")
        r(0.50, 0.70, 0.62, 0.82, raio=0.01, fill="#fb923c")
    else:
        raise ValueError(f"Aparência discreta desconhecida: {chave}")


def nome_arquivo_discreto(chave):
    """Nome de arquivo do .exe para o disfarce 'chave' (ex.: 'Leitor de PDF.exe'): sem acento, só letras, números e
    espaço, nunca revela 'cofre'. Usado pelo instalador para o arquivo não aparecer como CofreSenhas.exe."""
    titulo = next((n for k, n, _c in APARENCIAS_DISCRETAS if k == chave), None)
    if titulo is None:
        raise ValueError(f"Aparência discreta desconhecida: {chave}")
    sem_acento = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode("ascii")
    base = "".join(ch for ch in sem_acento if ch.isalnum() or ch == " ").strip()
    return base + ".exe"


def ico_discreto(chave):
    """Bytes de um arquivo .ico (várias resoluções, cada imagem em PNG) com o ícone da aparência 'chave'.
    O instalador entrega este .ico ao compilador para o .exe já nascer com o ícone de disfarce."""
    imagens = []
    for tam in TAMANHOS_ICONE_DISCRETO:
        buf = io.BytesIO()
        icone_discreto(chave, tam).save(buf, format="PNG")
        imagens.append((tam, buf.getvalue()))
    cab = struct.pack("<HHH", 0, 1, len(imagens))
    desl = 6 + 16 * len(imagens)
    entradas, corpo = b"", b""
    for tam, png in imagens:
        entradas += struct.pack("<BBBBHHII", tam % 256, tam % 256, 0, 0, 1, 32, len(png), desl + len(corpo))
        corpo += png
    return cab + entradas + corpo


def _icone_pronto(chave, tam):
    """Ícone recortado da arte escolhida (PNG 128x128 em ICONES_PRONTOS, no fim do arquivo), ou None se a aparência
    não tem (PDF, Documento e Slides ficam desenhados por _desenho_discreto, sem logotipo de terceiros)."""
    b64 = ICONES_PRONTOS.get(chave)
    if not b64:
        return None
    import base64
    img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
    return img.resize((int(tam), int(tam)), Image.LANCZOS)


def icone_discreto(chave, tam=32):
    """Imagem (Pillow, RGBA) do ícone da aparência discreta 'chave', no tamanho 'tam' (lado em pixels).
    Estilo Windows 11 (Fluent): símbolo chapado e colorido, sem placa de fundo, com contorno fino e sombra suave. Desenha 4x maior e reduz, para bordas suaves em todos os tamanhos (16 a 256)."""
    cor = next((c for k, _n, c in APARENCIAS_DISCRETAS if k == chave), None)
    if cor is None:
        raise ValueError(f"Aparência discreta desconhecida: {chave}")
    pronto = _icone_pronto(chave, tam)
    if pronto is not None:
        return pronto
    s = max(16, int(tam)) * 4
    # Estilo Windows 11 (Fluent): só o símbolo, chapado, sobre fundo transparente (sem placa escura arredondada),
    # com um contorno fino na cor da aparência para o desenho claro não sumir em fundo branco nem preto.
    camada = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    _desenho_discreto(chave, ImageDraw.Draw(camada), s, cor)
    alfa = camada.getchannel("A")
    grosso = max(3, s // 40) | 1                      # MaxFilter exige tamanho ímpar
    contorno = Image.new("RGBA", (s, s), _misturar(cor, (0, 0, 0), 0.30) + (255,))
    contorno.putalpha(alfa.filter(ImageFilter.MaxFilter(grosso)))
    sombra = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sombra.putalpha(contorno.getchannel("A").point(lambda v: int(v * 0.22)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(s * 0.014))
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    img.alpha_composite(sombra, (0, int(s * 0.015)))
    img.alpha_composite(contorno)
    img.alpha_composite(camada)
    return img.resize((int(tam), int(tam)), Image.LANCZOS)


def fotos_discretas(chave, master=None, tamanhos=TAMANHOS_ICONE_DISCRETO):
    """Lista de PhotoImage (maior primeiro) do ícone discreto, para root.iconphoto (janela e barra de tarefas)."""
    return [ImageTk.PhotoImage(icone_discreto(chave, t), master=master) for t in sorted(tamanhos, reverse=True)]


# Ícones prontos (base64 de PNG 128x128) de 12 aparências; gerado em 2026-12-09 a partir da arte escolhida pelo usuário.
ICONES_PRONTOS = {
    "calculadora": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAABPq0lEQVR42u29abBlWXYW9q21zzn33je/l3Nm5VBjV1dVUxq6LQm11JKQLCQHAo"
        "NlC0uAANHCRAgjgQlDGIIAOzDCYEEL1Gq1kKAhTGAwBmMkmVGWEC1aPaiGrrmyMivnOfO9d4dz9l7LP9ba+5yX3TiI6Oyo53DdVqreu++9c+89"
        "e+81ft+3gHcf7z7efbz7ePfx7uPdx/8fH/TlvPjFe/cO/srnXjz+q5/8VVw5f4NaANjtgKYG0Plv1UBt39Wwp/NP/EfoOpTfr/P/64Auf9ECaI"
        "DafgrUfrXO/1t3/TXzNfLfot7zM3vY8/V/4OfsuuHV/kMfDVC35cM2dfkYqJeXcerAmn7N134VPvgVT19aW1u78f+5DXD+zp2tP/FnPvLh189e"
        "/IEIobXVDQYYIAERIMqQ8tv5KwbAUOkAIhApgACoQFX7d8sEFQYkgZigIn4NAvnvBL8eESER25NqrxNI7VtVCPWvy34VRQIhAEiAKrS8N3uvql"
        "q+JygIChk8p6pQKPwPy0trEBAIULIXCgSoIgmhYgIHQpIE7SLaxUyamvQ9j5z++F/5i3/yYxtEt74c61R9OS76K7/ywtb3/oE//uFZF37k1MPv"
        "2Tx24igtrawQM/vNA0QESgTyr/sH+w0cbgrA7qaWvwcx4HtC1ZaNfPVFFQyU79UXhfxnRHbjiQggKtfMzycoGPZ8fm74e2VRVcHMIABJB68v4u"
        "+LfEvZxt/zWsq2kVUB5fwSEBEwAbu7O3r+3Fn99Etv/sh/9rt/GOfv6MdObTz4TfDALcAL589v/eAf+e8/HKvJjzzzvq/cOvPIGUYSattF+fBK"
        "thAiAlWA2RdKFKm/vX5zCOUoUf4PwQ6Y3XSlvFgo/x2ePmaCiOar2sahvR+d8ksNtlv+iga3abiZqCxguXL5JQKgzLZ57DvQ4O/zc9makH8G+w"
        "dUoULsWj137pxcePP1WwdXqr/88b/2Zz92amPj1r61AC9fvHfwj/93f+YHFqh++Cu/6v2bD58+xdvb20QQBK78LgMk6ifQTq9IfzPUV6FfRIWK"
        "miHwhRMVvxZDkkAhe5aJ8830azKzbQB3I3aq4T/v91Z5SeoXm4mhkgam3f6eyDwE/Fr2/yj/HxSAxLhnI6JYKyoL7VeEkCIUqxMwbadompoeee"
        "xxZtDm6y//+g//qT/zEajqx4nogcUE4UFugNUjZ77m0y+88qOnHn/iwHsef6KO8ykRFMQVKmZoygsV3NcCzMEXnf1s281VUf/OFi2fLxVfCLLf"
        "VjFvEEJ2CXkjEKicLID8+gCBS0xA4MFzRAyQfw223/NNx8z9v+HPlNwN2HVI7b+2zAwmcmuTP1t+LQJRAHHwuCSA8nsAEAIhxQ7EoLW1Fd7dnT"
        "fXb1x/38727Jd//h//vbce1JrxAzX/L71K1WSpOX7sISKQxpRQNyMwE1JKUKYS3BGp3xwz0eaOFcR2k0Jg+5rZ/hHZDeL+hiK7DyKLI9ROuaqU"
        "wLH48d6Vu+vpj352HZpPrtpGFZH7D7CbIb8uE8j3FbEvMNtWCL4l7HXM2hEDzFysEJEAosXiZfcgyf4RMxbzFqNmrFtHjvLt7d3mcy+8FPalC/"
        "i3//a5I//NX/6Jb1tb3xod3DrI3aIFc4UUk5laIoACoBFJPUiSZD6fABWBiII4QMUXEQJVdp9LUFIPtuz0SQ6omC0e0ByAZX+fiokHCaCMGAUh"
        "2G+o5FhAi903D6QgjWaqfYNQDhDI3Qhor3knAGIWa09QWTYB7AC46ffI0SwFs206NYvG5AEiBMRAFxPW1tYwWlqm8zev7s8s4DOvnX80Jfyeyf"
        "LapApM866lUBGSKgIzEBhtFxGIwBzQdR2IGeOmgSYB/JRrspuVkMxPK2xjkN04ycY0H+ccWIl4BpEGAR5DNJX4gjzDQLCvSanECfkYqrscErY0"
        "lC06zNfsA81BrEK9K1HRkpEksbSPmQbxRk5B7ToxRcQuAgQEtqRSNEIRICBUVYUkCaPRmJrRZEQav+PX3nrrxfefOXN5X22AO4sdigqum9pMbe"
        "Dit0UAErHgDwphQdM0ABEW0wXaxQLJA0TNKZSbdTWbXG605OgfCvE9QLDAUIV680wWA4BypuCbhKic4BJneDRvkbuZgT7+6K0M1C2ZSDH5IHMT"
        "pAwPTIqnCMxl0W3DSB/9+3dN3WA8GmHRtcW9MNlGZd9sTEwBAlIdV6DvvfjK9f8NwP7aAF4BY8mpjAgoeJpEtpCBGUkSxqMl3LlzB5cuXsKdO3"
        "cw250iSVt8trlFO83woAo8WOiy6LahWEM5yar3JbcehOW6gt6X1nGJxNkWnLMzzgGCgkhsgUm9/pD8ZDM0sHsFgqrYRnHzz57a5vgiuO/3MhEU"
        "ARsbGzhy9Bg2tjbRtq1vXCquKImUzMKf+iKVy3d4A6gq/ehP/X2WJJ5va1lMKJsvAyN2CfWoxvVrN/HGG69hMZ9h0tQ4cewQqhCgmiDZzJNV+O"
        "yGEQR9AQmD2oG9Xr+gogryCh8JwSIQjwtyAcjXkYgsblD3uzSoAKhtMObeypAXriwVVBCCL3g271JMvapARRBCZYFnEnDOJsjiuPmixeWrV3H3"
        "7l089fT7sLq+hvli4amrBb3qG5C5yq/PD3ILVA8sm9BUJSgpgASlpOpBloDdr3FVQURx9uxZ7G7fw3seO4MP/savxcbGqpdcpQRtJXjLpVjqi0"
        "W2UFQiel8Rcy85uCKABRB2H+x1AUvicpl5EP8NYoo9lT7qy8uWorl7ob5yEEKwVFC8gkkMUgUHK2OnFFFXNRRAkgRoAAVG13X43HMv4J//61/G"
        "+XNv4D3vfQpVsFJxjmv83dqGUrcI+8kCqCXxjz188ugPpi4uU3YD5dx78KaCUR1w8/Yd7OzuoA6MD37tB/DMk49hZ/u2m9p8kix3z4tC6E2npX"
        "NUTLamCMl5Nvlm8RtI2YqDIERejc3VOYsj7H+WLTAN/i77fQ9irF6hpbKYK5gU7P2x1xKYGYECAjGSRogkMDOqUEHIF1AJYELTjHFgaxVn33oT"
        "r7xxHl07w/LKKhaLzmsEbPEThdJDub8c/Y5vgNlsdkq5/lN13fwWEZlAe/NvFTT7ICkCymYid3Z38MTJY3j26ScxrhUYVQhVQLHHxL2p9aSOyM"
        "w5ynPZlyuSaPG52Q2Asn9H8bn5N0pRVlNJGHN1btgT0MHXuY+hCnBgf47AIRenCMwwU+01hICAJjRgBdp2gaQJdd14pVKANMehrQ2cOH4cr7/5"
        "NhgBKuZ6AmmxOKpiG8I32L7aAPP5fK0a188ycVWsqgpSErtpRECyG5eIIEkx35niyIEtrC2NIDLHxuqy5cgAWHKwlVfPij/CvW+2yLxPASmXiJ"
        "OlgGJdn0EM4YEjkTcEqRRoclzQu52+8aOiYA4l/qCBW+KQo3kBV7XHOBHbuzPM5nOLTYjRLlpMmgYHDmxgbWUCiS1i2yFQBaoZXYyoOKDrEmKX"
        "rGSui+KCUoxgDgjUF5ZUhPfNBtjc3DzbJvyPSvpnAZxWkWBxIEGSeMhiPjnlQo4SklrIxBQsPlAuxRsedt4oQcXNe24OkUKVS21fRcsGEjF3M+"
        "wyhhCgSSy4dHcE5rIRhh1CBcA6qM4VK1GegEAhyaN+IoRRjeeeewn/+J/8HG7evoskZiVUzRIsZlOcPnkMv+U7vx3PPPUYVJK5D290ybD/oNq7"
        "QKifeDKjSAAT8/JktKqqFRHFd7wUTEQ7TcD/fufO9p9vAt1LKaVS/QMQJUEApCQQSVBNSBAkEST5gl7JF/dzZJE9e5Xdvk5gsueYAcoppKQSM+"
        "TafTntFp6CA+1JBUsnboBOGHbn8tdJ7X3nTRNFUI/HePHFV/AP/9HPoesYTb0C5QAFo4sJO7szcDXG9Vs7+Kmf/lncvbeLUDe+WalYrlxNzMGe"
        "FbbyZ/IqKTS03WJ18+CBPwbgsf2UBcTZYnFTmQW58iWeE3t5VkQsglfsibbViz59gJUXbC8eQDV3ynhPmbW/c7Ln7/PCibsB+x1GSdbUgjHxl2"
        "CyKD65nU86iBXyAtCgTSgCUdvE129t44WXXsN3fPu34bt/+3dhsZhDJIIDIykwGq3hr3/0o3j5pStYtApNQNtG1KMaSRUQs5Z2QLxYBgIk9zn7"
        "rCfGVBGFJwGs7Itm0Kuqowh88MjhA39y3i7WFAgidlKyCTaz3PfjFVIKPkmlWIlh3fzfY232pGj5dNyfug2/Hv5NbgphUP9n3xySUsEM3H+9oR"
        "VAaRZZJ7MKNRSE6bzF5198AdOduzh8YB3jEaMOggPrK7h44RxefvlVgAOECJ1FklC3JgnilUwtDaicahJZxlDatyEgGKRJ98UGOLq9/fBsvvhz"
        "xPQsiGpQjsIZoICUc2OFdbk8OLPmx14UUNJBXd5hWiUYctSN5DLx4PsogrRnwff+bZ+3o3QRRWFFIq8BUGBo6HsPIum+e2z3PCVxR6SQlLBoZ4"
        "gxmpUD0EnEbNFi0XZouwQR4NKlq7h3bxtVaNB2CTEJupSQBEhC5Z941TP3CUpl877G0oNMBL/kDZCYx5LScahW+T5ZrJYbI35T3W/uSROHqdZ9"
        "J051b5Omj9T1i1qJL3xOvmhHrhR14BiCL7AUezfM/e+Nc0/Ag8FQVRg1NWLbWYzCjEXs0EWrgnSSMJ/PUVUBd+/dK9dMougkWVwBMWCMChIUKV"
        "nlUL21nV1obmPrAywGfelBYIw7zNVLgbktYEgY+EM0WcRObjZVbBNYQOMt2h5oKSJISoiCPf+SYA8ecHgzvjAe6K9n7yeVKqB12fqNkQPLitmK"
        "PT0sFSS9JUgqZp2I7NQqeZua0SV7L4+eOYlnnnkKoTIEUcUBXdthVDXgALTtDKurS4AmpKSIMULZXKD5fyAlRYq26Dr8nF8EkrBv0sD19fWzEf"
        "gLBP5KFTqoomF4Gq3H35dOMxI3qSClBGLxm0//Xt8N6N4gbHgaC+6PIap2zXLMZYDKtUJwachl8Oa/x/rkopF3mfuevqdn4kHndDrFaDzC7/29"
        "vwdPPf0etPN7mE2nVg2sAm7euY3NzU18z/f8ToybCiklREmgUCN1CRIa23Lu1vL7CiEU0Ei+N8xsz4d95AIALLdd9x4o1QQla2Jo36hRgqYMvm"
        "BroBBb8MYEVrVOG9hKnuVEi+f+qeTbuTijUFCwRcinJEmyOjuTH2OCgqGwSBwcrDZPvCco3BMkDrISIWtBhxAAhyCSONjLwSopRawuLWNnexd/"
        "9a9/FP/XP/vnqKvKup5QtCkCRAhNjes3buC5F16AEqMTs47WKDXLI0kcv4CS6eSmkmgHkeSWQiBR988GuL2zczp26b8G6ToUVq/LsKzyIdjBHP"
        "Y/rxP1PfiBf5f7ovi8NHshXIShy+9byH0Qhz3o22GDKfcNaE9kvwfwmX+L+mKPOZaB+4DB1nK6e+nyVfz6rz+PVjzCTwIVYDQa487te/in/+fP"
        "44UXPg+qKkCldBet1mV1DvAw99eCOC7Vyy9DL+BLtwBETEojQIkGwdoQc+5nFtDs08xUZ3AnAEjqfXXSQcCjuQbg0XGuJ0hG9gLKwa1HBlZWXp"
        "uv9oIDdJAJgPYWgXI84ahicvvfF5F6gIaIQGi4UIRRM0EUxWzegqsGqt7ONQ+H1bU1jJeW0S0WGNcjpC5CJQ3Qy+IJSkIPSMgdjLDXWpVW5n7Y"
        "AC0gECby1GiQn2upsAmIUu/fmEsckzwl0yEyb8/CowSPuYeH0oqlQUso8wE0d2dKFD1gGpRNkBc9peRpKw1AoT1AtFiUgWUZxinqsQyYsL1zD/"
        "P5HBBB1y7QzuaQlBDbFrHrIEnQVCN0XfSYxXoTBhrB3uqfKlLKABeHxmdrJRK6B8Tp+NIrgU0LoiW7IYo91CiBwvGNiBEFwRMCG6BDDSgq2llp"
        "HoYGyYwdDJoztlWp9AMxSOdyMag4jLwBcruA2E+kB2+ylzVkPQLdC+DMaNDck8xwstyPEiBpAohQ1zVmsykUhLXVVSxPxkCMSBCMl8aYjCfeIg"
        "6IsYOg8ZaGvaeYN6nzIsTh5fbeDTnMgSAi2oQwlyj/pAau7p9SsPvJYqYcws19VOVYe3+ew+BMum/L+bEacqbgAEt0Rj33hvp9secJ7at9ih5W"
        "ZkDRAB3Uz/aY/ftcV3lvJfPQvawh0UIa6WLEzs4OnnjiSTz77FdidxqR4hyz3Q4Jglm3g3q0hCeefAo3b1xDXY8soymW0TiBOb9X0bIxyCvcVq"
        "wSiGoKVdi9fO3qJ4BHL+yPDdACGPEe2pWqY2S9OkbIJIow6AX4ghbf5yfO3UO+KT0S2zaKeJ+f/e7YTQylz6BqLCIKAZK01NCJpDRfhthB0r1B"
        "aEEHFzaQ/37u4TtJKTnQJMWIRbvAxsY6zr55Dj/23HNoRmOkpAiBsLOzDUKN+XyG9zz2MCZLI5C0kCQIdV83CUz+OQfOkFGoZR5+hq5tlw4cPP"
        "hfAHgDwMV9YwEK+tWNar5peQUF4iexB2Zkw8252Jekj8J1bw+A2TF67q+ltE0zPGRQMi/VMrM4gYx121clPQrPuD9/QRkEgloyDb/1jiBWZyez"
        "N4kCE7762acw353hU5/5NC5fvQJRczmBga5tsbW5gSff8wS+7ds+hIotPiI2gKsVFhParrNGFhSq0YjiZWMKlAIITCnKZFSP/9MO+Jn9sQGaxh"
        "A8BfBoH3xYclWPBcAGsGA3xykJNAgq9ijfoVU5gMyFHoUVjqD9IpRzwsHBm1SQQuosIfP9KCjjTDljCrbBPA3NpWa3PT0OqaSK1nJOKfnmE8ek"
        "mKk+dfwwjnzXt+MbvuEDuHXnLiRZxTAwo64Z47rGxsY6mkmDrltAJaKqyOMgAQUBV4Q4KPFakSw4jSwVaLsACKGS+gHVAx+YBRiWavvUyfwxe1"
        "8giaCuaiwvreDevSmqUINZsJjeBYfKTGv29Grcy0Ih77kevXUoKJnM9edSUzeXEf1nqVDLciePBshT1cG1yAtP2uP34c2o7DrIC0VQAlLCTteh"
        "rhucOLKFE0cOldRQRMCB0bUdZvM55rv37OQLEBcJdR2QqMNiES0tBg1QzmzdQTJMdLYOjpegfYQKbgEsCdEwuOph1PamDTkLBUajETY3N3D12h"
        "V86rPP47u+42sRZxMjUrJmIgQo9/OJ+9QSfXGEqdiWgiCi+8vlFKy+4LwE9jK0qCIY0WCQKrKDR11rQLGH1DFEAZs1C45frMAgxJgQYwcmRhUC"
        "YrKSV0qCKlRYXl4GAiEl63dAgVAHXL1+C6+98jrqZoyqrmwTJBex8IOjhV+Q8GDLQA9gA9QKEaa5CqkOfZbeB2kWQ/IsLa1g48AW7u7ewd/7Rz"
        "+HcxfexkPHjxqA02HYRTPAUyImArEXTAZUbUkGvUrS066/ABPgzZ0+f0sed1qmYVAy2lMrIOJCm+4keUFHyobJog8qCaLsnAbpsQICaFIkpJ7F"
        "nKzrBxACAkIIEAhefvl1nH/7Mg6dOInJeBkxJYQmQFJEoMrhauybgPZUSvfFBkiJL4SaPgaiP03E606MLdG2oXVNHYa5wmw2w4EDmyB+GG+dew"
        "u/8C//Depgix5y8wXSk0QHdVzVNBBp8AV3VI+llrJn8fssMjOUqIjAkDtUsr6wIbVz02Xw14VWlnmEgw1Ijjs3l8P+O4IYk+EQyVA+DGNHw1NH"
        "EUXbWu0jRsXBI8fw6GOPIcZk1wp9VWOoqsKBQYkeaDn4S94ALbUHx2n8m1VkmUDBUDYBQESu59iNtMCvrgOSCg4fPoSNzXVs39vGfHcbzJX5aj"
        "gGHqGY9YLDI1s4JS31dE1qvAC6DzShChItsQMzg5IDOilH9YNCEpGf5PtazO5qmCsvNciwCeEBKPthkD2LJSKIXWfwcQ5GBBUpzR6ooK4bHDh4"
        "AGCGiG8cATiEQjSFKoKSvWfZZxagDvUyiJ4kphp74X5QmK/NAilKDuFyl8BKOLC1Bd7cKmXV3Ki5H4aVMtJIMaCIaTmJ97d10RcW98jA5CVkp5"
        "7pfaohPduX+ziDs8jEF7KI9qDLSzs3gURRVRVitEWvqoAu9QJTItG1Auwzt12Hqq6Qom1yEeciSDK3hdwh3WcxgEK1mOaB7Imq0bCSegTrtYLG"
        "A6QYzbe2bWt6OCndh9LtW8DFcOeun5+6russuPS0gCk4+NQJlTRE/IQS8IXASEPsgJpWATkxlAMbZB1WELLTrHs6iGxdI4ib92GtQruI4BT4nN"
        "W0LhdjWUoq1iNKQl3VCKFC6jovkPmhkZ5UC3dzMbYPshf0IPAAfcGCAyG4XAoXVY8ezKBijZOKcxvVA63Y7ZFgyTezBJXZVCfD+zMHpOSkDXGN"
        "GGKkpEal4r7cLEqgUCHUFSQJ6rouGIKmaWzRidA0dZGOES9IJRVQFbx2QCV1ZO/aqSRIMmJHfn8SE+q69kql08+d8p7xBZVzCSUlNFWDrkuAWK"
        "bUNLW1mbUvQ8uexhbtaXDtE1j4kJ0rvSTKwCeTN026rgOqGhyArpuj5rpn07rfzpRyZgePZKvLbE2RZLl6VVnbN3lzh1x3T/KNz7qBqlgspqir"
        "GjF2RuaoKrSxA6ltzkXbgjSAq4CUjNNHROi6aJvGAzsL5hRNU6FLMqB7K6pgHMTUdahCZegdO8Kls5j9BBNhNBpBAEjoi14xRgCGJkrS9TWOvv"
        "W1/zYAcQDYpBWh2nPyBojcGCOqqkIVKvdrQF3XqKk2wOiAU5/NbCZEiCQkMVcSO0P+MLHh6tQCNOK9ASB7cSdwgGROHhgSbdG6tgUFg1ilaCkX"
        "hYCY/HeZELuIZjRGjB2aysgcdW1Wqm0XpVJILkDUdQlNVYOaxopATCW9LWjlQQQfk7nBnCUwZ7qKDIArfR8ky+I9SGWnB2QBkhdInLxIBKaMW7"
        "APXFcMdlWPuqpd94Ewnc0cLNKjhDOaOIfpRIyqqtDFCBCDK0JqIwDFaDQy19K1JSLP8jEpCVoBqqoCJSDGDvWoQZIIIkZsBcmDsFCRbziL5ts2"
        "gTlgNt1xy7Xw+CEghAph1EBThEazXJOmQScC9YpdgiB2hoAiGWgFetlcciWTCc1kjBSjxTRVBaiijdGUQz34JMcDygMWd3xAAhG+WllNgbMcGr"
        "z82i+o5cUVdrfv4cq1q4izaU/rBiCpDyajGz4BsLyygs2DR1BVIyRVVGzt5ru3buLuzZtQ7UDETr+WvWxg31zjyTLq0QgbW1sGxiBG7elWnM1w"
        "9+5tzLZ3EVPrMYSiqgixbTEaj2yrxwRFwMraGg4dPQKuDCG86DqEwJjt3MW927eRus5QyO67tTQlhtCuGqGpcPDwMYRRAw4VJBnHoAkBnQfCSR"
        "Ig3qDyvsk+KwUvu6Difb10HsDByMqlk/EE0517eP3ll/DUE2fw9JNfjRAs7zXVDQOLJAHaLiElwaJb4LnPv44rF87j2MlHQBwQJaHd3cXF82/h"
        "vY+cxNHDB9HUtQV2RQJWvKRrzaW7Owt87vnncWH7Lk6deQTR2bekCZfOv4UD6yv46g88jclojJgiqsAIVQAjFYGHejTCtZs38e9+7Xm89dpdnH"
        "zkcSBYZS+2M9y+fgWPnTqOZ95zBlzVDibx2Mg7kezvbzaf45O/9gLOvvISHnnyaYTRBCkJiARtjC6A0aOdLCsgJBHeP4ggGN+dPB+XDG8ieHNG"
        "i9wLhwAF4c033sSzzzyJP/yHvh+rS0Bq0TNkXQgy+3RRYDQGLlya4SM/9bO4dO0Sjp84BaIKZ8+fw7PPvBd/8Pd9HzaWK8zncQ8whbxbF4iwiB"
        "HjcYVf/cyz+PGPfRzXr17B1uFjIGbcuHoVB7bW8EMf/n48dnoLs11FqKikH00DLBaCpmFEAcZj4Gu++v34yEd/Grdu3cLBw4cBANeuXsOpE8fx"
        "4d/7vTi6WWN30adaebUyniERMGmAD37D1+NP/bm/jOtXLuLoqYe9ixlAlPrgOEvuQLUKvIhd/MUauLlvLABpn0KRa9tkYAeRKSiwAxySKnamUz"
        "z77FMgibh84SbUffJAQrd8aElA1YywsrKOM6dO4I23LxtYJAm6xRyPnTmNuJjh7Rs3LfgLwQMwLvhDqCLGDpPJBI+dOY5HTp/Ey2+8jaMnTiKp"
        "4M69u3jfVz+N9eUG5966Ak0mWBWq3GoOBskgAYQxnizh0dPH8FVf+Qx+8ZPPYevgIQQmzBdzHDqwBUBx/sI1SGqRZSN1ICkHVcRkYlnjpTFOnD"
        "iO519+DScrRhKzlOrl86w7ykRQklTX9e6laxd/AnjirX1jAbRwbtGreOTo16HOuVQmJAArZtMpGAmjygpDzPXeNrKXRKRWcGDE2GI2nRo+zkji"
        "ji5uESpCPaoBAYK3fE14z5S5RCPqaoyaA+bzKarAjrPPukGApgRNHZqGIKlG5bFLUkVdV5DUgrm2MreKBWwUnJugUOmgKmi7FqKCqmYoVb0mmc"
        "vSm0MM4MCoasJ8JgMcpSDGzmTqAhU9oNySJhCnFEdHDx/5DgAv4wHgAvnB5AADTL26lp9IyVkVOTdHj3PPIhImoenpniFhk7uR5AsgJuOFKvBA"
        "OTzLr3rfLsPQXPotONDTgEGMmFwEntjxfbn0a3o+gYKji5x46mViBizSF+vjt61jDERLgJpp3Zp7D0VPwD5jclRzkuSkVHNtIsm6J1xBmSAx9V"
        "RIkaKGak0xAhNxSnF5PBp/H4CH9kklsPWa+UBpm8T1wgal3UwIyQAO1/xPftNEMrmDXCRSSwu04PU9uxBRKGkx88Y1SM7jd2p6JlWQA09dpyAl"
        "RexMw1B84yZNiNJ5rZ3L4hKZVnHUZAMlmBGTDbOISdHFBIIJOZVuofc5xBlMSqaWZkxgtewjOUnWX8fKu33FNHnFNGsT0AC1nNEy3b7JAlqAxg"
        "6cyKlOvvk9ULsEdBnQlSQZrdt3etbiTVkeXgEW6rX3/EQO9L1NI9gRtuQRcs9I8upZkZoln1GgCKHyYNNq7dEJmJliJqomLyeKCMfvpQRKARwI"
        "XexQcQ1wQOxMDwlidQdJCTFFY/eKQJ2OCOcmShJUICTpXJlUrAYRTRo3E2ZMW0N63ELwCqBH2PW+2QBN42WPoTom9jBw8mkIlRhrhwixs1p639"
        "sfyLN425WIC2tEPZDjylyBqHhPIVq6lxlI2usHJs8qaDBupiiVZM0/uJaxM3hMroUGlgSouXYRCwO5xJhAIVnZ1okhXFmzqesiuijl+UqdJk/G"
        "eCICEmyzRFYgygBKS44lqExPOcU9DKEimYd9BwkbF7xdUkP/mjImm45eTg+9V5DEFEOVA2KUQf8g+2DHAbhqBlgxIi70sqoO6Foz83VTg5TQme"
        "qUOZqsGdyPGEI7bzGeVABVmE0XZgW8IJOSw1G5Ruw6xNQCyXoNIookLaBejEmEqqmhXGE6mwHeeCKvYIbQQJTQLjo70ZSwZyoFenpZqIFQNdid"
        "LQxiFkKZn5AFMF1S0CqBYCTeS3DdBy6ggY48uvVKYEb4KmXz6y3NpFASLI2X8NnnXsIH3v9+rK4dsLq86/kE7pnD+Y6Nx2O89vpbeOW1s1hdXT"
        "e8vyrGkwneunAF92YRK8ubiF2Wog8QRPPbHpSNmoSmmeDzL76KN86dx+rBQ4jJrEwzGuHFV1/HW5ev4czJ40ixKzOFQl2hXbSGxiEgdglLK6s4"
        "+/ZFvPTq61haXkJKC0giNEsTvHn+bVy6egsPHTuAbtF6X6OvSeRUtyZG04zxmc+/jJdfeR0rmwcRY7RaSYqmglYw0KFQ2ogCkvI+igGQizfcR6"
        "xOcVIqciFuwiMmzQgPnzmDl157Gf/TX/kJHNhcw6gOhaOXZ2tkTD8xQ4hw7vwF7M4WePw9Z9C1HYgVp888jFdefRMf+cmfxvrqMiquepgWqeHy"
        "xASnmQk793Zx/tJlhLrB1uYBLBYLVHWNrQNbePPVl/HjH/sZPHryOMbjMep6ZDLuwVJYG3phrqqNgsuXr+Duzi5OPXwUXbTlWF1bx6WL5/HRj/"
        "8sDh/c9Kp4lWfPeGPHZiIEDpgvFnj1jTfRJmDrwAHPgszSUMhEG6tjpARI9DIwYR/FAGgBrowkOZCAU0mgxHsE0uu6RlTBaHkZJ06exPVr13H+"
        "4uXihzPgkooVUccTVlhZW8Ophx9B1VQezQtC3WDz0FFcu3IZ5y5dgXRiChzO22Mlu39ueSoOWF7dwPHjDzlCJ4JEsbKyitNnHsOF82fxyc+9CI"
        "kdUhRUVQ0N6hQwk3ytq9oVz8c4fOwYiIOriWR411FcvXwJ5y5cKlgFSlLqIMpZ5t46lUurK3j0scdRhwaL+cJazzDVEO+BF7IMiEASwSL7cWiU"
        "9jSrzG4tkC3bxYu4ABGhaRpsHjiEpZU1SJc8bbLYAdz3xvPcHiJGPWpQ1QGLhdVXq6qCCmF9fQNLK8uYTafQaDh80SzyRJ6jA1Vl9YLxaGIhVb"
        "D4JEZB7CLWNjbw2NJTmO7sgjxnV4/KTa3DZxCmiBACJpMJqlHjcHBr5cYkqJoRTj/8KLq2tdeWvePphsomVAUsLa2YhXSwiDGHq4KpKFPGSF1E"
        "07AS+6gXgJKiZThWkl4HwLQCs1S66QbPZwsQA1VVg7hy5ZD0RbR+fGYQ5TzaQSBim61tW3DdgKsKSyvLqDxd62JCXVcAM7ouWTCXDEOQUsIiRr"
        "DPMKrqYJG9CDiYpem6tiCHMktnNBpjsVhYO5gZi3aBGCO6tkXNPYCT2eIGGqB6eKD0pUwGm3Y4O3FAjBFpkRBqq/0KIshdTuCqHBBDKLOCEVLE"
        "QVWtiah75wEhpdPhFR6hEvxJ14GYEMClRl9VPuAhJTR1jZQiKkbBAfZIIgdBcgBY0S66gvOLImhGJsRQ18GqhQJUdYO6UtfzUFDFCFyBHIiSlT"
        "86SV4pFAgJ6spuxaiu0XUjVFVG5+QWNdCECsHRvhwCGMCoqr3Dx0XnfzGbYzwaoarrcjDuF3m2oai9azEEFBfNgrquTW5Wer0AH7UXoLTetovv"
        "n21PXwJwbl+4AJOBk4GYooKTQ7MSI7G1hyUavLudz3Dn1i3s3LsF0r2KX71Akv/jCssrKzh8+KhVD2NC3ZiZTO0CFy9fxWI2RZb2E6ibfscAJh"
        "/ySMDm5hY2Dx4CRUFMiqoZWfCZEu7cvoXZdBsSo1HZkimEBa7NgrgQFaqAydISlsbLlv87l4HZ3ttiZwc3r1zGvPOmkmMA7xe/akYTLC+vYG1t"
        "DYErdK1hI7Mly9PQKM8v9Bqagu6NmtHfHi2NLu+DQlDfvskEDCl6ulKEGWxoRELgGovpDBfOvYFHz5zAN33ds1hbnoCo2qP4lcGQUCCmDs+/+B"
        "IuvH0WR0+cQagDFl0HjRFvnz2Lxx99CI8+8j5sLK9bUAY7XRad2RTOThK6tsWnPv05XDj3Jk6eeRiSOmsCqeLKhbdwZHMVX/Xe92E8HqNrW0Pn"
        "uIgleym5jR0u37yFF198CdNwF4ePPlSGWWrqcO3SRaytTPBVTz+G5fUNwFlGTJYqRzWEkDBw68ZNfO75F3H3zjIeOnXGZgWm6Ml/FpvupfCZCA"
        "Ih1RS5wmUim8f9jluA6P5JJFl5Vns5k0z16jy3bpZGOPfGOZw+ehh/4od/AMvLE3SzBRJx8ZXG2/NrCbC2VuHa1z+Lv/Tjn8DVa1dw+KGTGE1G"
        "eP2lN/Cexx/GH/vDvwur4xEWswTyIDDDvbNoWJsS1lYqfN3XPIW/9ON/B3du38TqxkEoGBfOncV7Hz2JP/IH/0usr04wmwFVDXSd+NAGUwW1oV"
        "EBXDM+/dlX8Of/4l/BzvZdrKxvoA41rl5+G088ehI/+Pt/N44fWsd8vtjbeGF2PIAplzWTgE9++gX82I//NG7cuIoDBw/DBxJAks8jKDMDvDxu"
        "8hFNbPGkqr5ERNN3vBfANRdOHQ9Gv2SJd00GkFQCpIvYvnMHZ97/DLp5xJVbl1AFx81n8IT2UnGqip27E4TRBAcObOL1i6/hsBrebjbdxWNnTi"
        "HOBVduXYLECKbKfL+rjPRI5YSdO2NwtYJjRw/hhVffwPrmEQgBs/kUR48cQOoSLr59BcnBpgUaTgR0gk4ikgLLa1s4uLWOhx46hqs372F1cwtJ"
        "E6Y723j49AewPG7w1tmzCEQInPURUxnUKmo9A6oCnnriMTzz9FP4N7/6GRw5cswURGMylpIYOwEDq0qqQZWW2677zfPdnV8CcH4f0MOTXygN6C"
        "IehOVWsKJMEcsTPdq4ANii+VCPiqk1DUDr7asm+zvyTeL4+ehFma5rQcyo6hpJGYFDWTRlq0QGUoQwMjJJu8DO9jbENYtislRtMZtBo1UiqaoM"
        "KsZUFHApBIzqyrX/BEwCJrVNEROSU9AN4RtRNU2RyLFJ5KFnHJfUlrC7fRdLo7G7SGdOcWUZgI/D7Sv/ClVOUNxdWq4/Vi9vXtgXeIDg81NJMB"
        "A4zgpfXyjFBgCLRQdJVgwBAlLshRBTZ338mARdtCrYYt6h6yLaGLGYt9YrSANxJddvlCL23CuJEzFmsxkqx+jtTqdYpM5m9bl5Tyl5uZedpIki"
        "XJmBKmWOURIEh5yKK3vsTVsZqetKdTN3GBNcXs6D1NhFg5OntkjsSxawcDCoYC/T2YcaCoA5Ecn+mB0sWULNataa6doF+UGF6kREWCw61PUIHG"
        "rMZwt04g3zvHAAkASSLAVLyVVBnYjh+vMIHEobN2sO5rFtRTlMBVEF6qzcKAmVD60EyFI1EVSjkWUnKQIhADBegN7HU+g6a2OrCupQlUlgTVWj"
        "jZ1LzpjeT5Z9swppQoJJ5SSkImIZOPg8xc4hbf3M4oIeViPASga9qAbsJ4WQBMFeUXX0UmvQgXpIP0g5Q6eSz/oV6kkTNGx4DtQyY4oZWYUutg"
        "ABse0QU/JN4FlHgU5LCUTrui7Xi22Hyl9PkqNvo/X0AxnimEOwcqxrDVlXjlHXNULBCNq7TV0skX4XO6SY9nT9VB00C+wJkAHGYhGhQkip74bG"
        "1NprcB6UWYHUHUkV5l2MP18D1/YJHsB1bgdEkKLFw5nUKS740Bc1FIrZfAaJCayClImZ3I+cZSKQENouWieeGVGs0lfVPpPIT2cXI1SA4BAsYi"
        "pa0UkiJBm0W7oEJC0WyYA3Bh9PnQWX88UCTdOUMq6JNlp3UQAs2gUWKZVSN1ehkFvrqkZKgtlsBq4C4JNFy0wkV0VLydwZjxq49LBLw6de+jL5"
        "tDAuCokaiJOIXAWw2D8ycSGjQMiLJUb96rt7ARI7hNqlUyRhumgxnqxgESPiYubDoz2lZCq+O8EoZBVXiCmWgktxxwpUzRgVA+2iNfJllqB1DE"
        "JgO5mjyQow3XbWj1HBKNiA60VMqJeWkGBBJzG7gLOVoEMwaleKEaPxEpRlj9JnqGqklLA7W4DqGuPVVR9cnelhDpLVUPQBl5eW0aHBrbt3UI9G"
        "RTI+I4iLRqGIpY9E3C665XEz+l0d8L8+CFBo9WCAhYNBj4OxMIU3J17cUevSLa+u4TOffR7v/4rfgCfOPARUjXMGeuwbOfVagkJR4ZVX38Rbb7"
        "2N8XiMdrFA3dQYTSZ47c2zeOPcBWytLSO2rdXQB2aWfOB0gmB3Ifj151/G1Ru3sHHkKGJq0SVgaXkNL7z0Gj734it45PRxtD70ipg9hc3l5wQB"
        "o0vA2XMXcPnydUyWlkEwZvJkaRWfe/5FPP74Izh2aMPcC7OLnA4kbf2e3LyzgxdfeQOff+VljCcrBbtIeaiVGiIp+Ng7VRUOPJ0t5n+3Bi7smx"
        "iAixazn1w1000Be+oBEiPqaoStrYO4dOEcPv4zfwfHDx/A6sqSqWtkToAaFDwlo5AnFVx4+yKmi4TTjxyzqD0yNjYP4I23zuOv/eTPYHVlYiVb"
        "GNzbzCaX4DCPc798+Qaa8SpWVlax6DpQYGxsbOHc2TfwU3/r7+Kh44ctzewiQmiMOFoRJEVPABQpAtdu3cK92QLHTh6DIIG4wtbBgzj/5mv4+N"
        "/4Wzh0YNPxEP2k0dyHgKuT7E6nuHjlOpQrbB7bRNfa3OBABJE4GHw90Ek2A7nyoNauelDk8OFACJU+NTOAV3CqmGHe1jc3QATcuHYVL75+HmSy"
        "WEVWrpd+7M3gyuoqjp88gcC16QIkwfLKGg4ePobbt2/hxt3d4nKGujo5qzBIFWF9cxNrmwetdQuDelNd48Sp07h18yY+9euvYjKZIEULBJksKE"
        "tZ90cdt1fXOHLqNJZXVjz+SGhGDR46fQa3rl/D629dKsOguMjgO13NOYIhBCwtrWLr4AEjucJipRS7gep5RlMziMAxdZO6br4LwMfwAKxA9aB0"
        "Joi5TODKU0EYCnWFLQoGz4qdFVjWNjewtr5maZSXiYcDmgs1mv3aTMbKVS6yLikmrG1sYvPAoUIVz31/ST7ZK1gTJYTgDRYu84zE5drGdYNR3W"
        "A8WcJDp04XQSlJ1jGsKsPqdV3rvAKzJkQWJ4xHJgXLVYXx2hqOLy1DUrSFHFRy2Gcf2yh6S+aVYZaLnbsgQFVXnqYml931MXwwjqMo0v7CA+Sx"
        "lsOpG4POl2alC5Fe5ZsAYdfs8xStXGNAoaIi4+4ae2L9fSZClAhEu1F5nEoRiMqqpU4VS12Hqm4c6WtVts4n1MZkWLx61CAwo6orSBdLPyFGA4"
        "EwmXSM1SmSgTcoIImgacboYgshyyjqEDAOKLUN5FljDoG3VnVlQ6L8fUAZdR0s24gRzagqUHb2tBAgdaHIWlWJvkS9mAeyAYRgzBbqlTW5JC5W"
        "Bs7tzYoCklqlrQq1ZQt+WsumcRCFs+sR3IfC8QOW9xsqKHDwxaFSFMrz9XINnTigGTnwhAQaW2hMqJzKrg4Db2rj/HdxUVTBjZYWzSeX6SWW7V"
        "R1BU2Z7SRoqgqaOlScwBINC+EuoHjyLHdLgCwIVT1CB0VEcPEMBVdW7k6uhMaU2cUMJgoh8Pp8Hj+8Pb33NoC390UQqPAK2H3SMMz20XPVLkpE"
        "YKuZ37x+DXdv3YaS7JneQUSosqk2zTQcOnQAa6sbhgLKIhRM6Noprl68jul06kOdQy/p7i1pCgwoI6aI9Y11HH/oIWMIJbVU0HmIl8+fxc69O6"
        "53bOVpk3ZNhmomQhSb+7eysYmtQ0eNsmUigwgawWkOnt3G7PYVxHYXajPgihwduSp4pqnVqwfQrB8F1UvomJGKCrp6cO3wMR+7o8aVmjFXvxhj"
        "vL0/CkHiTZz7hxwSIJqhWF7pYlPVPPf6y3j8kdP47b/5Q1hdWXLsn8vMlsHKQKgrXL99F7/wz/8Frly6gKNHT6KThCoQZtNtXLv4Nn7jB74Czz"
        "7zNJaXJ6bg7YCSjEeMkkBUYbFY4F/+0i/j+dc+j8efeB9SGyGqqJhw4c1X8VVPP45v/sbvxvraCkJP6Dbp+ehTPohx7fot/B//9J/h7PmzOPHw"
        "4+hSRNCEBnPo9AqWppfxTe89iMdOn0EgswJF1g6ug4QK9+7N8UvPn8Pb12cYH3oYMqqgqOwz1LUXhgYT0x1yJzEtlhv8+sqRIzv7Iw3Uveqc1g"
        "FMlg5yFk02la4qVLhy6QpOnjiGH/rB78eBrTUspjtl6MT9wlNJBF+1+jQeOXMCP/GxT+D69WvYPHAQdRVw/uzbeOY9j+F7fsdvw8byCNPpLpgI"
        "48m4WABnhyOliNFkGadOHcNHfuoTOP/WGzh28jSausGVixfw+MMn8Xu+93fg8OYm7t25jTo0CACidqAq2IwCZsQEPPzQYTxy5jD+/P/8N3Dr6h"
        "VsHT4C7TrQ7C6a6TV85/tP4zc9ewJpdhWSdlGxzSVGblCpQtGBjy3jzLHfgE/8wiu4sHMD3CyZkGxdYdG2hn8coKqZzSpSYGA/BYFZiStHz3lq"
        "BxXJNRNUJiJUzNi5dxcf+sDXYWVS4e7NK5gvphhVTYn8c0cxkNXIJXY4ffQw3vPYw/jVz72MydIIMc0xn01x9PBBBAJu3bqJFCOaKmC6sz1AFi"
        "Wot4GXJwtsLK/i0IEtvHXhEupgKddsdwfHnnkEDde4ce0aJHVYyNQYOZWXcFNESoqqrrFoO4ybZZw6eRyffv41VGzBp+zcwak1xrNn1qA7b6K9"
        "exVNQBmXS1kMykvCrTKOrD2M9z40wdufv4rJwVMAB3RREEJtDGhj0/eyt0Tefd1XKmH9DL489sRMuoO7idF2HeoQevXM2BrNixlNqAuGIH/U4J"
        "lDsAgSKXWQFDGfzw0XQFllywQZYxdBqibOmBJGI+//x85jE4ZqxL3tbagI2rZzvd4KXWvYva5ti5ahRfcJ1JncPDNj1NSY+9QvhaAKhMViZlBx"
        "KNDt4tShFWyMBfHOdTRYoPbZP+wxQEWASiyDMrr2Ho5tjLDcCGbSWWZDYdBAywqhlc0a/GKTRN/xdrBTwfIm4IFYFDumfjIZA0GNjEGEqqpR1z"
        "VSVASqAcnj0XwEHNs/JW8COW1qvLxstGwKDpkmKzSB0MVkY9fZZFnnbQfRLCBJmHVWsUspoV10FoiFymrwUaFsCqKLtkMUgSB4r2ECQUCbCBRq"
        "tF2y11UfgFURoraAthg1hBQXqFyAiryFRBAENqhi5hkwAgKA6e42us42Iwc2eLgb/0A6GJXlZNv9JBZNIFIn8fdpnIszU88YjuK5dtMYw6auyt"
        "DF2LYO1pAy96W/FoNDjQBgsWjRdZ0jfSOUCCGQtZZTRF1VPnaISyt2NBpZp45senmkDp0rhiZRSNuaLGywQo9GQd1MXK2rQ1XX2NndRcUVJBgO"
        "oQ5A7DoQDF6+WLRASiCJGFWMOpAJUkLMjThDtZ+sZhkMcUAKjHEzQmC2xacKC584SvfhyPP8Y4kt9s34eIq0TUy/DkVLTGrycOwa/1bFw0AGNp"
        "u1GCNCZbi3qnaxSKUCAoGynzIzndHFk2smpLYFqc0faLvW8BuS0MYWbdua6qePnV0sFui6zmBnlUm6pNhZXp8i6lAhScR8vguA0MWI2XSKJHlT"
        "dKhqRhKrNGbKdhJjBJkyCTv5xN2SelOLTY1E2Kt+ZCaAOCAPqEleLa1CQOxauy9kwBojgnzhxFBlGs1TelavXl3ZDy7gNnH1iwBmKhCb8tF3Ar"
        "Ncq1XkyIQdCBg1Iyy61oKhti1sopgiYkroutbl1ZNr5XCRYskqHiqKKlRI0YYuxWhWIaaE6bxF15mWT+oMWjVdzK3pJLCycgjoYueTzhVtNBXS"
        "pAkpRczmcyRJ9l9VtF0HEcHufIFFF717J642avxGQy9p2exKZBI4sF6Iok9PlW2Tc6g9wAyonTSTBaL2VkgJbNOZJ4tF/KZbVbX5jrsAEXmIk3"
        "yYidZC4NBPztAyyiXXvwOsq1Y3Da7fuAlGhcnyChaLeekkssmIgMkVNUQwmixhtohW7HHACVMAc43ZdAGuGkyWVtDO5xAQqmZkAVyeV+T5fF2P"
        "MI+EO3fumjJIEtfnVywW0WhqHIBgip/sGgKkwcSiKtMMrqoREgXcuHUXTWicA5iKinkWvQgU0KsaWZuaNDOGfQQdVxDp+nS51lL7T0PepR+kJB"
        "CicHdpafTRemm0H8bGNQRwXcSwiAezeUMf3XvzJNQ1RpMlfOqzL+Ar3vc+nDlz0nR3wAN1cIvCBREQYBpnePHFz+PcxctYXVtHGyNCYCyvruGz"
        "z72IJx5/BA8dPwiiAI7kbFzeAxxNAsy6Fp/67PN4/c1z2Dp0BF3bQSrFeGkJz3/+Fbz40hs4dfIoukW0wK2qXD7eqWdtB+kimlTjpVdfxutvvI"
        "XVrQNoFwtUbvI5M5vFJoYk1EUCN1cEkRxIQgqMG8wWu+CqQQiVBbihLvpHPVRec6pNi66b7O4uPrixPHoZwO39UAegouundjpBsXAGxelRmmyI"
        "0tbWAVyZ7uCjP/N3cOL4UUyWxoiO3iH0SKKkyYibXYfLV6+AqxHWxsuGDNKAra2DOP/Wm/j4z/5tHDqwhpWVVUcDmzC1iUtbykgh4Padbbx94R"
        "ImK6uYrKyibVvUANbWN/H6yy/iJ37qb+DkQ8fR1AFO4QQxo0umRBK7DuNmjO3pDOcvXMRkZRWj8ZINgCoqIXAQibOKMOrBqnniaSBQDbC2mHWC"
        "BJ+hkDwodldmU06sI2k1Db+AaK2Qh6fT6eQd3wAWrFr41w/U6Cd7ZGSs+Kyd+XyKycoyjj50Endu3cC5K9eNf0f9mDYacAtAAQTCytIqVtY2XI"
        "fQ27HMOH7yNG7euIxzF69hsbhgaWcWfEqpgCsjjL+/unkAaxtbRV6uSxGjUYOHH30MVy9fxudfO2v9PgcVWZexKgOtOTDqpsbaxkFsHtiyQDdQ"
        "IYcq1F0HYen4GWB5yyVr9gDpjbZ27Rzu3ugADaUNXlcBKYrhDYfzivP3IkKEuyvLk59piC698yNjalwF4R8Q0R8AsAxV7gcclKE8DnUyvf+YEk"
        "aTCQ6fOIH1+cKLIh48eenbxCB9OlfmF+QpXg6ai9Gw/IePnUA4fsI2ho9lGVYUmdno2tLLwCkRhOA6AISVtQ2srq5bIcYDLynl6b7JxBmsEuoC"
        "blUhaMjAmAz+DLiz0yK1c/OOzh/00aNg7bC0sK+7zsrmTOq4Bp9/nHGEGfruU8iMbbRPYOHT6RTLq5s6nBreI7rzDCCTXK1g7VgqY9kJa+vrRV"
        "/A/KSUad4CcQqAybyICJZ45LCshMlkBSlFl5r1YlQQI1K62rcpd9RFfk3ERrYk5zEyMYhhOEBRLC+tmIQb+fQTIhtrMzLmUvDP2YrJusHp4sj0"
        "NwW6NkIU6O7sYMEMuHtISVzhVFCnFjHtIozWUdXTAjG3oDnsGVxt0CoCKcNGEOjadDr/ndvb22+vrq5efUc3wNLS0uGU0u9Q1RWydt+eYU+58E"
        "FM5XQFds6Amtx727UWrA0mj+ZBkRnvb82lDJ+mDEL2li1Krz2EUEgkpSDl/nM0GmFtdd30enymIchGt4TAUAhu37mNtptb88Z1BInJK44As6Jq"
        "GqyurKKqG3SpRXDsArtcvSjQhBHWTz8BrB5zl2J6P/mIsM7QXX0TN65uO+7BNjtVXK4DJW8CDnAECiXVRMw7mr700SEPIg28xOPqp4npj6rqmj"
        "UHtYAZ8+j3rNdGYrnwfPsu7t2+iY31VRzYWDJtfekh0fnGx8zKzVFw1FJulqQlzRxSUspMP7Eii1izAjv3tnHp7bewdeAw6vHIOYqW3u3cvQlp"
        "W9QVY33coHEkkY2lUVR143gDwr2dKS69/RY2Dh7C8vJKYUCZpByhDjUqKHh21/y9pMEkM/eLukBot1GzCWVoIbYYAom8l6Je8JKBeqkSBUnpYN"
        "O2zTu+AapYTRLkkU6kFmghBA71AvpuoYlCL6Yz3Lx+Gf/5b/1OfM0H3guk4GJ4CvWRLvDGUtblMSiEZ8TazwQltiod7xk1NxCZ5AAhBleMe7fv"
        "4p/963+LX/rUczhy7Kg1m0LAdGcH48D4j7/jW/HUex+HIiEQF1BojmNCqFDXNaaLDr/yqc/i5//Fv8bSeGIUbrFJaF00jAEkYXbpLCIuFjzAcA"
        "oaSYu6BkbVAbDX+7MQhKNpB5zEPXwrJtWJqnzbNvNP4kucIP4lb4BFs9jiTr9FIUtDRqjevxEYYFQYjRpcPHcOD596CN/6TV+PGi3m05mXRwXE"
        "lW0EdVNPBK2oIHyVCGQqzD7AGYV2rQWMEko2wmytmOl0F6ceOoJv/tDX49eeewk7O1MsrSyBQbh76xa+81u+Ad/6oa/HbHYPSToER+1GB5gEZy"
        "qlFLF+cAP/ybd9M1588fO4dOMmNje2TNolRpOalw4S54YN5ARNpl5Wxr+ps5ESQRFBGvuZAGqNIxsVwxgQg0GsSEklid7jqvnIKHbn33kLoFVK"
        "zLsEFqhRGspquBB0BUXsnC9XA/PZDg5unEI73ca8nWM+3QGFyke8ZyKm9m4DgFAyqZccKDneP0mvK6QDYOpeVq8xgLdvE3Z37iF2LUJVGzE0Jc"
        "xnU2ysLaOLM9y9cxOBCTUbN8DgZIpA8J6FIEqCcoPV5Ql2z72NtZU1UxeNrS+2AKnzbejtcQhYrDSeR2mmZFT4PN1EfMK6+MBtQkmJikUgYlXF"
        "ogn1ZycbG/f2wezgdCHUo4+J6p9WxbqqhD3zexWFngVS79oZ8jU6Yrgajw1cORjMSCE5o6gqeoEC539zPwsoUMi0qUIXI9pLqAYxuq61QdQOIq"
        "3ZEs0kgtGosUFU0RRBR7XVHqpmBE1GTUtdW3iCdUWYdS1Sao0xHCNCSqAkNnIu2tfig6cLO9rfUsrf5QnkWUOeacCvcKSlJK+iUp5mHqBYn3WL"
        "PzjfmZ7HOy0QQUQHNUWbHcwaxPHu4qYTpbyjexg/FgpVEOpMvt19fr90xqsz2VTd0wMvxaZsDUSNXJp/PpgZXKL4ZHj72MWiWkogmyjm12tGDU"
        "ah8rFwM+tgokbr3cfcr5gvFuio8sqeCURXIuAYEbsW3aJF3SVUlJwi56VkuNp5/qykSNQa00lNyh4151SnUNgz2lmM+p6IabepRj+3sjS68c5n"
        "ASEsM+FJYqrNNLt2P6unP+SBXEKoAmLX9c0e6YBoiht51kBBuec5v16MyUqiOhReliKd5jCrwc/FR7S5iAO8yCIAQhWAUGXqsG1MSUDXASJYzC"
        "MmS0uIsTUCiSjqqkKKpkaiFNB1amPrk1XokpvwLgpSjDb5I0u9Ztn3MlnFmkKJgBhMerZL6qmxlvFyQyvWg22UuKJ21ODlL1Uf6IFsgCAyT8Bl"
        "iJ5QTwGL/yVryhgtzNq5dVUhaULbtWWItDcQ9gx+zi3TobpILhZJSp5ZUKGc2WAGKWY6i09n2TnpOgQOqKrgC2quIIlYZ16NZwAwxqMGi/nc6w"
        "h2rQzSXLQzjKoRQqjRdbFMKbXXN+SRik0ZiZrAVPUTxYeuUxUCRmoEUQkpj8ABeaXSIPWDdLsfxrWfJoeurq6+uYjxf4gp/UxKsiUqIaXO9fKd"
        "J+DTr9indCzaBcbjMTgQ5l1reW7W9XHbzT5jcA8YImcGqoiltUpAyhPBB8rsLrOuEIeECVIXnb6WDOfnCqKhYnAd0MYIhaBtF55GShkhm6CI3c"
        "IygdhBKMCAO6b81XXJ5xVZfaLrOmvkMEoGE9B/rSqIIHRVQopAF8VwCWIZALNhFDRTJmkYHyjtJ2pYIKIlVaUsapi7frmUSQBCoAK+rKjGjdu3"
        "0QpAdYOuXaAKTRlA3feS3IUMhiaog0M4TxbJyuDUD11lHxXDzEhZsCIZtq9tbxmxY2zTOuEl2nt3d9EJg5sxYhdRVTViXFi2Edilbg3vR1yjaw"
        "0KJnkqaKjQaYNr2wl3uxprYRmpm4EklFiFsm8XRlKGhhpzGePC7VuYS4XGx+HCJ4uAxHsQ3A+PVkRRfWMJ2NkXG2B7e/thrZr/VkQ3oBLUN4B6"
        "VGvu2OrsdQjQqFheXsGnP/MCPvnM83jysUfAXGN3t+tzeabB/BD2sS+DQc3eV1dfaCrwJrbvPfDDQHq2bpZw4eoN/PInfxXTnTkOHKzAAiRlVK"
        "MV/OKvfApHDh/G4cMHLWOIyZTJ8413IqhIxNKY8eKrb+L82xexur6JUDVgJaSlTbx+8xb+3bl7ePrQJhoaGzXMPxN7QwxQCDdoucHnL03xa+dv"
        "I20+DA558AYKtTyr7yQC2i4mJp1Nd2f/CMDlfbEBEqeGQVuqyvcpSJdp2QqjYO3OZhiPRtjc2MJs9y5++m99AieOHkMdcr2+gIzvFyLfMy41Ay"
        "UsJAaoTBwJvoN84bNCGdnf7+7u4satuzh45ASaybiMjVnfOoCrF87jY5/4X7AyWSq6wYtFi3pUo+0Wzi4W1MF0/nfnHbgZYbS0jGY0skbN1lFc"
        "vriLf/zpc3huDViuTNyBfPwNa2/KhSpsLxLeuDXH9ugwlla3kIgRo4BCn9aKzwlSZdRVFRbztLq2tvqHdtt07fr16//w0KFD2++sC+jGd3WEzx"
        "DhKICxplTGqatr54EJbeowmoxAMLn4I8dP4Pb1a7h++y6kUyAEO725/+3BXUmHSnDIZZMUKXXu5wKFgWvME0jFnxuPRjh47CGsrm+AA9v4eGKM"
        "l5Zw/MwZbN+5jYUKFglYtAl1PcF80UE12AlPALUJCA2apQmWVtYwWVkBk4A0oKpHQD3GvdtX8Nl7t6BxbpuTTMSK1WAmohHKhIQGNNrCyuETmK"
        "wfxm6XXOqW0ElE8KaQycwakIQ5EEEPS4zfwsz/CsA7uwE2NsbnAPxpJvCoab49pjRGUir+1w5kGfdOakWdyWQF1fERNAkCACFyDhz2SLPdLyGf"
        "M4NSX/A+e64Q8pBi7tIwJTNw9C5zzhSsIxiqCkxjNEeOmrafcwkDV+i6BeqmMiJLRvz4VNFQjZBiQtclUywnQrW6ic3VNXSzKaSbZ/NlQXCRsH"
        "UhzKaGhhoURpgnQlX1MrckgFLvwmIXHWpOwqr3VpdGH8PS6J0XiCAiUdVXrpy/+lfrQB/sulgnTVWhe3Nw3R8q+TxE0XYRYEbV1BZgSXQcoE/J"
        "HghGEJUm6p6cOG+QYcq3Z1ahKkIGbSiVgJLIlL5sOhchdXOkRAgVO3aAHZmjGI8bYxqNxyYz38UyJrfrFmCqUFWNF67U8QyKZmkJigkkpcEQ62"
        "TIJzWKvEJBVYNFayJU4rMCNesJZcl9EcS2Q0qCOjBNJksKoPtStQEeVBZAALae+Q1P/qb6H/AotfMgKSI4YgY5gHLNfCJG0ljURJJr74AIEaks"
        "fpadYbbc2jaBDKhS5uOTI2Yl8xL3jKGjPSzhokAOa9km8VxdqcwBiLFDVVfous6i95iHOyZbILb5RjbGoAKSogrBdf/zZzKUkfj0UHIWEWtlsj"
        "E+Lo8Cg5MgVDY2PjD5YMtoKbPPS6iowmwxR4wJB9YmWFlZQh8e7gdqGFAfOXrgwOlTJ3h67y6mu1ObjRuMACKOmM0TMdUbRSTms9Ul5XIR3/aG"
        "lhtKBR5FXlnbKz0ranQw0h64oQVoRiCEAhdgsBVrlMCowGp5vKiVYvJEkixxi/xPDGXEGAygsJImRBPqKjglTlEFdkqY/Y/INIw5UJkBFJjA4p"
        "iF2Hrdw85LxheKKEgJcbHAdHeK3dkUTz/1XixPRr5B98cG0F3spq2NtZ1v/cavl3a6rXfu3sL29j2jVMPYMiaXanOE4IwXR7mhU0HUHv1DnCnQ"
        "tAf4ljdGUc1yuhW4V+Ag1kHZNEcKqcwRVLK2KsgGSQmZyYZ3E/PcYhAX8WZxWZk8uwckFtxlGBv1/Q7K2j/oCzi+3+3zO0hGQYhFKdWKXilFm3"
        "OiVk6umYEkuHXrJmbTexix4Bu/7mswaVhv3Li7f9jB9y7PTtQro+/55g/+R5Nf/KV/w5987lVUoQanhPHysjVh3NwmUBGO0lwq4Jwuovi8PPkD"
        "A9Uvco20gjjOZt/9fBanHIoY9y1hLoMdiDK4RMpgJgPgcvn7ouwN3as65u6FS+vR8nbao5GIopZahkEPxuk6kzK3yAxL6BgHk7Yxy7iYTXH79m"
        "3ErsPu7ev4tg9+AO999BQodQ9sbtwD2QCrq+O3p/P2bx7YWP6hP/QHfvfq1b/wY3T+wpvAQ6fRLFqMRmPU45HDpynjrU0/l31EDA9Cd6eU5QiD"
        "SkDJe4I+HTBxoDowZ5ylnMq4tbwqmvV6uB9Uze5mjI0rGE7CLrAEHnY2TfuP8x7oZTHM5WRkcB72JAHC/n58mBZUUXNVMpjEDhqNCbHrMN3dxX"
        "w2RUotpndu4r2PPITv++7fhvXlJY1dK/VSwIOS+HsgjytXrhxZJPmjq+tb/9VnPv/q5K9//BPh333uJSytrGN9bR1VVYNdbo1DALmiF1Owmn0p"
        "G7s5yHBsCgPt4DyYYi+DOE/tNo3AqtTaQf3kkL0fdTDODsP+QY/CpYwq1n5z9K7IF9PZO+RIuFyeNJV5b1RllByktyCFM5EMO+CbNCXTNlgsWs"
        "TUYTrdhS5m+OqnH8fv+13fjSfPnBCNcbuumx9bXZ38+Nra2o19swFms9mj27PZn93dnf3WyfLq5PKNO/xPfuFf4l/937+CixevIMGw+ZKMpcNV"
        "5VO/PcJnI1DaIotp6UEcI097tIeYeY8cnZL7ZumplEnVfb2LRuveDWCWhQfTyaiALogN60/OT+QBacX+0MbGw/ENnv31d5N9WirEJdQ8qCU2LW"
        "Jhn6riZA8XvRaJPpAaaGrg6OEtfOPXfgDf/i0fwrFDWyrdLE1GoytVtfzdR4+uf3JfWQBVPXB7+/aH59P2R7pO1qtmHDoRunjlJr1+9hyuXr+N"
        "2cKo26LGniET4LWFDbzn3ZAPcsjTRXpxRzudmX6uYhoqomJZBQf7XUiZOlImbyr26BBmRdKhMmn20+ok1T3oJndf5bBnRTTtN2dGGhtG0F1AHv"
        "7tuoiaBihnFaToZBa2zb2ytIQjBzfw+MMncerEEVSkSkgyGo92Js3kRw8dOvCTRHRzX00OJaKbd/TOR5dkLC2nH5q2s1UFL58+fpAfOnqQ2pgg"
        "QiWaztJyRSHU08RhepK1BbFndICYkghTYdyYBfBQmx2EQVJay2UIM5lII/MQQax7rEtuHeY8Xoc/G+AVMgDFUTpfZOilljY0URZ79KngA7S0xT"
        "Lcz1IADKvAhBC8l6CC8WgkdV3fA+SXH9TiP1ALUDKCe/cOxhif7jR9S2rl97dtu5pEVkoZR7Puh4qNCBr6dPTafvepjdJgOF0GShD60rH54FTS"
        "Rir9g34T2JF1n11ctnjPgvdshKI4WgWvPezdAKW6OZgHmDkK5XvRYdRR3u9QFlc9/dEBJsKtjBJIq5p10jRS1fVNAD/aNPO/ubFx6ta+3QDlA2"
        "/r4VvtrUeT6nel2H1fFKEkQqy8liQuVYHvCDBRkbHaowdO3j9hE4BQ5sh/4anNJ31AT+1PGeeAT7Nd2UNFL9B1Gk5hcR3gAVJp6Ab6WURU2Mzs"
        "/Yb7UKnlM+SuJA0aWsQD9BNyOmv7rQ71DlG1ExhSV9xVdfNXZW3tZzeJ7jzIdfqybYABXuBIpHiCiCjOYkDFP5Bi+pCK/iQxvgGKryQitWJLv/"
        "zcc8t9SaykzKWZMvyev2CRSt7uMgv8BfOV2IdLayF92N8kQ+/491L+jguaSLSvofFgsWUwK/GLbYAyzs4Frz2z7De0WGjog6f+Xmz176+tTaTr"
        "Ot3Y2HiLiG4/6PX5sm+A+x+7u7snFovF1s7OzsXV1dX1VnWtBtChA7r/dxpy34LuBk/X+IKqqF0w//Le5/NTdX6qLmVVu9Z91y5/X993vbp/L7"
        "W/4J4fDd5E5++//K49Vy/7l21/XYVqgwZ1XV9ZXV29hncf7z7efbz7ePfx7uPdx7uPL8Pj/wH15Rv0JW4bsQAAAABJRU5ErkJggg=="
    ),
    "notas": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAABEu0lEQVR42u29aZBl2VEm+Lmfe997sUdG7lvtRalUi0oloR1tDa1maaDBsrvBYK"
        "CbHrahbVr0sDWDFjBD09Y204YahrUBYzAQpWU0LAJJtBZA+1Yl1ZrKqsqqrEWVe2TE2+49x31+HD/nnheZJeixShRi6plFRUVkvOXe48eP++ef"
        "fw48+3j28ezj2cezj2cfzz7+//ig7fAhVNV9/MHHrllw7G656sDDRDT973gu3X3s8UPzO+cvXLu2tv7f8753HntyDzYXcdttSyf/rs+579SppQ"
        "snR1c88NCj1dLiIr3wlq85fXjXwmPPGsD/98Wvf/b/+K3n33P3F37Bi64c3L/nDb/+lv/1Q0TU/G3P/dU//POrPvRXf3NgONr4gYrp0y+89aaP"
        "fft3f9uxm/fu3fxyz3vnRz6y58P/7dOH77//6HeoAHt27nrn6771ZY/9D6973d9qCG/9/Xe8/H3v//CvrG+MFute7Q7u2/3eN//k699y9f4dJ4"
        "hIAejTXGf/P/ziL13/qc9+ftCI0PL8HF72kleu/8yP/csHiSh8pe4/fyWNT1XrH3rDf3rhp++85z8ur+169fzy0u1ffOSp//gv/+0b/pGqDr7M"
        "8/h9H/rY9e9731+8yYu8Y+e+Q/+c+vM//6FPfv733n7HXzznbzP4//vt7/+Gu+6+750ra3t+dGX3/h997OyZd7/rne//kY8cO7bny33gjx89uv"
        "ynf/FXz2+0d/VznnPTlbv3HTz08JNnvud/ecNbvtdem55m8fk33v4nez/9+Xt/+crrb/iTF77gRX88WFj5kw9+/GNvADB/5MgR95XajNVXavGP"
        "HLmDAcwdO/rg67/hdd/48m//ptfWw9EmfuP33nnzA/ff+9Mf+ez9d6nql4hILrGIdMd73vvdVb935Du+89v6tz3veXTP/Q8M/uAdf8Kf+vx9L7"
        "pP9YEbiTYutRZ//ul79//vb/2126++7rp9//yffVu1tmsn/uK9fzn/gQ986Mf+4G1/ejeAdz7dh377O/7sxvFk+vrv+q7vnP/Wf/xK98gTJ/Vt"
        "73r3/Mc/9jdLAPSNb3wj3vzmN9MWL0AA+n/+nve98Lrrr7vqh3/oh/Yc3reMT9/5RfrV3/3967//J37x1jvuuOOTX857/IP0AM/90d30iS9+An"
        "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"
    ),
    "planilha": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAABJ9ElEQVR42u29abRt11Ue+M251t7n3O71rZ56yZJl2ca23OAGB0NMaAJuwC0wQl"
        "IhqSJOjUooUhQeJMb0ZCQMCFAZJCQhCQEC6aoCBrcYbLCNLcuWLauz9KzG0pOeXnebc87ea81ZP+Zca+/z7IyqH9fJJdHxeH6699177rlnrTXX"
        "nN/8vm8CTz+efjz9ePrx9OPpx9OP/xEf9F/zh6kq3fH46Wu28/aBfulfxh81/nGz9Jnhc8PfPZr6b71/ZXPZM375Z+u/zM/8Lz36L/ssQI++B0"
        "Kzb+drTl3/ABGlpzfAl3n8uw++6+R77/7klQ89+QXaXqQmavqbfepemhQKYqgIAIUoEEIAVL7Mq2T7SwAlQmRCVgEpoEwIUKgKgGAbzX8rJf8F"
        "lQD4c5DY02UBkSBrAKAgoqU3JYAgCii0fk4DQ0Whqv6FChV5MKD96f3N5Pxzr3v+uR/9y//z/USk/8NvgHedvuvkf3r3b934nk9/9PWXuktvoj"
        "YghEhZZD9Up8ysqgIihuQMYgaBIKIAAUSAikBVwYHBxCAFBAoGQQi2AVD+tkVUKJTJn2PYCeW/STOYGSICZkCI7WfosGkU9r3le0RsUzIziAg5"
        "Z4DIn0dTy/EC5qLYzh972bNe8ItvevW3nX7Nc19+75+FjRC/Ek+6qXrs9X/vr77tM48/8FfSBq/x0bW10Aa07RRMxCFGQEGiGSQEQAF/wwkMUQ"
        "VgJ43q8fOVBkBkCzHevkoAKyNDQGHY23UT+KayjxXlEDORnXEPF/5RPR/2b/Z95eRLFttoWdFtzdpua3E0cKOJ8p//wzs/+vIzjz3+vqu+/9Tf"
        "U9W7/efr/zAR4Izqib/yU3/zbZ948FN/IxxZWZ8cXuNDp47w2oF9kBhAAJL0iGALr1nAzEuLpVre7PLyBEQAmAEChPxEku1fRQaYAGVwYEDz8L"
        "0EENkGAwBhqifeFjWDKEBEfTOUsGLLVl+HKiAKFQIzAVmAheLSmXP44t2PqnZKMbAutmYSFuiv2Xfi//6Jv/aDP/L1tz7/c3t5E+x6BPjRX/7p"
        "59/10L1/XQ+trO07dZhPXHuSsRKx3c2QOkEIAX3fITBBVBGUgDyEXYzeKiJbAGIaXQ/k4R4gv9eF1EO2R4GymB5JiH1h7YhDVACQ5QIl9CsjEI"
        "FI7ef4RlD4naAKCCwHEAFyxkpYATcNsigFVdx43bXU94k/9+m72sdnT73m7/zCO/QH/tLbfsQjAe3FTbDrG+BT997Bm5jHgydP0dFrTpFMgO3F"
        "FkCEGANS6tE20RZUFSwW+nNJttRzALZTV+91FQQQFAywgnkI1gEE/zaQAsRsG8VDtooOdzoxSG0DQcUOt+iQOfrGoxL+BSAlkDJACm4Yfd8j9R"
        "k9MpTsZ+dFhytPnMTX/rlX0q/8k39O9933QCOE1/7Uv/wl7YB3Avjc6DLbMw/ezSf7ud/9V1c+tnPhm+K+1clkY8phJWKnn4MCIQQLsyEE5JyR"
        "RGxBGBAIaBSyQZbsWXBQiAqE1BI/JhATZJSoKQhKnq8TIKo1dKvdFaO733eKCFQAEfs+hZ1sqad8+Y+IoO975JxBIAQOEFXklGsyur29jYP7Du"
        "DNb3wjnn3rLbyQLj6VNl/7M//y53/4Vz/x7lt8Q9J/txvg01+4/8ZZXrx5Zf9Ku75/Hy1ST6KWtauqZ94BITRgZls4Jsu8S4IX2LJ4P4rEDAps"
        "p5rJEjxP3KhsAgQEirYZyHILIYISWW4wiuKAQFVGV46ViArfTCJ2JWX1P5b0SbZrQ3KG9AkMAglBRcFkESnEiK3tHayuTPFdb34znnPLs3iz32"
        "rOY+d1P/NPfuGH/8Uf/8HNe20T7OoVcHbrAlJLaFgR2oCMjBACSsIeowVxsCdg4qGYh8hY/p+85FIRO/WqQPCNVO91L8VU7AogGD7A7LgAAaIe"
        "LVC/1kGpmmCWMkJqPqBeOlpkYI8eosPGACuYAA5WnuackVNGDBGbswUO7juI73rzmym0kW+/4472UhNe97O//vO6ti7vVNX79kpiuKsbYNZ1JA"
        "RST6ZAfuoRQMSA9PW0MwUg2OmiUop5GWZ3LvkJZ0AEMQRb5BAgpEiaoAqknP0026YqeR0RDfgADCSSUtqp+C0gIHYQyFc/qwAKsFqOQn6RqMiQ"
        "nLJdHUQCIrtWAgc0MUI0g2PApc1NbKyt4Tvf8GaKHOlP7/hEK5DX//gv/wKt/Y3D71DV+/fCJtjVK2AmPWkpubRe5xARe7M9uSIFRDIgVvcTGK"
        "AAULDNUlA7ZoQYwArkWUKa9dA+AVkRNCAQ+ZVC4GAnWDyxg+cBWt5jFbCoJYC6BE/ba7OaD0xsJ560Pof45tDynEpQZeTsnwuWx+Tcg9gizaRt"
        "0C06BFW88XWvw0tueyHP03xykeev+8H/650/8sFH7rpBVfm/9XXAu4nzI5Xs2f+nWqFUC8lcM24VwnAdktf1bIk5EUJgg2sXgoNxP65ePYGrV4"
        "7haNhAzHY92EL5na4CJgKHUCo4+z8pdTz868rCSg31EIVoto9F7N9lAKNUB6BqCSACecXhkDEDgS3JBYAmRuS+xyQ0eOPrXo+vfuFtdCltTy/y"
        "zmv/9s/80I/c/sTD1/km+O/iCghNw2uqQkgZOWVC64tMozvXTxcbgu8h2RM7tXxAVBGIoYuMUweO4y3P+VbcMDmBJAmn+y/iVz7623i820QzbR"
        "0qtutBstjmUhlyDbUan7RsSwvz7JeF3VTscK+DRGTXTwkmZdGH9Vc/OrwEHUdipEUHIgYzW0RQQt91aJqA737TW0CB8dHbPzndXmtf95d+/G34"
        "5bf/g7/7gQ984PSrXvWq9Gc2AqhqvPPcoy86uO/A94vImqoGcRw/MFcMXUv9XRE6WsLcS9iPISIggOaCjUWDm6YncPPkOG5ePYnr2xNY71q0FB"
        "FDqIBPFvFrXJfgXD/wnhOo/9IWdUjs9A9hfQj1l8flnHONBvZ6BSj5Q918Bk613FjOQIJ2OkHkYNdWVnz3d7wZL73tNjw1uzidN/K6t/34//lO"
        "XHn0WlUNf2Y3wGKxuL6JzY8w0UuJqCUCONibnkUhaXT6B0jfF0dro6WG5z4BXUK7YMRNxWI+Q1JBloTF9gy4mMCXEnRbkPoMVU86ke2uJwKrLb"
        "DlF+z1vX9OCJpyuXiAbGASW3Jfrn+M9uVoA9OQC0ChzOAQrCphQtM2FkU4IMYJ+j7VDd4tOgQBvuvb34iXvuA27HTz6QXdfO33/9I73vmJJx76"
        "b7IJduUK6IAoWTZEhMo6MzHEgS+lEdBTQRr1sEp14YMAISsmi4AbDp7Ci295Nm45fB1OrB3DznyGGCNO7DuC73r1t+P0/Aw+++gDePCpR7HVLC"
        "ANQxxAKve+Qh3JG/1cHbV3VQ1FHK30EAWw1CYeRykwgeFRjYHQEKgNdhVBYZAFOWBEQ2RjQpovECcNvvs73gRkwe2f/ezKli5e+9d//G/Lv3jn"
        "T/49VX2QiOTP1AbYmEw+P7s4e4eQ/qSoPkcyxZwVDK2NHvi9KmKnQwEoW5Jm6GCPJgWszRq8+plfjdfe8vXYj1UjAXRegqlgVRu89OiteAk9F/"
        "OrEu7ePI3fvv33cOdT9wEbwUs0jBK4AXdhTwYNhJLhFPvXlQVl9RZyTWg9R/GKghXIELSxgbACMSCplZQhEFQTmBpoTmhCNCRTFEQBIKDrejRE"
        "+M43vAnd/Nfw2bs/t0KreP1fescP6c//rZ94h28C/a9RIu7KFUBEi9uOXfeBncXOTzHzlqhk9ixcNAOUoSp+jw5QraaMpmnR9T0iB8S54pXXPR"
        "9vftY340A3QdqcQRcZEhm6yuhaRZxMwJ2iWQjW5sDz992I/+lr3oBnrF8JzK0LWKDb0jrWUvqVdq7nJ+M/KHAwFFl1SPQMYLC/gt8RgcGNI48s"
        "4GB9DuIASYZZQDMYjJRzzXNEDZTq+x79ogP6jO95y1vxVc95Drb7+colmr3+f/3Zt//d956599oBqPqzgwO0DccjrMLsHTV1UAeZargvyR97cj"
        "ib7aBtGiy2F7hiehivfc6fxzQRcspY2VhDH4GHds7gzu0HcdfWw/jC7CxSG8CTgISExWwb1/IRvPpZL4PsZL/P2UK03QlQpSG581NcNsjwRg9g"
        "T/kag4xtMyihklWUBIJsXcgR74BBaCYTTwjZ8gK151UiJM2QQOBJA4Gi73tAMt7wmtfg5huux47MVi7wzhu+/yff/nc//NBnrldV+jNxBajqxh"
        "1PPfwdbdv+H0pYIwrBunkYSj1v/gwsmwxmg4m16zHRgFuvvAlXx6OYbW9jurKCR9NZ/O6dH8TtD9yJGfWIIWA/r+IFVz8bX/vsr8axlQNoe1vM"
        "m4/dgKNrR3BmfgGhYYOLPQdhX2gm8lA8EEGIyHsUXFvNY5JJ4QeMW9WFfWS9B6OYqbenc0ogChU+JnKwWTOYCDkngBmqGbm36BBDwJu+/dvxr/"
        "/tb9Hd998/ZZY3/u1/+E758e/7gR8D8MCejwBdh2unsfnfs6QrDLH3Rb6s+aklCZQMhSBLh7YJoCyYZsKpQ8eQVRCZ0NEC77nrj/D/3P8H+OLB"
        "bVw4nHBm/xbuiY/i1+/8Hfzn+z+ELST0DZADY2WyhmuPXwnZESvpRAfo1jeD4Tx+HzsiOc7soQoS+1uopqnGG6BsyZ2XtFZKCigGUBuRSZApO7"
        "xMEFZkJCOvsJWEIslK1pwRJw3QANv9DPN+hpVmBd/+rd+GW66/nra72eTJxYU3/+Av/szb33PPp6//StL3dgcI6hEVtCYZQTVDpHd4NVQmFw1F"
        "AIi0snG0T4hCaMHYv7ZhSSIidtIMj589gwX1WFnbwEI6LLoO030t0DT44IMfR2wi2h0gaUK3CpxbbIIiG6Rrjf5aDdhVbmG5NKLG5WfJ+suGGG"
        "f9pW4opzp4xzGLoGHGZGWCTRFsbW2hmQRs5oQmBCtPmZCzLX5oGo8ohNnODByNwaREuLR5CSuTCV77mm/Fb/67f88PPnh6Qnn7LX/nF35Uf/ue"
        "j/3Ed9z84gf27AZoGWclpfeEwG8BeBUgojHKTUMdraKgYMBK00Q4gG9tYFIIJTAUK80Uz772Fnzq0gO4+OQl0GrEJDaQXpGZ8JhcwK/+6X8Cej"
        "txGRloWkxXJ3aXMw08P3Jol3XI5glLZSnRQEuj0urlcgU4YRWGMHKIyLlHkoRJO8V0bQUIhEceexRnnzqH9fUVbF3axupkFZJ7iAqoadCLIEvJ"
        "KwDNgj4ngAjChK35DiYrE7zhDd+OX/+t3+KHHnq47fv0lp/8R39fP/LY6Z/46pPXPrg3k8AVdKr8ZAgxs+96O4FUkX51Iiax38eQisyhCdjKPR"
        "4//xQYEYu+gy6Al17/ArzxOd+AZ7VXY9+lBnp2gX67s/bvJAL7WkxO7ENzaBWTQxtY2Zgi5QRwqKcd5H0HMKQk99nzg1IZqDOQxZpBVC/7EWYA"
        "McoY7B63XoRBwXG1wcrBNXzx7Bl84EN/iLiyivV9G1h0cywWCyTJmHdzLPoFUu6RJGPR95j3Cyz6BRbdAvO0gAbg4qWL4CbgW7/tm3Hy5Ale6K"
        "I9Oz//1rf/3I/80L//+Idu2O0NsCvI0w/8wA/dtM39j73v9g8fO33uUWo3Jth3dD80eH++snZQ4VP2OzpwQAahF8E0R7z8mhcAIui6hBW0eMax"
        "a3HDiWtwcG0/GkRs7+zg0oVNiAra0CD1PVgJmp2dE6hSgMcMoYEONrSfLgd5llpzDD/1vhnYaQsyus6ctRQ5IBBj89ImHn3kMSxmCxw7ehwH9u"
        "3DdG0VzaTFZNIgTls00wmaJiJOW8SmQTNt0E5bxHYCjgGraysABIcOHMLNN91ETzx+hs5uXaDNze1nxD7/0Z++6wP37r0coGlVRAxcqZG10LyH"
        "sgoj6ld2ooXmjBAjwjTinicewO9/4UP4hmteAdIFFrMFQhdxRXsMx288ihde91w8/NTjuPORe/Hx03fgkafOgtciMCEry1TQooFCKs+DmBDGKJ"
        "4WYqlHAGf8KlUWak3+xokLCSCsUFJEChU/yCmB2xZrh/bhcJ9x9qEz+P0/fC/uvu9uPOsZt2BtdQWBI0IMRijxTqSoGh7i5XLKAmaDnlJKYDDW"
        "Vtewf99BxOax0IlM/vizd7zhl97zn+/6vlf/xQf2XjeQQRS89+e8fangSh6SMSUoMuKkRdf1iGxduU4SLiLhNz/yO1BRvPK6F2IymWKx00FmCW"
        "EGnJjsw6nDh/HcI9fjJVffij9+7E78wd0fxflLW4jrE4TIVl463Zd8QWnUZyiLang9O8NoCdUamJuDKABQQaCADEGfkvEGmJHFPg4B2HfsIECE"
        "rScu4r7HH8K9Dz2ISYyI3IDAUOFajhY4XLzqIDaBDJzUyiD0XY/pypRi26CdxPbCE5vfeue9n/0Xu1ka7toGYGXHdu1vL7S8IUNLTRWA0M8TQo"
        "j2i/YZgQCdKC6GDr/6kf+Azzx6L17+rBfjhkPX4hDWQF3CYnMH2JmD24hbDt6Ak0euwDOOXIt//5F34ZGtJyAbAXPNaIP//CEceRI6yulLVKoH"
        "nWrfv24UHtRHIAOnwEBQqnU/mCBdNmFKIBw8dhDttMX+owexfWkb0itS3yN32VhO/vySs1VJKZsQhpwrIUDbNpCs4JYx14ygwHqMkEmQc9053X"
        "NXQFNg34K2KYHy0FYlDGIMQ2XI8Xag6zrjDSrQ5Q5dUFya9Hjfwx/DZ578PJ5x4GrcevwG3Hz8Olxz+BSmOsHWhU2ES4oDkwlecuzZ2Pfn1vDP"
        "3v/reLi7AG6CKXf8JDMFRwJ1qR1dmUDRlEjsSGWVgY1o5aWs7LORQZkiVAwyrs/JhNwnKBjt+gRp0uLgxhpyEkjOCAhAttBP2ZFIUeQMkEgtlw"
        "MH9LkH2Jam4YjUzTHb3ESiTLNOaM9yAtkJXuqJH3wDaMm0FaA8Ylk4H7Bw9wFj81BkaGA80V/EmYdvxx2P340jq/twxcZx3Hbj8/Cyq5+HMFPM"
        "NmcIKeC5h67Dt9z29fjHH/63mByc2BsII51ADRMcWrrLjbaCBygGqViNAkDtFIqXf4EIklzJEoxjoGI0c3A0+nju0XC0spHFVFDZvoQyQaNBhy"
        "RAEKtACIoYW2sfozVmExRtbNFKwM72JlLOANLewwH6eqSMyS8qzrqhmi2PgSzNUtPFEIIlUhlo1CIBOEAg0Iahhwhn+22cz9s4/eST+NSj9+Ku"
        "K+7Gm176LTi6tg+8EMilhK+66hZce+QK3H/xEUzWV9Dl7AAQ14x/IHOMEMAxXDH+t/I93jiiQQxq5SIzSLSKVQFCEgFE0DQNcsrONhNQNvlZZg"
        "+TVmIApCBSZMdJ5nkBRKehksHTHWUEthyBeY9CwQ3Qq+JcYOTK8inZvtfXgKt5ysnKgsYBFSTBRCLCVo94scf0EhAuKWS7BwSYhAYxRuiUMVtV"
        "vP8LH8Nvf/Ld6FpjF8tCsBqmOHn4BPIiQ2TQFVhDx//4xpQv02VVNonZ0Bm06MBKlSwiOdvGjqEKicqaCgD2jSOjvkfgAA6NXUnMiA2Do3UWKd"
        "oRjG0ARUKYBMQ2oGkj4oTBrSJMgNBE2zOBgBj3IBLY4tHFZvpVInqHqu4nIh4C7zLeXuVcIWI+X6CZRCgSTh46gTe85lvQn9/GNK7gUj/D73z8"
        "vbh/62FM1qdQycgMoCH0HeGzj9yPnRfMsIIVrEymSOgxjS0CBRdvLum8RgpfqXf+OPQXcej49dZegpryiJxDmlRs4cXk7aRqC1yui6I99OdQGn"
        "IK07j63U8EhNKwGnUV2aKAQEDBWcpVx7gHr4DFAienMbwpqa4TMdspytaHK231Qv8qWLsGhGDkiJAVs0vbONzsw/WHbwByQm4Jnz94L+554jTS"
        "NEGRDIjtFbQQHD1+CJECAjMoZMzzHOcvXQA17CLicQ1vC1gFBDz0Agqvn8ikXlxpagNhteICcAaR8wu4StlN01io76wD3a2ql7zfUDkIfv2UUn"
        "TQLg4IqWFXPNKuyN68AhJhAqIroBJFMhQZQQcSJkCu3hl49n3fg4jQNA0QCJd2LuKz93wWbYjI5+eYzBjf+LyvxSuvfREOXJxg39YEx/oN7N9s"
        "ceP0Cnzri74eq2GCHAQLzpj3PR67eBaT9WnVDdZ7vYg9aZn2ZVn/oFsof8Zk0tI4KJ8v2ftgEsL18+Tt5vK1Fg1cc1i6o4ARSsLy4hcLFFW1SB"
        "cHidzgTUB7MwKUipoBDSEQlJAlg4SrypY88RHJBtIEs2vp+h4hBlxYzPCBOz+K207dimuPnMTO5jaumh7H//Y1343TTz6Ec1vnsDPbxr61/bjp"
        "1A04OFkHtjpojEgrE7zvU+/FmYtnEY6tICXruddSjtRpYlTv7YLI2cmLyOpVDJkEjEZgDUYkVgvNA1tLNBsBtUrItWoQ4R4IWrCG2ogacqTyt8"
        "ngrRehPIoeAZAkQ28DcW9uABozfkcaAHGRRNntxZ5FJCOJIsaIlBLa1Ske2zyLf/kH/wHf8+o348SBg8COYDojPPfI9aCTN0BU0VKL1PVIix68"
        "MsEsZnzwkY/i/Xf9CdrDq5jnfuAhourElup/HUcmP7k6soihsY4By+4gl/9d7vnaT3Bd4uVknsIvrKhkxR950ChSSS5dNOt7r+QmtJeFIap5dO"
        "/pkAx5xSNFK6aDCphEAA2YTBosdrbBay0+du4uzP7gX+MNL/gm3LD/SqxNWqQ+gRbGsVtwjxwFKTKe3H4SH3joT/Geuz+MnY2EzKVU85OVizbR"
        "IL0hBdUB+Sv3vA6SNhkzg0lBYmROUmMXFc2glo3CZnZF5Xv9V0VRL3m30crOPMLOCdDsuUDjL8vLZwlQylXUym5yMWQEexAICsHJFRidhjzi3h"
        "VypZ+Gtp2gW/Sm3AkBOQDx8Bo+8+Tn8cXf+af4qmtuwS1Hb8CLrr4VV04OIu9k6EbAnz50Bz752D24+4nTeHx2Hvkgo3MxKhx6FpXa2BHn9v2X"
        "TrLqgFTIuAqoLiEDV7B0FkVGxaQINLtq2TeYAKACOjlNXpcg6WUV9Ejv7nmLt89BIGJSCGmW5uD6/leo6qeJ6Pze2gACoz1rQdEYOYuTPYIhcK"
        "oe2uy37fseKFBsMPaQ5Aze32IzK959+mP40N234+g3HcL1V53ATrMDji3ee8/H8CdPfhrTQ/vA+yZYdHMXoYiRUD2zN9Km3/XKlQJ+OcOKiBBG"
        "DGGqLKHRPU8MUReZOB+gJnvFkoaGX5+KyMUW0LMGp6WbT519zpXUSrq8EaA101AVQMA5y9qkaf7WvRcfF1X9ZSJ6au9cAeM7diT81NGJsgwaSz"
        "IwGnXgaAy7TiPWju9HM1dcbBd4Iuxga3IRAT1waIJW1tEHRepnIDW1cNHqlRDN/sKUBssYYqOMFcXvuO4nlBCublVDtdFFl0HHS6VU4CEnAJXz"
        "X32I6lYrQBN5U2R8BY1wE3v9NBDVR+kImFpSugI7mOytJJCH/jrr4O+zzK+jSrJcCoMY+vKGjRCk72u4fc/9f4RPPHA7pM/IU+D0+ceQxbJrZj"
        "bahrhxQ7ish++UblWvu0dYRNUOgL6EC1io3LWaEIFSXnL5IQ/RQroEdjHxcn3EWrkA1bDKowk8MQblpY6k1PdkAKsIqsRhezt3/4rW6It7KwnM"
        "zqTVMdBKSxkx89jFU0cZOo3yBK6OICKCHAl3P34aMssIkZAh4GkDaoO9+Vkrz5+UEMDGOr4MfSwwbUnGUBzEyMo60qGW11Gdz07cKD17OFhTw/"
        "8IZbyM/jySqV/2u9YooHXzFVdTVd+kJfRzqJFSFSQ5bazG5q26pQ/TOj22p8pAYgaH6HCm33KXl1XqzY8SNRwgKVeB+mbKagqblBLCNKJZX4FI"
        "Rgxs3PpySj0Zs9qZqqegjIIqFQr3aEFoJPdW0gFtWyrvtDrX2tWBmssMlYTUhR33EaBuc1EMqtyVBLqcjAJcwTHnKbl2gQaxijcftewKxUWs7Q"
        "4itHuEEIIEt/sxQo6VeeQGDGMTsKBl0am6cw1SXO+8KaDOkBEocuoMJevN6jUQQbJUhxAtC5mKMoEBoSWKmtQoAwTlQaXkBhMEXnYXq5GChrLQ"
        "vQoLsli6jerexUsmh8xueePhb5l49KVXoFvVlEpBxbmNWSHZ0CFi3l4stn4PwNm94w+ATgAsVFUGHH24w8ofrUiZjtrEy9elBQ1FKBUBjMiJZA"
        "2YiAASIGfbXAzbCJql9kvEiRfFmELyOJFiEILbz7krmCgIYYQJ+FujwXMHdeMQz+rVSa7mPON8gMt+z7KmI0vaoT8xAodUTF1EbKwqu+mHZFM9"
        "X3D2fM55o53u/97ZDFfumQiw3ranFwv52Sa2P6yqVyiBRWUw6eaBnjXkgzTo6NnudvJTDYdDQ5GXKVUrWEs28wChBs/0AeSRkBPEEDCIc3EcQi"
        "ruHwQr5QIDGj3sGqTLCACbtExFq66Rm2Il4wwgAjTb6wqR7bSi9Pj9dVd6vBNLlICcLJdRQp8yQqkGKFsscN9CE7W6MSaAyIyAoEFxQSEfXVnB"
        "xT2zAYjokqr+et930xjij6nKKkChIF1YMnweSJdN04Cyotueg7OAQ+tdw+TKIj/R9b/tTbGM2U5QHuUSquRglEWAEmeyd/va0CBlry68Ds/ldC"
        "Eh59J8iehyZ2JPikiS0MEUzMwRSbM7jBrymMlbzMXzGIM/sbrdbFJBDA1IBF1O0BgQJy1SNs2jSB5VF25549eSZIFqn0Og7Z357Keeuf/4rxHR"
        "1l5DAhezncWjop6XF8qzuhun36XMOtS6WYGF4NTaYRzlfaB5BgUTdWRIbZ8JSfX3AwiUvbxk7y3kkcjTlUAEb7mq9dUV7N4EfseW/KDQs9XKPm"
        "ZG6m1RlAhJrDyL0QicZi7N1oZ2W7pKHFauglALeQQWz/UZyOSuom3EY7MLeGq+adEm5cpbkLEvkVZMQb1CSpe2N+/crcXfTXVw++kLZ75mfWPt"
        "B0VljYkDVeHNeBiDVr1+CAHdfIHYMV7w7K/Cq294MWiRDCkvnTO/f5Wc0yNSFT0FcmVijyzB+nRORcuSIGRzBZTNTi5ngWp2F5FR6ckjzwIeOI"
        "0kVpYyATkZb1+D4fvBBaLFXCoEq3GXyKROJiFYiZykQxACr07wu5/+I7zv9g+jWZ+aza0IlJ0Z7MmlSI/AoRJWFIJul639dmUDbC4WN0wC3qkq"
        "z4NSLM5nX65zVhDCtOjRcIOgikYiVqSB7iQkLp6BniYWXZ87eg+GH4M7KKGES1gyp4IYG0jDmKGDMJD73hLK4iLKqJuq3E/JS8UYo9nBwyxrOC"
        "kmISIHwoLtakmez2R/ncFfKxc7Ghos5qHq+QahzQzqFSxGn89Z0ItVNqWdYZ6FyaGCZZHqbrt778rz5TSZiuiVKhoHwYMMeLtXUkPrVUFu4tB3"
        "HXKfQBmQzIbeIftQiAF+HQ+PKPMCSLQ2VFSNgUTZ63QO+Oz9d+MT934aKZqIg2EhXUa4hEIsR/AbRzQjsFUHPMt4wU1fhRc/9/k4/YWH8Ief+T"
        "i2wgKxaa1C8ZatFPPonEdSdHct84jU9wvExPim216Bq66+BrnPQ/1/WdQo71MtPUcGFyntwQ2wsoYtvaCfA/FxVZmQW6uo2N0dQhgigQ5afRUx"
        "m2YmLGAuYNQEp0GJGz9XUN8TQPKSzTYCMxs/35V9AgHUlEdnZufxqS/eB90/hRZuQunM1caQs36VK10sueybLi1wan41eNpiwQn3n38IT05mmL"
        "Qrttjkvj8ysI5QGEOlryNi4hgi6PYCL+tnuMZb1jkLJhSgyCMSSpmRJIOLuQtKmHi3OaG7swEmwNks/buZ6SVE1BQIJIPBdqRdFjaAP6xsnkEp"
        "o0/JGDtsnUEqHj4iztPHaIjDMi3CuPI6kCh9ZtA8JyQopI3AaoMkGczR6Nkjo2gqjRf1OUQEhGhd9wYBk7UJOiRDL9emiFOYxUtPtWtoph/BvJ"
        "C9JThELwPEsihiitBg8waiW+BCkh+SOBhoVOyp4BLZzKhI9mYE2Oq6q2KIfzWlxQYAJiGklIHsIdLLJgZ7SUbosyCSvXFM0cJhSuDIkBGuXggW"
        "tnVKiWeOXHVKGMRo3cnavoVEUfS+0pm7B4nX6Vqem6BcZOSVAeJDJwJy6pESENF4aaaQTmyjafEfUsPus530ojSsmr/sya8joszWscy5gyJBpU"
        "FgbzF746nyCWBW9NZMSvY27MUIQGiZKE4dPhu8dJJCHOXSLBAGIDwkccJI2YYwiKYqtarCzWUfB9tIisHazUfOQYsHEXsTCYCYXUvwfnwuTR0a"
        "6ix13kKhewdzt7SWMrnLqfMUVMU2UONViYhxBEQQXAybkasKCgAoOztKLY/pug6RIgK5Ue5IlcTgAe8fQdCWC0kFbXebEcS72A20HHiY4+ZvHH"
        "tDJZhgQ8oYFu+5axEVGYGjlI6Sza/H/s0RUSmOW+7/O1IemR0NIWc7bUyhUrigiiwKcuOIYicbgjWtiBXF0URF0HdWMSgp+rQAALRNi1CMKFFs"
        "4nNNeEUMqmafYRAAmDpCayd00hoQpVnBVBTD2WBmMDQTRKn6HA6QI1FAIM3aHtp34OsfUT2890ihYYitKoUexUuuWta580ERjMts2rh26wr6p2"
        "WYxNj2nbRy9YqiloiQKQ8iUK+/BYpZ36PhttbnzAShYFgBlvV/GcYmDjHWNnKIDRhA7szpA0UB5z9JxFS+pe2khWOgwy8jmpFFsMJcm18V6ydy"
        "c8vs1xL7r+y2+v57kQSWrGtt077t0vkzWVV/kYjO7iFSqLAIkYDMZVvHdhEGbfJl4xGqSXOdKWA8usILyM63o7JIFV6100coH2dHCq1LqKpIOS"
        "PEFpPJFBwjJPUIHN3pw74mUp1S4fQtdgeT4Bh95y7jlsM0HNFSixha5OQDKGMcLObHlgLFeMJSYTRNxGJrG5HJL8qhbW1JYTMysBgqGlKX3Pq8"
        "JCaKpHn/bq3drjzJWovHZFt/M8bwfQSsETEFJ1pwdV72U5utty4+28/apcVz3wwWy12t1etvRDRRs2Idq3WAPOr6W8MncEBYCOTCAjn1pq9TgW"
        "geUbm5jH+FEjt9S5FlBg4t9OIcst2j0QaaFN35beTYAc2iStBTzoMC2nMTriffO41FT7i9AKXy+1vZO+EpGrYBFMrqyN+4m7okalUOYTt3898g"
        "osf3UjPozIceefA/BqLvgWLV1FhUorft9hKeq35gZCFfCL1iIXXE0B5yAiSUARtKZrqIbBulcim9sTNlgHrB1UeuwDe86BXASoBw8DfS3uR6zx"
        "YSBrPV9U4FI2KEueD641dhvj3D/pUNvPy5L8ZOa6VpdpcQqQOoCnnT4GqbLTkYT6kqOCv2T9cdvAI4mLUsRbbrSKkCQ+TdUS4DKRwREslrcXXj"
        "u3VbH9kNWtiubICdnZ2rH+wu/bWcZAPElCsSyNWU0cSVWpMbZSc8evZsPXmgbVssus79/AYMVBCH9JfiMPjRKVWBgUANSBRBGXne4brjV+GGa6"
        "4zbx/PqG24i1Q+Xk3SSslJhctB4KSghSLtzHFk30F83W0vg0yKIVWqJ9mHEJqDSP2YKkQtIkBgRCWErYyuy9Y+VpOBi6rpFZXqawo0mFioluST"
        "VEQXKfePYh/meyYCSAiHmejrUsorNtfPSxyhke06nPpsWThH66cT+fQtYnBkXOp3IAHIyB4Z3Kd3VDah6v2CZ+I25ClSRsjAKho07QTz+QLz2S"
        "a8SWcLwYSEDKeSgktPocDaKsiS0USGdoL1sIL11VXM+wUubm2DGlt0ydZP0BGUqzQojZgGwUmGgt1M4mDcsDxFDAYODAhnMEVkym6SoU44UUit"
        "O0Q4hO2u63721oNX/GMiurCHqoDW7SFUSGvH18O5OCmTR9ILQk6CVoN30gKaaYP7HzmN//Tx96FvpaJ/JZuvA+V0UCKSMsDWAQyBkRYJV68fwx"
        "tf+S0IE8ZH7vgkPnbPpxD2TUx4knq7ZhjQBCgPU8NFB9SRCKZG2s541Qtfjpc97zbcefudeP8dH8YsmtkDoKPKwvAAdYWQFtV31QEyUk6YosEb"
        "X/HNuHb/1SP3UqevsSLAroQwMCEsGRUoKymD+kvnL3x4txZ/d3ElNfyOMdax6bLlqsOcTDYSHtm8hHLXI5FgUxf4/MXHQPtbZC+dqA58Kqxel2"
        "KNadwBoERI8w5N02KuCRwnuIAFHunOQ/MEkmSwiEvOuBkNhqqkdVFkzWg4AGmBJ2YXsEM9tmWBL3YXcQlzNNS4jZxFlVCcQ5hGA7LUR8x7pBKA"
        "tzMWyPXaiSGAKEA1OSSdEb3/UWXrGCaeEwCJe7AdDHSDIYKT16y/zijsaWaqSmEpBnJqAIi4A0cbCCtrU/DaChbJLVYz3OdnoBUVW1ctFrSwhC"
        "pQQNM0kCxeBjKalRa0NrWB1W7rXYwdRMaSseREUuvekXsVxTYixhZgQmwiJpNVQxdHsjJmm1bCaomkLaDR4esGjkCLBk1gQwIpghCQavVgY2uy"
        "VylmReOjcku3IzDi3lQHt15C0UCIVZh4o5I2hjqZHNCUguz5CU85IaeMbj63mlfLcAcZlUIDL58Co+hsy/DHUl1Et3Hpug4hRTARusUCRME5gZ"
        "47BPIxbwI43ZzIDJ5DtkZW3/e1/Sw5I4S41LLNDnsWg4iyoAUGj0RmYauGLxTZWN/3iDRFaFpI6pcGaY2VRGUjqSjSXvUHWB6sqM6ft66/ddrG"
        "97giS8YktgjBMvCckvv2E7htkHPyuz1Y02aJQWwMn0GP4NM8/Y0LIViHMWW0IUKSWcS3YYIs4oxi31C5OHIYAbPc4ZQJnAUk2UkdgwoaXuYV8M"
        "lvwJFwxCJAsaUFMwJPQEIQP/2T2GDSRPSakLpcexaFGEow00sjxBhlVABem65doapTItqVKoB37QoQWvIEqo4aKtWjX0SXpm8iC7qug0gCMyPG"
        "iD4l5JRQFBn1uiAnbJC3jV19LJfNIsjSI/U92tiYOtfZvnbiOucg+GbN2dTLomApTh66lK9EYsQ4zBwmDC4gJfTriF5WuJAGDsow6JqpJrXl/c"
        "l9Mqu4ypcwT8EsZVh1EbgARAh9Wqyvr6z90F1nHv5GVV3ZYwYRviBZfIxaGFHB2O5x189zAJAzhLgCH710Nnw5BiTI4KRRSCFji1UPlUI6OJJ5"
        "S5dCMNPG3Ndef0JGFkuwALFGU50gkn02MA0mURBwsKQrO8wbmEcWs1bD55r3DP4+g1LWX7u3NFmsMoiBwWRcCHP9iFDJZg7hQJWVo2k0VhfWmS"
        "SOAG5qVlZ/eKvr7gPw2b2zAcrL5TIgySd3FKSsjGljBrIZLhuFitFLRhZFhp+KHOwNZTIyRS2XBkMmHenzib0kzBmak/cJ7PUsug5B2KxfUnbb"
        "3wxRL79gEzxI2d282EYJ9oKc7ZXnnJFyqsRRBiFnM3PIagRRqvyDgVdQACHWUM0gS4ezaRpkZDQKLHLyVjRGTmFc6WDk4U+zQlUCVI5Qj3ZPJY"
        "EGBFiNL9lBHJTpHW6E4FM8BAJkQiBb/EWfQbFBWmRgLkBTBjW57q6ASezwspiAstinMNnIeF4kIOQqA593PXYubWM69dc0gpZVjZRCXrsXBD4p"
        "0DQRmjP62QJ5kRGoMUv6LkEkIYuVsEo2oMqIydlhbq0eBcXurQhhZ5fm1jtgwny+Y0mdJ5UqpUfhG5+0doS90jVNEtOcBB9LQS7uqTKQRuLKcZ"
        "9eC8Sana7lC5f73qaFu4hSk+Do2kF83bNfCm24DmGkQgOj0lb28lKl1uIuPkLKGYeadUzRIG8v8Izj10Bf8AqEaTDnTh0GQWl1/0omy/I+PhEh"
        "SYJCETvCdUdPIW8vcHzjMF7xzNuQGjOnZLWyTFwcMnAMzQIPJDUaFhUwLzLWeWJ8AxfRmqsaFXV8LaNLN1lIIclEsCSkpNTlnD++fzq9uLfMoo"
        "vTBtnJLpJxOxHqti1F8KjWnest+22EkGc9rj54Ejddf6M3kD2IM+oGkDrBy6d/hCG0B2JQIEiXsHNxE33f4wXX3oIX3fQsnywebMxsFWmy37XZ"
        "f0ahkakJOGIAJWCxPcNiawc3nrwGz77hFpsJWIUJRbenS1I31ZE3Gg32b4EDts5uopslcIxVW4iRtUx1JVRffLeysy4xsYquNyF+73bX/R6Ap/"
        "bMFVCTvWKV4u9R5e0Ugbvfu5rF6+kFFIKmjbh0/iI+d+4LoMgWcp0gS7CanorNa/XbsZOruQcH8+6fCOPU/qOgGPCFJx/Fxe1LQHSWzUisUhw6"
        "Mg1j5QCnjbERQ3WecWT9IA7vP4Szl87h3JMPIwf/DcRyHPZp52Xxl+ZSlA0LX+kEXHfwFKaTNcgiWT4gQ4nsGYMJSXSwuTHCGJVEeE6k715L6a"
        "m9ZRYNVbV3xA0XdBgT42IJgYCp1LilxFFoAMIk4NGtJ/Brf/C70NVo3TFHEItCqGrmvV6nIiX3YrBbLHBq5RDe+nWvxb6N/bj9U5/Fn9z5cfC+"
        "FaSchhxASt1fSi0fF+uiUtUMEkG7IPyFl34dTlx1Je6565N472c+hu02o23iIGKFNXlo7INc3E58AwSfNTDpCN/7DW/CNQfWzRcgO5ilxbvAyS"
        "nMPl2FHfNgiL3oWRb9tekk/TStrj2ydzZA31GIhFhm8ngUYDduGjtnlnuOnfvvZvsQESQoLvQ7CDpBLgbTQpd5b/kFQWREC2aoz+PrugX20QoW"
        "fYekglnf4fxsE2GaTBYmMnIqG9g7Uhs78IFTCohg0hN6yVAGZjlhK82w0wJzHZpcKuwQki9kZS9nqLe0mf0gBAaCx0QrhtCozyICL0vKCguIuD"
        "jJSQhhfubCud88uXLyoT2FBMa19ovpXP43kcPbNOcNLVt5ZAoBLNueqmZE5qrTt2kajDiJCNMJWLOzdbS+GcX3m8rcNzVcXZylG5roPvsMSbY5"
        "JtMJqG2N6CGDtLvYuoiq00ldh8hkzyGCVoAQI8h5gqFtEFoBcTCGjzuEFWOJ4No+I5QWGVuxlik0N/Hev9YKREesXycR1KmmA4fCzsqelIb1s9"
        "lEBCdE1ID2bFm/9D46ngmDk6qFS1PPFD3/oB1MkqCpQ1apR7QIJuE0s6BUufd5ZNueUw+NqWoKk2Yb8SbZ4F+iYcoHinOJVKWwW1gVPS5yQgVn"
        "cs5IfY+UFCGODS98QKaqzQMoglAXt5r9qyN/YkMkxv5FFV8czVUsG8cQRpuwVnoiWbISke6pDbAWVg7HuPXnc5ZVKBPXaSH0JQrhatpCXE0Sid"
        "jGxhAQyF0x1e9IJQgX511C1AFQqhPWfVZhHeamZWK3j4up+4frIDjUj21ApHeG3K2DaslYJ4KUoRFES9bvCrv6EsYcRgEQBn6Bmss4O6K37Ks0"
        "4r6NdJQjl7rBkZxob1rF9oUhHVSZlIo5ko46hOW0V9EIFyBn6H2bExe8nMtDa7UkaTpqI4/vdMmQbJl5luJLIE4sFfhQOfMFQrGJ43KhjHyEDa"
        "5G8EkgITj3YFDsELha1AQfip3DyHOwGDy4QWWlwLnNjOggka8GVmzNMYsEA7xd5xHUa1P35gZoenP1UFHSeirV7kEXgFSTRsCAcef0SdDh9NIg"
        "IK2Tx8daAhqGUgmGTYPSmpWRpxOPBlSURKxSzkd3sPMSqZScSk5aoeUBkTr4HxffIsvehyjHxXKOhoxeUQStFgUCyHB9LtyB4mdkCx5Hp5y9rI"
        "bKl8wzxp6aHt50SQJdYKZMZE7XQqO6m4qQ0qTfOuoaFsmWsukJstg8XYpl0sSQQsqoKSyuvSctNuyEXBYa6oob4/dlMQm4uORLHLYXBrgJ0GBy"
        "VrDxEkOkqsFiJoRI6FX8SnK2LwEa7HoqJWTtefgGpBCcCIMRJ1IBlpr3WAg0rWMgLNtm8WCfJ5c5mO+pCLDeto/0m+mfN7F9BwH7iYhNtv2l41"
        "lRO3oC1VAtW1ksuQs7yTh5ooBk2xTJHbTJNkyWgR5WogczoLMeSRbO6CFgkZE3F0Y/U4A4FgG5U78BJa6TRQuZI4QATQk6I1Av4AzoYoHu4g5y"
        "HxBiUwkuBh51Xr4zRiNLHScwsyuRDOoJ6HtIsmEZFNhJsT52KlA11Rwvds2hvgJTo3bLIeRkw+ENue/WRPUys35U924aDWIstmzTpjU8XASnNo"
        "7gu1/1Omjjc3gwePqKS8ZrAiXFYlUrikcETGmC/c0K2h54yU3Pw40nrwEHxxqKEJO+/Jj4AgWbzT2jzYQrDp6AXpzh+dc/CyePnkAq5hE83M1x"
        "ZHuj6m4fNIA4xJazBAWOrx+BZCClDlkytFc0Ky26Lg0DOMtkEn/3jDlIyCK8Mp2cVNUJES32zAbgNJlCcHXO0gxc9oHanCXXigBqHTgjU0b0XQ"
        "YLIydgGlfw4ufeZpO0PdxnVwCrXHYqYMMYhQTkkaAJAZwV/fYCs9kcp05dgavClei6BbiKQQgUrNqo7uA0GDszkY+3F7AQuAd2tndw9OARHD55"
        "HIkElEdDIkgQQlPzFipiE4qW0HmeQSJoOGJxfgs5Z0wmE6tkYoPFYgHmuOwxiIEx7PlvSEnWN9Y23n7XmS9uq+rv7wYraHeAoLjYZsI9IYbjRD"
        "ShUt/7sgefscvq/j8gGwPXG+VLmREmDc5vXsC9X3gUM0lVKpaKhapQTcbKVI7SDYQIKNqVsKoR1xw8iTid4JGnzuDczkUzV9DBT8DcQclZOgO3"
        "rwhWrb2r0FnC8fVDOLjvEM5cOIcvPnIWffQBFDqwnkNoIJrRMNcnoap+LfQ+QQPGDQdOoI0Dz1ChtoF8kKYWu0tCrWYKKQSqjKzXx0BvBXAHgC"
        "/sDYeQyeTJfCG/C8CLVHKjogMVhgBkHTly28nrUzY5tcPGxIwz55/CP3/Xb5r6RuGlkZ8qwcjdW5fmEJe6fzbbwTX7T+B7X/edmEwavP8jH8LH"
        "7/okJvtXPLO3Ac5UOATV0t2xdzL2EKm3X7cF3/LKV+NrX3EVPnP7R/GuP34/upjRxNZdwsVnQDXGOGoYRMGk6UuDqixKtT3wv7zmrdg4uA99n5"
        "D7DOQIRMuBZORTUeBiErenNTp8AtFHUsr/EMDe6QWc3+quCtP2rwp0gwNzKeeUBqVUBYW8zaGsiJMG/dYWtE8IlCFBMZ8A4UBrhtBKw5xdReXT"
        "lZKpzPu1UxgRGgGmEb0qJk0ErzTAagStt8jZRrSrW60El6sbm8yhVied5AywBkQhdMjopEOzEkHrEdoQ1OXjRNHgabI7v3eQiBjV4ELZuoTUG7"
        "8gtNHH69p71MSIReprLkOFFu55DsGEtFlzZqbt85tb/+BZJ678BBHlPTQ4smWa6YqqsIxs2FVkCNUYYF11BCz3CaFtjceHgKQCBLNey+ThL2AQ"
        "b3gXj4Pl2rn4/LIiCKHXYSJPl3okMZZOLwmdKkLT2oweKm4hpXYX5y2660iw8N2bAyVi0yBlKyUzW/cxqyBycT5Xz9AV4sMjqAxM9FtcNKGNK/"
        "X1qRonousWpRu0NOsQdcClOSfYIVIV6XcwjMXcK4SQjuoFO6JdFV5/Ai2FbC4qF+fdp5zNd0/H4E7B5kuNJygiv1wcu4O5xmounn9qrqEAGnY3"
        "T++mBxUgpdp7L4MdqqGDwBtTihDUTMf99UvKXloWRpPBvFoNQdnwfz/18HKOvSdg7eIG0ou7lAQbYauCplmBBIGUKsAFKzSiwg/jeIGUEnazF7"
        "A7gyPb9sk+pXcR8U5Wc+kdULcyPAXLQzSczye5d/nUCDE0m2d32B6ZS/MwqavM5SVmcHTI1h1ERGG+QyJIKTkD1yBnZiNxxBgNQ4hsJo7BehMx"
        "RoQQC4KFGCKYYnUnYyZQsF+AYgMKTYEah9fmuY34BsrezMo5V89DUTUjLRJ0s0XNkczNlAaHlYEr9hV57EoEWAV6Ac6bHmp0Emop45IwdR9fp0"
        "U3FMCBTRdQhZRlJJvj8oN/ew2rBSfHEqYuPrW8N8SQ3S0sGCKXklUWXIdHyYi64wOnvP7O2TJ6Lgpddaq7ewAImX4wSHDPQRqcS4jAWaFBah7E"
        "IKS+Q4wrxoJyOThFa3g1MZrp5dj+SUfzA7SMjqkgEe1WFNiVDbDddSebEN+qqhvMNjmsZNjFyUurqzfVEEx+F+cs0JQhmm2QpFiyZjkau85upL"
        "tnmw9EbKbPyAqODIqM0ERz+kypgjMlehTyZuHcjRHKMt+vSL5tmPTQy1dkaGBoNM0gO1XdjQU8uRyqNa4u0q6XENMDpNwhBD8SotA88kqoPoij"
        "3oPB3ESeaO62UyTvjkVM+0VB/ldMvEkq1apJRoOhHNerPW8moO8TRDKaGJFytskY8x6cFUhw1y1H/dStYbPhCUxuwybuBJbFvq/PkJRsNH3XYz"
        "GbQ1NCXnTQrod0CdL1QJehiwRdZMg8AfMe6BKoTzZ8Qky1nBcmKlURSC+QRYYuMqgX22Qpm6BUMyhloM9AEmifQUmBXqCLHg2AbmcHOfVuMq3Q"
        "5FpCwWj6+EgDiTqRD0TEorJyZN+B73xwdv7qPXUFzIAJMR8ngFXNLpUEQJBlODiJe94RNAORozVrkiCGiJgJK3NCj4TWdXbWLg9VKlYoZVIGNO"
        "gg88YOMOGAFZ6CMmENU6z2LaaLiBVlmM2g1pahFn+v0QQTVQG3jYlApUGLCOoUoWes9Q5fSxj4+yg8fjOpKB1IodJCdvn4osOByRrWw9QiU2El"
        "i5gxVVVUl00wTBuH5QQEyZMQ8MZ+vuh0e/vHaG3t0b3hENLhCIP+gqisGv/hSwcuE8Z1vK1Xn3uoKBZdj61uB0cPHcZ3ftt3YK6pvrkVTBlP/M"
        "4jVg3UPwZIMqbaAsToZwkved5LcMszbzVFrZd8cBoYXLZl/X2tQBAI6J2O1krAkdUD2Ly4iZuuvQH7jx5EiorAzUDXcq+CoOZ6an7EvGSJxgRE"
        "Iky5wbSdYrubI+WE2DQgJiQ1UExlRA1zkY2SmUuMppVsq+p9WF3d2UvaQCViYWJLg6rTdzU6dF8egKyviSxWWikB0jJ0vcG+cAiHV07aXVvIF1"
        "gWXhYe3xKtSpPjBJ4xdwk5Ca49dpXZzYggxjBk4eSRo7jNjLNsCk4T6xFCA1JCP1vgyMYxHJueqqilHV9L5Er2xqw+IKWgns4JrDPHFWnWI69E"
        "LIKizwmNWEkptW/gkHfxNFJjESlBQttsz/v0D24+dPJXiGiPKYO8pTn4A2v1ux9IGLmWU00warWy4O6H7sOv/+4OYjLPdg6hOmuw08WkqITqor"
        "sjKPtwiJE9PTEByQCo7LCuCTbEW9SjyOQoIPvHSRQxWOjOPu3LHMlynTzGIwYXu9dwUTHbCN3RWFp1uxsIBAmggA4ZDzz5KOK0Mb6hexeVKaHj"
        "LiWbllJFRQXan9+++LHdWvxdFYaIu2gSAdpnIJnoQgrt0XVvpBh1Co0q/fi5J/DEE084YMKVss0UbGVomDU0NpEmIXDQSvgs/sHlCiIne6oPrV"
        "K4VBxUW65WGWQbSDU2jiyRhlyl5BsnjyafVEOHwgOkEafP642Kd4wmjgqRyd+aYL6FzMZxKNNPtDCYDBsJge15lCBpL1rEtIDMBFkEqU+Yls/n"
        "QSSrMnDjSsu4duEiOa+OhkGLzECgmkgpjTSH7r9fLNTYdQJ1tq+Oh63qaFxNsWQpyRUblKvLRE3LLXk0y3fsXF6J/NW3oBhMkEefyopXcx2zkp"
        "2cejZwI5NkcJmbWBhTvilR+MlkrzNwgBDtUVp4hzovR1SrwQH7m1hyG/IQx7zci7f2rNbpo+pAC+swa1YHNMHwEZHhNI8wkQFrcMuWepJGugTC"
        "Um4xmkOzNAZWHFnkwanbuQyDDS6BlgZGanY0Euqvr0hDyRk/WrmGNBKEmfGIOnnFTr6NLCIjwA4/X/deBOh9ImgITqakahQ5TEOvyPZlRIzLZg"
        "v5lJEhjC5Touuo1goSljdt2armS2lojq/zUFsXAMjEZkMjRkhrH4LGTGYUb6HBTGIg8Q0xXn2cvLjFPHEwEWrZEGWO4qgJpKI+hdzs56WO3iFw"
        "VmI1vGs9Tq7ZTYuYXYoo24AQQmgribHatxTVrZoBhBcFdYzK5ePnS0Zep4GNDCjq3zrQuEOZK0AD45+WTayNAuYWLew069KosRmAVF9AmVdVev"
        "IqI5s2dtcPAS4/hzQyhmS3oAtw+NhnCpTokp3MqqNRtlwEpGqoolU7NGgWFUFSv7GxsfFD95x7fEdVf4eIdvaOW7gIVtoJcspm1xpCbbkWe3hW"
        "qtO0yriVy9/E8Th3LM3PQ83YR7uiSsaLymaYDI7L9IhYml1UXUf58sihSyYfpRlTo5QMM4YHdtIyZ78wltWngY1/PyljcGq/H9UKn5WH+cajqE"
        "lS7GkoNG24Lob49vPnt+4GcOee2ABd34MArK+tWejrM3LXA5NYvf0Lp490NFmzSKMqb3qYmHVZUB8mDVcdP6qCuHxtHRG/pKLxJNLtagTD0Eks"
        "TSTRCgQRCNFDOHTE0BkmWFVTyKKEHn/O8iEAIdTnK0MlxuPjq2u5ODTMbmFT1ULeRfS+hopibWVDGPj8CsftPdMLMG8mpqP7D9OEjCCZujTMzR"
        "sNUviSU1/u6/Fgif9C+5NAAxBUOnej5/1ywonKzXNXEGb6sjIrmxs0FoAMLh066miAvsyrcoSxTEqt+Y5POSmvccgbBlq7iBr7aTTompJb2CZB"
        "owzKCl2INhrnbWh+f3Vl+o7p/unpPbMBnjx//lxQfv/NV167c6BZU5knSJcQssO/yWjfgccWMlr9doMOfACTjtN4vvqQyNUuItfwG13fV6qJat"
        "psgDxEUrWDsdmBOiKejPMGB66q5qBMKnPLdrYsnnggZ5Sup3fszAG0ntzhlFNxIVSpY2zIMRFWHqmdrcGlWU0aJ0DQgG5rAZn1erBdTTeduO6u"
        "4+36WSKSPbMBelmZUcLDVxw4ll5461fp9qUdpHlG2lmgQQCSLVrqs03kFEXOfi1krTMfVC3VHXgAZTx7mZ1ejuRw6ovnjxQ6emmlUiFkcjVlhq"
        "NuS0hdzRtQjavVay52CVeNCt6NVG922bSwbF3J7HwE5y96t3fkjWiwiIiOPj9I3XLqzSjKldMkhClPsX1uCzLP6Lc6uv7kVeGqk1ccv4D5ZE+V"
        "gVfsC+HCYnFgtZmEb3zlq+mP7/kULl7Y8TuZMVmdImsa9lwGyDXWVobR0CW03ugyKQLlNPGg6MGIdetDnKnU5+VrRo0olOycuNLBwajTSsjtve"
        "2e1notqAx5SyjzfMrcYnC9Kiy7cG9fHWkd/XcqZBOmYmCHigmIKlqKUIGNo9EEyoT55jbS1gLcKybS6F985av1ukNXXOi/sLnYUxvg2LFjj33y"
        "nnt+ul1d5Vuuuel7/vI3v3Hll37jn7HEHj1m6Ocd2pUJODihU8wvB1WZKxUSKc5YZQG5lF6srivQOrOX/c3zu2Uwo69NmLKh3MeQxNvIZk4lEA"
        "Qb4FZv+UihQpjl5NYFc3ILF+wo1yHh1iOo6KRYdKDgjS/3DEYhpFh4V6bR+FvbOP3mjrmFLjIaRNCOIF+Y4bu++fX0wltegNT3zYwC7Z6/4y4+"
        "Pnnffa+K7eQ3c8gHf/uDvxN+433/kc7PN7FxYD+oiRD2NzCwu3WXecBaBy9glKRZicTuFYQhS3dCZjXVIB7D8G7WX2rsqkVzUwg4E4khSGBEV/"
        "xSTfqonlsdehCig4mEDnVilXA5IKk52/Yp/QkUZ7TSj5C6WasauiiDOSIvjA6vWdBvdTg43cBrXv5qff2f+wt533TtPGV9w01XX/3BPTgvQOnA"
        "44/rfNFnzqyve+U34qrjp/DeP/kgPvP5u3Fxfgl90fcWBHcULtWbId5jcVNIrq4gxXOPmKoPUZFVh+AjZ0tEoRHES8P9bcxtO+HmGJxRoMEyPL"
        "LgClyGWBHZafU6XS9DHKU6mQy5ipYEgC67xkY6R9vo5m6uqogczLhSCauTVay3Uzzz5mfja7/6lXjhzc/FikTFQnPTNLQ33cKJVB5//HOBw68g"
        "p++bSFj/2lteEp551Y10zyMP0KPnzuDMU09iZzEz08YSCXR0in0xa5t1pNplDtVwObj3cHWJJAaHYXzLUik5mgdjQpDg4+PJhzwNxNDSJxjLvg"
        "qSX7yK6mh4IqhkP+E+1kXGk8OWx9HWAZfF2wADDgBRxNAgUsCkmeDIgUM4dew4rj16hR5e2Ue5EwmRt9qm/afSrH5uNzfArjsO3P/YY8dU8Del"
        "T38992kVbZhKBM+lo1m3KLWyiirZNK3BhXtk3qTERLVkpBGrqOLvNl+HWKEUqj2744ZUNpWILs+frb6zTi/QcR1oHDQtmISjgKXXH6qTFw+uZQ"
        "qbh1zG0FXzCqmRo2w+Yfa7v2xWq16YAObolvEBDQe0TaOcVNAlaZrJ9mTS/uJKxM+fPHnyiT29AQDg9OnTJ6lZf3bqu29Okt6ac1rN0FUtRE4n"
        "eCuqE4gQiEfcPLHRbuIWPtUsZ0SW0CFRq9eJOsNDfKP4JI/x10sq9mtcMs1guIHY6Fol4sH0j4pRDVlpVieVy4iWZs0mIUQupZ36wuqStH3ITY"
        "QG9BJQiM3Y04iobKyjWYhxZxqjMIdfSc36z914cuOJ3V6rr8gGKI97H374yvXJ5Pr5vH9LSvm1olklK/uB2a8qLYh6JtqWLBsgBAbNAb1IxCsK"
        "DaS65aRYLWG5UrLKKBkzom4VugLFpYobYTBzwtBNJPOqpAOq0ji03KvgAkgEwFSJ9zPRtloisWb2M84Qqk5uBe1TIuaOoDsK2qciJLUBVuKEjG"
        "csL4Nc1TqHiJlmMYSLREQh0n8kTH4jTqPm7Yv3XnfddY9/JdboK7oB6kY4e/bKsNOdbAAkImbEtSTdD4BwiygeJcJvkOr3gOgwAx8TiT8XOb8K"
        "oMOM/t/0aGpV37gzaVM70QlxJWruw62k9PUM/JO5LLqoQRokANGdTO17EmVW4X1NiD+QstwMUnAM9+Re/35DciERv4xI3sbg3wN4B5LfDKgoE2"
        "X3BxrTtW0D0F2a6d2B9XuT6tQmW3vc0owyM7vaIy21t32oNUBM+idtG/5R13W5X8EjNx256pGv9Nr8V9kAX2a0DD9x8eJ1O1uLjWbCsz7GMzSb"
        "XaES2kWaXXzmtdc++Oijjx5pmv3NsWPrj/3/ec7HHntsTXVy5OTJgw/9f6lmPvCBD8Qbb731Oup0DQAW6Hceuu++B171qlelz587t7/tumskhL"
        "MiIrHDcaKelm2xUTdVVKi22NbJ5Kk251NpJwUiUO9f0aDx/xq2bTP6fow2Zx/kwrUnTn6BCIqnH08/nn48/Xj68fTj6cfTj6/g4/8FatZcvHLS"
        "WPEAAAAASUVORK5CYII="
    ),
    "agenda": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAABN8klEQVR42u29a7Bl13Ee9nWvtfc59zFz5wUMgMF7AAICCQoSRVmULSViZFNR4s"
        "cP0UnKTqI4ZUdO4rKrUnasOBHBssvlpGynEseuxJJjl11OOVJk2XFkW1KsV0Q9KIqkQBIEiNdggHkB87rPc87ea3XnR/dae587F+SAvCiaJVzW"
        "5eDO3PPae61e3V9/39fAu1/vfr379e7Xu1/vfr379Tvxi77eb0BVVz7zmc889Mu/9ltxa2uLmrbBmTvuxIc+9IHrjzzyyOtEpN/oF/mnfupf3v"
        "frv/WZEzdv3gTnrI8//s3pB37gj547c4b2vt7vLX69b/4//qf/8vf+q//3F36k6/PxjZMnOLZJX3rlt/iTn/7tn/+zf/JP/yVVfZWIBMA33EJQ"
        "Vf7Jn/zpB3/m537lvxWVD8fJiiz6Xj/xqd/c+sILL/5FVf3nRDT/HRkBVJV+85ln3vN3f/Tv/8P19WNP/sAf/oF4+sx9WF1bw+e/8Az+75/6J7"
        "PZ5tbf+F//1l/9EaI/LMBPfCMtAlJV+plf/LWHf+kXPvEXHn34PR994on3rNxx913Y2d3DJ37lV9Nv/dZvv3zXHad+5C99/E//NNHXLxLw1/Mq"
        "/fy/+o1ITMf/kz/xg/Gpb3mc11YmnHPH3/aB99Pv/X0fWdvt01EA+uM//tFvtM3PAOiXfvaX/qO77zz9h3//H/rw6u/64ON85vRR/qZHT/MP/a"
        "c/0D71LU+evXLjzb/wi7/6uftVlX5HLoDLly/jPU88yQ88dC+ubm6j7xdIqcN8Llg/ekRP3XnHg3/5L/9Pj3/0ox/Vb6i86qO2YHf2dlZPnNxY"
        "mUxa7PYZqe+xuz2HiOCB++8LUDry6quvhK/3Sv26fYWQtZ20mhPASgjMIFYIMmUVKPC902MbHwPwRAmr3wgr4GNPPKEANKWMto3EIYIUiE2Ltm"
        "kBYqysTJBTptlsob8TFwB94hPPrSvi9zDHdctFGFkFqc+QJGhCQ91iESdt/P3Xb8yevnz9+nuJCB/z8Pqv4Xf9+vjHP46Lb+4+NZ1Mnui6HlBF"
        "JAZEQURQACEECizrgfV7nnvu6vrXKx/7mqsABcjfOX0MAPz/ngYO/n76aQBYA/Af/uzPTX5Yu3xSspLALoxmQEkRCOCs3CZtNtZX/t3QrKiq/k"
        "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"
    ),
    "limpeza": (
        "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"
    ),
    "fotos": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAABLoklEQVR42u29abB22XUW9qy99znvdKdv6HlQqzW3rMGWsCwZYpkY2ZXYgSS0Uk"
        "AYfiShioSqkKT4kUCpm/DDBT8IhOBgwA7lYCh/NnaQMTZgWw7YAdqaWurJ/XWrx28e7n3nc87ea+XHWnufc1vdUndLFg65R+rq7q/vfYdz1t57"
        "rWc9z7OAk+vkOrlOrpPr5Dq5Tq6T6+Q6uU6uk+vkOrlOrpPr5Dq5Tq6T6+Q6uU6uk+vf2Yv+bb2xiOz9+hceu//J8+dpfmNBHTpUFTCr9rG/P8"
        "Xe3p7sjPeb3/OR954novbkUf07FAAiMvuJn/knf+TqlWv/fajq0Ww6dSE4dCkixYi2acBEEA4Xt832L3GXLk0mwO7uaZw5s8/T6ZT2br/9+Y+9"
        "696X38D3kpPH/TsgAERk92//5D/8wzeuH/65d77jHXe8//3vo7NnDggOSAnYrFdYLVa4uVpivlil+dF8sVmuuWsb6doWKSWGAzHzT23Xi593VU"
        "WTya7s7k7l9KlT6x/4no/8JhFtXuPNCUQngfFvMwB+9h9/5n1Pnn/6p3/3xz72tu/68AM+JYYQQVgACAJ5kD/2VLhjoNk2WCwWWC5WWK7WWCzX"
        "zXK17tarLbbtFl0bEVO8vI3dX+OmuwIAOzsz7Ozu8Ww6oune6S/9wHe//8lXCUh66KGHyn14+OGHXxkUchIA34yVD9Bnn7mx96u/9LP/xf1vvf"
        "9//IFPfPyUS5ESAyEEiDAECU4cWAQgBsgB4oQc4L1D9YrX7ABuWmC1WuFoMcfh4Rybzbo7WqzQbFpZrzaIsZWmbdDE7tPLxfKfj+uaRpOJTCYj"
        "2T84tfj3v+v3/uLZszR/lcBwDz300Fd9j1cJkP9PB8q3dAf4p5/53Du+/NSX/tF/8Inve9db33IHxcjwjgAQmARwArD+OwlApLu2A+CcQBhgFg"
        "0QCIIncd7Dv+JBREA2TcRyscJqs8JivcF8vpHVaiOr5RKbtsFqu0HbdNeWi9XfbZrmuvdBKg/s7u9ibzJ+5I//Z7//X9j9ebUHS+fOnaNz586V"
        "Pzh37hx/VTzo/0FE8v/rABARArD7t3/y0386ePoz/8nv//7Tk3FFMSU4EBIE5AhC9vABOBYQASSAQw4Gu6kCCNlPioAhEHtOLBDvA8gBHvq7AM"
        "D6SHjdMrabLZabNebLJa02WywXaywXK2w3W1kuV9Rst78xX80/0zQdxUA8dhXG4zF2pvs0nY4v/YE/+Im/dwAsXxkcDwHy3nPn6JxGhAXGAwI8"
        "LMPAEPmdExTfkgD41Kc+5f70n/2zd/7k3//0p9/6lns/+P3f91F0XQQcQM6BiNCAME8Jm66FI4dpXWFMDiMAAfowGQDZDRRoIJCI5hD2dVxeeS"
        "L5dgOwYCIn3jndUQZPJAHSRGDbNrRer7FYrWm5bGm1bbFYLXB4OMd6tcZisUbXtVfbpv10TN3ak5fJZMST8Zj29qb/5E88+B/+ymvsGulcCQgA"
        "OPcqO0b+Qt/awPiW7QC/df3FO3/+p//vT3/kOz/07R96/7sBjmBHgHOIRHj05hE+f+Uyll2H4ALq4FF7h0lVYxo89kYjHEyn2B2PMSNgAqC24M"
        "gPVET0wXKyL+YgAFy/ZWhAULKQAljPE5AjwI6TCkACpAMQATSbFs22RbPdYr3taLnY0HxxhMVigfl8ieVqhdV687lm23wppkjVuJYqBLhQ0+5s"
        "9uLb3/POv/H7vuPdR4Ncgeylu3PnzpGGBPDAY4/Jww8/zP9OBsBnHn30rn/961/49A/+wCc++I633A4R1hXtHW50CT//lefw2fUSYbyLEGrEtI"
        "UDI4iDA6MSwRgeE3hMKGHPO+zUNfbGI+yORtgdjbE7qTEFMC6P1+62CEiAZEcJADirCJ0IUkog3SLASeCcg0DAEgFHcESoXQCLwBEJA0gJ0nQt"
        "NU2Htu2wbpkWywaHh4dYLOe5UsFytVzEtv2N1HXbFKPUVeDxeEz1qPqZ9973jn985v7T9L577xX7qAJgbZudHiuDRPThhx+Wb3ay+a0KAP/Tv/"
        "Ir7770/JV/8Ad+8Ie+7fYzM8S2BdUe4jyeX67x6edexAujCm40QWy2qEKlmzMTBFGTQxZ4BjhFQJKe8SIIgO4WdY2xI+xUI+zVYxzMJtifTLBX"
        "ATPbMfKuQfkvFhAExJZcaB4B8gTvHKIwOEYQCEQOgMA5fQUi2+9duZESGYgxgTkhxoRtk2iz3mC1WWN+NMfNm0eYz+dYzI+eWa02z0VhxCQgIl"
        "R1fWnq6C9P9vcv3Tq7FbfeOsOtb70Vt952m+zo6y+JaG05lT7Ab/DICN+K8x/A7urq9n+YTiZvm07GAAHeeSRmwHksugarroNUI6TYwZNDihEi"
        "emOSeNuiHbokkLoGHIGFQQwIEpAYYIbrBH7LqGWD+voNjJgxkoSdqsLMe+xPapyaTnF6dxeTKmDqCCMQnNNjJCeOljTCwYHCyPIIAouAWfTnCG"
        "DWh5+EAYA8CCF4OGdgxg5AZ3ZKztJxQoyMmPht2ya9bT5fYTFf4OZygStXLrfr1fp9681m+/j1J/Hoswn+3wAhBA7OSxWqH/ubP/VT//Qf/Nwv"
        "ultvvVfGB6dw9eqqO3t2epmI0u/EAMiRGrbt+h1nz56eTGa6OZNzIBAigKMuoSPSh2zpHhEsuwfgFBsQZhARhJMleQQhB7K/IAnkHBgOjQAdBO"
        "vEYI6gyKA2wm8a4PocRFdQOcIkeOxWFfbGY+zPpjg1mWK3Iux5YApoEuqACgQGUBEBjuBZawunySVADiKiYCOAlDTxFBatbu17ODjUwWMyAvam"
        "wK2npgBu0QBhqVuW93dRsFyucHTzJhbLJY4WS9y4eRPL+fK+7c32v120V/Dii1cQIfQbdfXser3+4b/yv/3dG6dPn8G9t99383u/99su/Y7ZAU"
        "qmHZPs7e3AWUh4T5Ak6AAsRdDZzZPEALiUeoCDMJesvkRWn9cpikgAhCAQkCcwE6IIEBxEPEAEEkEiINkqDvkIWG7h5mvUuIYg+tDHBOxWAXvj"
        "CqemM+yPJzjYGWMWHMYE1ORQk4MvOweBiEp1IVbOUhLAO/gk4MQAEYQAYU1IJTG8cyVXqcihqoHp2T3cfnYPPEgI2og71qvmjsXhAjeODnE4X+"
        "Bwvnj7crF8/3a9SdeObtLLly/80g//yN/6sfe/5wPyu7/jdz23t0dX/60GwEMPPYQLFxaEBJzeP9A3TAzyDuQIWwA3u4ROc3FNvpgB8iVj0/9E"
        "GgRku4KQ/Qexo5vKz1BMEAKYCeL0R32pGwkEgSeyEhTA2ANJ0AijdYINSD8DM7Bs4Y4aBABBGCPvMa0q7I1qHExGOD2dYn8csBeACREmRBg7Qu"
        "08akcI3imu4RXc0qOCoCkHgZxHZ8HthMAxIebjRqMbTgBxDt4RDmYjnN0b4T6czbegjox72ybJ0dERPfuVr/znT51//ge/+OUn5caNwx8Xkf+V"
        "6LWD4Lc9AM6dO0ff9V0PMiPJbHen1D/CDILDOgmOmg6RHIT0BokADDvf5fhZklh0ZeXsC4oU9TsEQWx7IC3zICJgIssXbIUygyMDcCAIIjPIsn"
        "9xBLgAgocjjaCGGZ0wGmEsmHFt3YCOjuAjI4hgEghjb0dKPcLueIzd8Rj7swl2Koed4DHy+lc1AAtC+U56rJBzcMRgEVBKIHIQEGLs4IIHRNDF"
        "CEkJIEIUgnceY+9pfOYA99z+oem73/XuyS9/5tfT8y+++KfO/fyvfR7Az74Wqhl+m7N/AHD/6J9/9mNhPL1tOh3rVucckjCcAzZNh2UXkbyHQJ"
        "DEzlTHJVcX0YfOommWRQissLfC2rZ/UIGKKT9ezsCRlp6OnDadnANLpxm+I8BrDsLMoMRaaZAHOa9BBN3CXfBIFOBHNaIIojAaO07AAtkQZLmE"
        "YA4PwsR77IwC9kc1zsym2B857HlgLwTU5DCuK4yCwyhoBkRwIEklsJMALA7CDokIRB7eexA5eOhCatoWwQcsm45uOz3D7/ue73S/8M+2s2eef+"
        "7f+7XHn/tX3/PAfRe/GTsAvb4HDzz00KfoT/7JH/UP/+U/8v3L5fwvTkbjd9RVhS4lJNbaO9QVDpsGN7dbxLpGYkZMbKtb6++SD4hoZs66PZLo"
        "fwMRiKWgK6K/Uco8yzgLgkjWZ0gMiEQLUtagS9J/SXLwztkWxPYzhCSCLrE9JoCcRqBzDuwMWwgeItq6igJ0SLi5bXFhuQEuX4eLCbUTTKoaIx"
        "8wm9SYVBX2ZxNMRx6zymNWVZjWI0wqwog0L3F5SYgDGJAuQlJEFTycd2BhhECYL9Z0x5kD96EPvr/61V/7jT/27Je//EsAvuEAIAB48MEH3df6"
        "oQcffBCf+cxj9EM/9BB96EP4/ucv3/yf19v1+/b39ml/fxeBtMnngocjrQK6xAiuAktCRU63Yj3ukatcAWl9YE0iyi3kckZQOeO97Rp5XyDScg"
        "5OA0gggGhimcu13IUgorJRiiQtNUEIgCZs8HDw+iWYkaIeHcQGPokAiBCxI4UVPwijKbiGlr4CtAQcJgYnRjtvEeMaJDfhCKgdYeoDdscj7NUV"
        "9kceB7XDQR2wX+uf747G2BkHTBCQYrRyVI807xw2XYczZ05jd2/HX7t2jb6RHIAA4Kd+6qfcgw8++Hp2AQc8iGcvzb//mUt4+MLl6+9vOoG4Gi"
        "9cuA7vHLqUAO/A5HD1cI6dDaPrttjx3p5jpw8GBBGGI4Em0DQo/9i2f932M2agf/cQ8LEHm5tHbD+X/yMpPgiyQPLiwGU3ESsvB4knMZy4snto"
        "eZcMJCJwDj4X9L/rqYBECYkZSQSR9D1aIZAfwU8mCMIQZrSxQceMZUq4ergCYgeHhBqEGg7TSvskO6MR9kcB95zewbtuP4PbRgJpWiQwvNeDYb"
        "ozQx0qt1msvYjQq4FGXy8AyB68BxB+5O/8g/9027TfnVJiCiC2+oQ5N14YJOQYkPFk9p3kw7cv1hvpmo6uXLmKJ598Ct7eURwhOo8VHNowRiSC"
        "cx4iyR6qswdFg0xfjwJyliHbpjhs/BTETvJryLFmPfk+sLTIyM0iBye6vZJzWgWIWGZhPYVXsokcIeUgdK5k92yxElmhpCSMjgQtM4Qckg+IAJ"
        "IPkKqGG1WoRjXCaIRqVKOlBPEe5Gq4mUcixoYF6yS4GRlxGyHrDYIk7F66jm+/dhN/4L33Y885SGIkYkjymvsQQYj8m0oCRQ+y0Y/8nZ/8gS6m"
        "//iO22778OkzZ95RjSqE4LHdbrUeH95gQ8u62CFGFgqePHnELupNtbM0poTkPCRUgKsVh2fWPd8TLBuEK2sRVstbU4dkcCrm893yQtYVrQEVQW"
        "S7AgHkQp8LEJdmsfIOxLB/D06pnCy6lQPMnE8ZMGlAcM5PDJwieHDGGiCQBEQwOk5IAGISdAxsEmPeNDjaHuLC9Q1Woxmws4e9s2fhaoc2Jt2x"
        "umRQs6a0CB4+VIAIvHM4Wi/x+a9cwEfuvg07BzNw0t0iEKiJ0bVtV892Jv/ll3/rpedE5NFX7gJfMwB++Zc/+91PPPvEf3Owd/Ce7/zwd7znjj"
        "tOoaoq8ZX+GicuZ8QrQ8vIHMSl/LaannSJlO6HgSJO23YQ0pPMk6ICGe1hKFnE5WzPlV28FAQkBCIBiwYAka1f6isFN2jH8eCQc7aS88/R4J/z"
        "F5S+5BgAVX3mm29tfl2xOBax4CEgMpAgSMJoUsI8Mp6+3uBXv/g0zt+4gettxOnbzqIeVWBhxBTh4ZFSgrPWOTODmZGIwGEMmuxivu0A70DeI7"
        "UdJqMaXbelpm1GVag+sbu7kwD8dwCeeV0BICLVX/uRn3j36bMHP/h7P/67w523HChRi0E+30TvjmXfJRis84ZcWYlth2JZs9PgIVIwSJwmV+Vm"
        "Gxssx30u6gQ5KbTM3fnCDci5G5UOjeEABqj4nFRSxhDss6GA/vbY+7yh7yYaO00MWCr/bgtAHOAp41IF9xcAlRFZ2If+zxkg60idAXDPwQ7ee9"
        "cefvxXvoBHL97E8rrH/u23IXIqSaomtgDn93T6eolbgIC96VTzGIbuYERYbbbYbjvsTkcEh/tvLjF7lYTt1a8f/Ymf/l1Uu//6w7/rg/7OWw6I"
        "mYlTsnJKcfkB86lk7Mra0dXAnJBSLMCFrn6xpEr0fGaBA4NFfxZd0tVoGbIIIEmUImiHgYhAonbpJLHyCTNWkGDQMYNFV4oTy/5FIEn/Yj7+l0"
        "Tu30c0nxGI3lRL0MToSFT+ngM+QTiBmRFjQooJKSUk+/4pMrouoms6pJhAksCbFmnbwW87TNoOd48r/PFPfAj370/QHB6iXTeofKULhXWhSdKm"
        "l2gkgJnhQagJ2J+OkRq26BJ4DzRNg81mw9PZZCXgH3cJL76uAHjhBZksV4v33XPv3ffde989FDlpQ8X4WUJa9+pWz8h8HOTV5QiOgOC1K+Z9QK"
        "gDvKOCyoWqKjfTS0Agj+CDEkSQtHYnew9H5bW9V9CGgocLHhQIzmmDhhwQghJIyRG8JwSfPwshOILzVEpFL7rZO0cIzsE5RRH1Mzl40RwkN5u8"
        "5SSO9C+hjBwCyZFu0ZUHewfxTilu3gPBoaoCqlEFX+n7ZLqbdwpKYdvi7uDwPe+5HxOJaJcLSBsRyIMlGvqp2xxbb8QzI242mAaPKu+2ThFVOG"
        "CxWKPpWre7tz8j4JObtLzzdSWBTz37yLeNRuM/c8upg/EUoCYlGlUBDEK0wmkrgoa57KfOULxhzm3FgWLbtoJhjQ8x6JUKzUvKVq5/8oodJpfY"
        "NGBP5fIMCh27Y1iVfBVVl8rfqf93O6NLQQDRhz74fSr1vR5tw3Yxl38WEDTRS4OVJaWE7PmNHoLJuMaUAWn17PaiRJYP3Hc7Pv1vHsNRu0WFA6"
        "xj1MB3ijQme1NxuguPyWNSKYrYrToET/Be332z3SAlxu7uzHtPd0uznbyuADhqtjXIndnf2yW9uYTEgo6ADsCL2y0eP5rjUrMGvNcsNSM0TjMk"
        "YdJNVACI17o932076/ONLQmiYBAIZEeNgjMRgpRKcqBHEPUlIKdkpVjJ6xWWLfkA9bgBEThpQqWway5i9X+OSJFI6asLNt1CgrZ3o9jqFwJzAj"
        "uA4UpinAZwSf6MmXziY4O3nzmN733b7bgtEFJM8AYm7Y+AW6cV5usNUhfhvFYaKR+75OHIoxBqu4SdeorKAU4SPI0gMSEFYLmcw3vCbDrrAtMX"
        "Y5Kj1xUAq9WhIs6+spqWevKGI/zmSy/i6W2DbjYFJ9FtkzOzF1bu9Q+VnLeWrdj5xYDBrES6HWYsAYNVrcGgDzUlBXhZ2I4Yp+mEBQIB2tyh/n"
        "0kd9yIdI+yc1sDy3gJ+eFYcCTpU3iyTG6Y5PabkCDazzFnQEiBn1ItGPCUWCnvHk7b0Mnhxgsv4237E9x7x2kwdwW7qAHsVwE7VYIDkMghJgtK"
        "aELIwnB6o1GBsTMewecOpzWHYoxYrtYAwKM6LCZ7O391/4f/4jOvKwBi1JIqBJ9RcO1KiRLWboqgHY0R67HCj9ZfN46V8mKEtKtmm6k4W+mctJ"
        "+TU3IDMO3O2Vlf6i6tha0sFBb9fRWMKBkDzggiPQ4hoskQlc3cNnTbEZx2WfWzWXexZxmTwcVU6j22oBQh+33b5ZzFm31LKq8nAOm9IyY4C9po"
        "i8VVNdh7+FEFn7kDniCUUAlhv64x2zTYcAKSs/fLrW+9b8KEwAzXtTg9G+vRYj0P5x02bYv1ai3T8RiT8VicyJZehXAaXh0fDmgDIXEa3FSt0V"
        "sIkrc+NonV29ZCzdu7022ytFdZDz9nCGBu2DhvnTqF2WzFk+UP0n9pUj6gooDeVpWxfzjBwTL5AXDD4pVP6Kz6F9ayKWWekQMGegJiBiOUz0AG"
        "D7OIBoUIWJJVPH3PgAttjXW3KtyEvNOUr6GEU/LoYsRy0+LKfIPm9C4q5+AtsDwRxt6hFkbDCoM7AEJuUGLa4hDBCIzTs6mVuQRJEW48xupwg/"
        "V6g/29PYxHIyBGfg3c/quvyXgCQNClTn8gCax1XhozXexAJEiSMh+uZFkEzQUESVcj6SNnYggJWDdPcNJSDRy18YJoq5lLwJWVKxmXJ6117aG5"
        "jOUTIcB6/tGSThaQlYVIAo4KJgkpVi4giDgkJiRxSLbyBUACI9lOwZmwAWdohRLRlf7lLM9xBj07ON3i4OA147fPFYTgmVD5EZIIjtYbRKtyvC"
        "gJ1UNQQdlKjvuuhBOx3URhSO2IMsbCOJiOIREFGXMErFZrrDZr7O7M4IQkxvj6m0EdopIhsyyLCJUjtHZznPN6ZqYEZzj5sUxbpNw0625n5MTO"
        "YUWzHBmQI3YT85bNhqo5I3NkrF8YJPq7JKokyk0YC7FCIyMo7s5l23RlVVLOHQbAT7/do+cRiOU3Qob8ybEvmlc/29FA3COZpTUt9rmhZXHbdv"
        "AUAHIY12M7AmzXkb5GcUT2DKQcvyj5iqGiiTFyhJ1Auhic7XgEbNYbiW0rs9msJU9/v47umdffDYy5765dq9KbV148hPMt8sfKJSnNE/SNHGGQ"
        "KJauiIz0hRhb8iZ9j5/L6te754jKEYFBi1gwkImVJI36QKEMNUtp/ojBxRyzDmBANyrwtCaeAUo+JQgcq2CnkFLFIYpK2iAEYVfgbzaKNywXEc"
        "71O6NLHUZVpUl1Mqxh0NFA5j9AEMjBwylA5TSQ9XtTH1ks2K08dkeAj2TByEgMrFYbcEqyO9vpxpPJL+7sj984HyBD7nCCTlTGTQZJ5tUxyPdN"
        "pzeo6yWfxwnkqD8qJAtCY9k2BT2xs39RshzCHr6BL/CuX8GDRcmS1UC6XYrpC5kUTSMh3SUGCR3Kd9FOGpEHg9GkCB8qSBfhkYDtGiPewjmHjk"
        "ZgV0N81bOSnQOnaMeUoXbelcAWFiOfaZfSW1Wi0Ihlk5Z7VOS0snEWUEUPSXbWO/28MWF/VmHqAW5s1yCtbparFUQYu3tTjEYj98b5AM5YLlYG"
        "5vwuwyFE3IMwlgi6nCwOMHcaZObOOVXhwBWxZ/4fyjZv2TUpw0ViXxFoiWbvW/ADGoA+A1xAuGTrnnVbznkFWRdPG348SHJdWV2jQJDNIcbNEg"
        "e+wZ7rMKYGwTmsUsDN1mERdrD1u2gxQ0caWmSJceYSsuRGEcF5hxQTQrBuJWHY6+xvvXiFegdHEw2ANbAxn9uIvckMVVlTmke0nWC93KIONUbV"
        "6GtK11+7GQQxzb7W6I6GnT4qHTNkhC+zdHMWPMABYDccKZWySf84GKgjpbN27JNGMgq51+5wWUmZCKq/kTKqSM4aNDSo65SkwdKjjX2Mi4I3rN"
        "05EoLXThVovcBd25fwwGiO+0crnKkbjFwCpw4RNQ7TFOeXHl9anMLL4/vQVftg0sqDxIFCZhaL5QYKEmk+4UzHwuV+9plALiIIEnGsRC2kWGMb"
        "BWGc2t2BN4QxB0azabCYLzDbmWE0qRGb+MZp4UO4tK+tB3Aq9STMXk9FBdXriRpDMofLVX+pZ/O3k0GPlog0Y89M4CSmBMo1du7BF+BAS7HUv7"
        "a+tCZoPcAkJdnMIo5h5cJCII6Ydgvc1l7ER/cW+Lb6Gs7GK5i2cyBGNbFwFbZ+B7dOD3AwrfD/rC7hK+sOzc7tiIZLxKTB6OFLUkzOmSDAjsAh"
        "S1kG9xJ91cPcg2TOKbrqnAexwFHCqZ2Z3jPWCst5QtOo/8HObAfj4IDYvPEAyFp91eZLHwg50kh6Nw9j2uYbb8t60C/veXuSO1vWoctbbqkZhM"
        "oWD9HkhzmVmybl3NcHVurw1AcaDKZVkFCPEjZ4Nwez5Mw+nz6iWINLCbd1l/Gx0SV8x3iOU+1F0HauRyIBjiokiQjdEW6tGZUnuLBAalo80+yD"
        "6ilAUtBQEQJ5b5n7QMMgKkLNwhaC65NSO/K4i3AUdHO1srK0qSUhELA7rUGsUCaBEJx2AbfbFrecPQPnPRo0b04YQoPOCw06MSROk6lSn1tlQH"
        "ZsDAggmf4lYgJMgql/YEllpti8YtdgKqQPOCqdwfwZePjex/oJUsrNnBDmgEsi8EYVw9B0wlat54RRexP3+SO8b3qIvfVF1LxE8IDzQdu7zCAm"
        "VF7g2yPsYoP3T+/CZZzCi8trSDiL6Edg1qOLDfpm1uwlE1YFQExJ812yEpAG+YztGppZ9OVxSklh0a6DJ8HeZFKOOggjCTCfr9C2HXZmMwTniN"
        "qWvkaq9xpXBmlecTDTkAJE1oqFevr0JElXyJGid16jtJAaqKwoDDpt+sBcqavL75sGMLGWYokFSXvSgyYSrFrIUjL0+UU+30VZulm/x1mOJro7"
        "VO0Kp+J1vH1ni1twE6O0BVEFQkBsNcMPIQCuBqECuYCJROylQ9wzWuNOdwjfLq3PoDtKSn1/IaueWAQpxWNyNxnch0xqGdLcAdU4eufgGHDCmI"
        "aAnVEARQFYBSScBKv1Gm1KGE3G4r37UtvK5TccAM4R+uYavYYfUs/Vy4JP56ggeSg32XYG7r+gJEKKjJQEnHS7L3nkIJMvrD1LmNhAJBEBp1T+"
        "PL92ZuLCYNmy5WZ2sAFJbDBt3gqIPGpucIdvcWvVIXRr1IZgJmZQcIgxgg0fyWqegATXrXBr3eHWsEHNrbaEmUqil/MVSShHmMulb97NkjKf8z"
        "1LKelCsXI238OsOvScsDsawXuAjYCi7GfCZtsIhHk2GcXpbPK3fuzH/ubn3vARwMwFl1cCpYcfPJiSeNlddKWBo2cZDzpiyNw+O3cpB8KAVJfA"
        "YFEWr4o787ZGxfpFQIgspcOHYYtXemgXzm661pMlyexvIkDwEE7FpkYoIcQWB1WDHXDGEhXw8g6SlccCEKeiIRAheDAmiJjyFhW3uuVDCYFVCO"
        "CYBkgeIZIoK4CVO9CLWTJJvU/8yEA4EQdPjNh1CN6Dug4H0z2E3IATVSh3KWG1WGA6GmEyrhGcax5++GG2m/Y6WcGhV+ByqfBUWSuvkH6RHO95"
        "l68iGe7N5xeOt3sVUy7/zoNzD7mzJVqoFX2fZFw+M4GpIHilmURZCkZG5TLuXm4oAQY8Gc6RQZskKgP3VDANGMPZBw9Or0D0RrU2loThAoyoCR"
        "WKMMOHGgRGjKxgjusBNLByALrE6BioXpFjibFfJAoSWTARF6yCtDTC3mxqCK3qBJ132G4bzBdzTKcjjOoJWsuu5DUEHa8JBZPzRsm2iBTWMqmg"
        "kD0GK4OzK3fAyIJAMn02r0LYFwKANABuiIrsS/vryhXM78FEBrRYZy5Z8pbZuSUp1FSLC5Ogf039WVcQxly9sHEZEnk0qNEigMljFOoixnTOIV"
        "lA13WFlJIicyEgwqNBQOMnEFeDzUMmsSh50/VCFBZRcQiAJBqIHSc4s3cQrwsniTbatIxVbUCyXoMIIG2D07s74GTOeqJ50Wa7xXy+wGy6i6ry"
        "aDebr6fiefWwyGeqs53LOY9QqN3OtnPz88Og/mdXEi9d/X3nTEwKJoYh6FGiSR/EmaInGy6oUphhNyPpik/ct351A9AKhC25jElvsBJkpWclIX"
        "fuyLZxqzxYiRROCI3UuMFjrGgMdgGNPXiy4857D04RgVS8KSJICUiuxs04wrW0g62b6HdiLUMjayNKTG3efweyTqMKXplsh+NBsgiPyKoAZiZE"
        "tu+aIrwk7FsXUPEMzRrX2xZN02C2N4N3xF37ZgIA1ryzf/amXe/LQMPRsyTLQBZObMhgbtxkEaeebUJi560BOy5Xf864/8bqzcmjMQN5AOyJOI"
        "A8xJmhi2Skr5DFLelixKSvp5SwYA2sTCw5zt8WYXA1w6V2gpebGpv6AKmaoE0J3gc46gmkkVv4oLcuhgna6jQubMZ4uZmgcTsQ8vo5IUrPMsKK"
        "SK82EEYJVA1WKkmvpFzV2PGXwSD72Rgjag/szWptySct/7zXJlDTNtiZTRGqqhOlKb6xAIixM2nUsHcjfU2NwZZvZRWS3ViXCnM4CWtfPUXrpt"
        "n5nMjUO2RfkpGMBp6VFYm1H5+SriQhp0mdOI2I6JTebaucCyXdWTloKx4eyZJPDGhiqej4qDCBUhjj0O/hy4djPIs7sZncorx8jkWQ4byHuKCc"
        "P++wrE7hye5WPLXcxZx2EX3dC1vhNHBs5VN5P8uJLAnmFJVXyGyVgxQNgNLUpMjTxekOOx1V2K2zBZ4UGfl8PgeL8Gw6lVE9/j/Xi/bXv5aZ1G"
        "swgioTQApSRnmF+3Ah7s/3vk4oLeMBg99auT26KCz9TTcVT2l8iMKbzglGpF+cvJE1EinLR4agCXpJGQwHsOOImXugx+hZSMZcGkIbmaPAAiYP"
        "qffx0maDf3k1wt9yB94yFozjApQahFBhGxPIB0Ry6OpdvJhux29cn+Ir3S7SZB+MAEqEJMl6GJrxpIz7s9hKZ0RmsACdEBAFPlAhlIro1t8lBk"
        "ksR2xCgpOIifcYByB1LSrvlU7fAet1I5WvMB2PMJ5OHn3Pe95y4bWEoV9HGaSPsPjtkSvNCudIM2dJpUIg5EpjcHY4JZM6gfEILHMfvkcu95Dg"
        "XQdubmI1v4KUWmXXjCYYz04h+H20qUKSqvj9DFnBPfGTyirP5wpZHsEQeLN6o4hjzSEpfL6AxegWfGklmF+4hm8//Ra8d2eLg3QdVbdFogSupz"
        "iqTuPxxRifuzbBM3wWy+kZTeqYCx8iMRfcIS8YGVDmWSIiA5W1oKNVcyKCLkV0HAE3AkMQEyP4AO89mlWDU2dnqI1i30VGPWLEGHF0dITJeIzJ"
        "aIzUbN2bNokiktKaZ1H2Tu4JOBmyfujY6iulDin/TlFeRoxGIsmRnFJB+giMcYi4duUruHbhtwBewVFCFxNAFcJoH9Pd27B7+l7Q6BRS8iAJup"
        "WniNGoQttFIAm8r2z1H4eIyShdfdVhlaj0vCUQ0EZBclPE3XvxYjPD4tolvHCUcN/kDM5MtSy9fpTw/CrgmXYHV/1tOKxOo5WgiaKBMXnFF8Gs"
        "KXqIer4E50BgsQrDwxqIiKI08yip3OPEDOoiOEbsTMdwMmAtgdC2HRbzFUI1gg7g6L4xl7C8wztyhSKd5y6oP4+aJAxp14W5eky163uswFn2Sy"
        "odC5RQ+4ibF5/CjYtPoHIRQlGVuz6icgmpa3Hz4kWsFpdx670fgKvOgiVo/9tX6DqBd5V+Ycsp9OzWm5O5hQqwZPzI2Mq9lFO9vjwhRT2a2O9h"
        "4T0uxTP4/KIDX1/BkUN0NRqp0VZTpDAFS1UAEz3RYtnpNM+hskAUJLLFY26lYhoGzi4TSYrriRgHglxQZSkRKAlO7+5aJWb8COex3W4wXyxw69"
        "lTmMwmiDHSN9kmjo7x44suX/qzN4MuYhQm9c9TJK1AtWxy6tRhNAFuXDqPqxefwKTaQiSqECV1GAWPrt2CAMxGAcvlBVx50eO2u94PVwUw14i2"
        "lNkJQhiha1s4Zz4/GadwbCWgDP6iYyQSBzKJN+CDR2KHNnn46gAbcogxoRoTYuogHAoLmlNPGE2s5z25oGBKGnASkbkLxqJmQ1Rl0PMoWMlAI2"
        "H09mKFlxK8ME7v7iAgl5jaV1hvt2i6Dvv7BzSqR8/EZv7SNykABoyb4QQIcb29au7zW2In0CPDsZoolQAy8UbwDsE5XL9yHtcvPYZRaFRkady7"
        "QEo8dYHsCBJMJw6rxXO4ebHC2TvHEOxBuLKAU3Gnq6pyDpdVyFpnS+Fo50Qyl5uu8AcJgq5LIBdA3oNjVLWQ92i7zuRsAnRmx0LO8P7UU+GZIM"
        "kbrb7v8jNTcRrJ5V3ZWJ2DEMMKGEVdWUqDTMkqilrWBMzGNcDRtPVaGi+XC3QxyWhaYzwe/f1f/tW/9UtfKwH82t3AV5IDaci9y/1rVwAZ2Nkn"
        "A5qo1vOuHCXKXBFtvcoW29UFXLv4BKrQgNCCOdr3cYic0MVoxooOXRuBGDGtCcvDF3Dj0hPwbg3vuXD7ujarhXssnVl5dZKs+TMErjIAZcAMiT"
        "p5uswsEoGQ0ja7NkLEgZNDEgJnNjRp29eZm2lSSy8QBMG6adoQ00aZK+yfYYvbqGTkLEdQlm9RGLF5FREhdQ1moxFm4wCkqECWCyACjuZzCd5j"
        "OppAkjSf/OTD7dez9PnavQDqbdgxSKaGMvAeE/ClHi/aPXjt5YsKOJS0wPDSoV1fxZWXvoDarZDiVhW94tEZ1byqK3RdBIs3GVhTeguetpgfPg"
        "0JFXbOvAfO7aDtgCqMkLpogZlr7v5GZkILs1UlFhF9pm7cB6cIggI4ZvToFLViE454l9u9XLwItMtZQAAM9EV94idsUOuQDcSG54eSRBNINQ2k"
        "SGWUpMcJR0ynY4zHTmejWDC3MWG+WGJcjzAdTyi41+cq7l6TFi59pgqoFq/0qA2UYGIkyl26VAihYEEwyriYEzcJ0HEEcwOXbuLmld9C7I4Aai"
        "Bg3S4JirARIcZUvHq6roWvTDrOCaORh0eD6xefQnP0LCQtkNUACi1LaUsJDShsZBCs9ExjLlCjbdUuICVGF5Wx7FwuD/V/Hk6Phc7ar8kgXHtv"
        "sp4FRLWKZF4HMMFL7oAKv6KlnhVUpQ1uIpUMIuXyOjbYn9UIJd9SfCWmhOV8gXpUYzwZYdNs8aYDoAoDqtSAoFDcWdFr+hR/50EnT4+BaJ05Va"
        "RoY4fAcG6DqxefwHrxEupKz84QdKdIlPSsRrIunb63kjBEhcGO0HUtKgdM/BZXX/oitkcXMAod2nZT+AlscrTSCAJBJJSCUM9glxEMaxaKqm59"
        "hSqMLZgV3nbmCS8Q1FVlEnd1PUcxzUAxz+Ck/AfdWaRQwjI0ne2QMuRbEmk5Litng3mjIa0SW5zdn8KJkmCT5QApMuaLFepxjel0bOqAN7sDFJ"
        "IElWyfB559IMkaBjNtoiLNFgNcEtgcLKCr23WowxzXLj2J1eJljCdqLuGMO4/cpROU3rZkgwjq2UUCtXFVpliE4y2uX3wc2/nzqHyLFFukjuGd"
        "B3cMSYCjgBgFKfKxaoYxaKSUhopu/W1UWVy2h0nC4KhZf+WcaQmtBEvZhYTL50wD+XpWC2Xm1NBXh6g3oCBzFncG8BTivXWSSBI8R+xPx6iCvr"
        "YnB08e222HTbPFdDKhejRKqYv8jR0B3Nut5p59+dxMJaHKSp5MDJGBIVNmFhE6eGxx/fJvYXH4LEZjgVPxnjVZ+hvhiokPFaUw2wqRUmoC0STm"
        "VU1Adx2XX/gC2vUVBNeBJIKT8v5T7OlhbB08TqnvRg58CWBZPMwapvaCQB0COlQuoXJKuuy2bZkqAgi8D7rSX8GOGgIqkp3NMnE22+RItobtIe"
        "2i9JWeFEJ6lsClFmf2JqqWFqAKuhhW6zW6tpO9vR2q6voX5svNL+hgia89UOK1k0DqI0RFDjwgBKK4dIqxW6UwdHugnZOAqcWs7nDpwpNY3Hge"
        "4xCNW5B6Xp7dkEIAyzEA188MsKaKVdNqkgAgcYdQecTuCJee+xzuvu/DGE3vxHy9QT2awBGh2TbwIZixgmbTyKNhCgfBGMSNdtpGFXDtwjM4un"
        "EZ22aN6WwPt9/5NlSTA2yFQFTBE6PtOgRf6yHHqQRoORaEilmkNs5sklGWsJvdHFmyrMCQ5gwuD8QgVRULA4EY+7WHS2IGFirgXy6XIAj2dmeo"
        "fHji29553+Mi4ohEvlYh8Bri0ONJYM/ylcHGwYVVoxZmoVDJMhTrXELwEdeuPI3V4QsIbo3KA000N+zinWLTP2igfTM42pErsHGODkX/UmHsBA"
        "94F4F4A1cuPIaDOwNG1RkwGG0UuIpK8tpz8FFmBSkQ5CAxovJATS1efPpxXL3wLAgtAjGuHV7A8vAa7n3b+7B3cA/mm60OgPAVtl3bq4PNoKpv"
        "UpkRxnDnlwE4RL3lfbAjz4t5juYdKglcCIhdh7OjEXbHrshamRkj5zBfLOAdYWc6zooa93rsnV/zCMiLMesCIOi1+0imvFU42Jktao5G/fkOwW"
        "0wv34eN689A5Ej+AA0bQsvQIXeE1idwsz0QbQchJOComVNYAIhEaFLEaHyytOHAxsl3YeEzeoCblz4Ely6Ade1SF2nSZK1nPNy7NlFRrwEUNeE"
        "mrZ4/unP4+Vnv4CR2yK4Fo4Y4yCIyyt49sv/GjcuP43dGSAc0XURoQpwJJDUmcbRXhfOevt2HAqKRrE4m5KJWZ3AOSnQsPoJEbwIgtnYSJdwan"
        "eKaR3g7He98+DEmM/nqEY1jep63rXp+qc+9anXNdHUvfbzlyFDfFD3w+bmcE8eHa4sAsglVKHF4ubzOLr6NIQPEbyg67p+CIRIX1/nUtO5Aj6I"
        "0KviUWI9+RgjhAWVDz38LBGV77CZv4QbF5+ET3NMKmC73agk0+YMDS1hxAK89gKkJZ596nO48NwT2Jt5CDfougaJtQFTgUFxhfOPP4ILzz2BaU"
        "3wSNhu1v00ELs35e90fOfJABMNei3eZTcycxvPsw2J4QnqbkZ6LOzNJhh7r5NURa1n2rbFYr6SyXhKVah+wcXJTwAPva5xtu61zgVvD6oDdKzr"
        "wAHzuDPooAdgOr0KHdZHL+LmpafA8QZq0rMskDe6F+noFiN7FL1AlLJyFFhyyp9jc55kZccKE5wLNh8oHaNtOTAmNWN183ncvPo4ON5E8EFp1k"
        "mbKpl04ciBY0LtCZSWeO6pz+P6pfPYnRmly9Q4Ei1vcIB3CTVtcOHpL+Dai09h7JOJaDX4O2Ykg4d7pK83lRwGvx+4qhLpzzun1nE6K9nDkxpj"
        "e09gaXB2bwe7VQ1KyQZbOLQpYrlcYmdnB/t7O4c/93M/ev297z1H38DMoFDoyqWdmRVCAKL1sZP56RaDJ04IrkWzvozrl54CxyPUoe/bZ/HDsD"
        "eQewz5gCz0aOPuA2Q2rsedwYet1uz1U1a2NBgFYHH4LBgee7c/gI5HSKgRnA6m8D6ga1rsTkeQ7gjPPP6bOLryAiY11IBSBvhHFqSkhKoKcBxR"
        "ieDlZx+FiGD/9rdj2UR04lHZTATnHbqoPn/IJg8G8gSyFe7UHyAYLOwV0ocnUtsYrx4Caq/DqEVwMBsrNzNJMa9utlu0XYfJZIS6dnjnhXfK1f"
        "/q498YEGTm1xiSbzJvLwsV2BIeEkHXNqhDQre+hIvPfxHUHaIKRhXJdCdkFa6UEkcBFYcEQTTiRhw4fxHLgDfQk09zwaQkSe7LVvMECp7hZInV"
        "4TM4uvQ4AlYA+mSSY8TOZIR2fRXnH3sER5fPY1YliD384maWVI0LSaiCR+w6o3oluO4QL53/PA4vnsfBtNIdMDIq79F0jQ7GElbbmxRBwvBOX8"
        "+Lg+eBOQTbgEszfPTmyuKE4URQiWAE4Oz+HoJXMag3hHa1WaNrG+zMZvChxmfwGTyIb2hqWLRSvKeBh4H/ra76VIKAJGFaJWwXF3DppS+D0hJV"
        "BVvFPaEhJ3tito6SRaHCxYnLkCCd0nlM1m2m0bGXVKeUCphiSizVG3qgTR3G4wpNu8bq8Bk4F7Bz+u0aLIkwHY/Am+t49vF/g+W1lzEbe8QUi9"
        "Q9m0er1ay+Z9t1asWWBF3XYjSqwO0Sl555FM4F7N5yH5abiCgBJAo+BcM3uIBEgHgpo/GoPwOsG6l8ArUZVyg5kANih7ETnN6tUJGgAcO5Cp48"
        "lss1BAnT6bQc1/iGx8a9sqNmI7z5WBLIYE4YVwnN+gIuvfglBMzhK6CNaeCA0WfBbLKpDI5wac+6XhZdWLP9VI9eK5C3ot421ZO3stObRYqAvE"
        "cXE6q6ArVrLG+qRc7e6bdid+c0tkdX8Mxjj2BzdAG7I+UPSOIyVUyNmBhOUi9qMfuYFBOCD4gpYRwC2m6BC+cfxZ0gjPfvxiY6BB/AKSENnD+y"
        "6V3ukWRPX8cE8U4rieIppE1qMnwCcY29cYWdcQWHBE/apwABy8UcoQqYTEfCXZSPfzMCQAZj12lg8Q5v7l4sEIkYVwnrxcu4cfkJCC/gPKOLnW"
        "X1VLT4+axPRmIoXkCCMt27+A8wHRsAkcx3xw3OI7EsxXuvdbIlggrpqkdxMqp6CATIFvObTyM4QVrfwFceewybw2vYn9Vom7X5HcE6A64kbpKk"
        "T+ZEv7tzCm8TGJEY3ge0zSEuPvMo7n1XhWp0Bk0XEOoJuphRw6yTyG4qBgANnFRgzineZy8ynSDmBIixxZmzO9iZjNW7yJxXhQVHR0eYTsa0uz"
        "ND6jp83OYNv56xsq8aAG3rHA8UXGKtheT7HUBShGPCZnMFV19+CsQ3UQdRHl/2FMhNGdvZo/SO/DA8PQMxyRA5B2/bPoqeMPsHqwM5mfpH7eKV"
        "l5AK+ATT2qeUSls4kQJFNXdY3/wKXrhyhDjfYKcaIzabMoJGHTaT7URmuoherJHbxXAa1LmlnBAxrmo02xu4+NyXcetbHkA1OYums1lFlvdoPz"
        "kC7IuxZIaonZlsFwmLI5AzASoR2naLU3tnMR3XgGx6VZP6Acl0PKbJaPT51PH/BUAewptsB4sI1ZMQ1IlE92dJPdGDAXSxQag7rFYv4/JLj0Pi"
        "IbwXi8zeeCElLg4XzHl6gk5NkGiGCTZjhQwQyjYqlKS4fMJ49MkUR8wCsNqmJtPYZx0CU09KLYmjnTXeOQAbzCaCqhZ0caMUtJggKSHFTkvRlB"
        "+UJZfmN+RJVy8zw4UAIg+iYHyFhNHEo1ldxY2LT4O6BWpnu0TXqU2cATfkyEbQwUbPDhzQBt4HuVdJBjKd3plgVBnZ1ju4ymHbtFgulxhPRhiN"
        "xk/+8j/9R7927hzwegPgq3aAy0d46+7u7E8lSTvm6I/Igioo8VBEcfLVzYu4MX8JaXsN40rbnOrKKccsYrI2sDRbkiU6ufFB5hdQSBllNESRdA"
        "0dt3uyau8znCHR3u/lmB94YS2zna3jsYffn+Dw2hyxiajrkXb6bGahsNm5HDO94vLQyASayTwECaTSLk6oAmF1dBnsx7j93gfgw0yrEkfFEccH"
        "pyWgV3GqIyWYkLmokuUhwhHkdJbyKABn9qflqPCOwJKw3qyR2oTZeIyq9vSud72LPvrR158DfNUOQNzukvMPSOKqmLw4lTFBBAEdmuVlXH/pSa"
        "T1dVROSgIlUR1FWVQbr0ox3aYSxASeCpYoO8Cbjl5TIzgHJl9UO9kChjMKaTSp3LzRB+MLeKS99tyYMgNHG1yhncCEGFsVnkwqTHfHoEDoWuUj"
        "OgtwDVTbicQbCOSK1WwuRTNJJnctddwrwVdAs7yEGy89iSBr1IGN9MLGLNKHCxuemQdp8jEFNUGc0sS7rkPtPM7OKlSDyaceAevlGjEl7O7sID"
        "iHpmneUBnwVQFw66n6fLNt/xJ5P4eYGx/lCZwMhw7XLzyPuD7EOKhiKDtpJmsEcbE30bqf5bjtiU7n1C+R8pdlAiezQcl/Lj3eUCDnTJmiPOXT"
        "ApBpMFYOxbMwmUhEsYhk0HZC026xszfF7sEUrXRWrkqxjStzCItBC46Vn/l9vFP/ADIhrA8BIXjUjrFdXsa1i+eBbgFPEY7UhNZTnjFo99ahSO"
        "+HniHOqOQxReyMa+xNAyrfM6urymF+eAQRwcH+PhwY970xmver7ABEq8Xh4dNEFM3JSvK4dklA2zXYtiuEQEgxFj4dip5NjqlyCabBtxWdTOeX"
        "VxSB8pyXY6aPkKS8QvPYY7OC06rC2YqXYguDQZctigaQYxOumjaBRKdzxC7CBSBJB6oJB6f3ABK03dro60bqGDxoSdrv906ZwDnY4kAvqeQgQR"
        "cbUEWgWrCZX8KNK89BuiW8Y9MBMoKvCiWNO4DSQC0lrB15YoTKI6WIs6cPcGb3ALFTS1jvPcDAzfkcdV3TZDLaCNPF544hpG8SCUzaNSEWQXY2"
        "46RGCRI7HYRk0Gg2RsiiEJhPjfLl82phk3fLYOqVFMeQTODEgENPVttnZy9H+gCHFYIUPMKhn2HIJqpQwofwgKolSuL03kNEhzSCGNOdMWZ7E4"
        "AYyUAYMRYu0fB9jvsowkbToIyscSZK0XY5S0TwLTaLy5hffwmU1vDB0MFEcN4XEk3vFZhnLWnATYIDxQZn9yY4mNWaQGd5PQNH8yWmkymm48kj"
        "HfNfv3r1491goMmbpYR1EMSSlcKkywKlIKcEjUQKqgA2EiOzOnKTKXiVjUNGxCRtjSYUpQyLM508aQ5h+MIrjxHOMnG7W8Jq3Z7dITgma/P2uE"
        "Mmoua5RMQ6jzrTtrgzAEkYkRtMditM9sZwjnTwIpkVrqg3IAU6pm5yNKCyMcH5oEYPXmcLxa5DMIu72iWsF5dxeONFxG4BeME2tQp02YANpZqj"
        "//7MCN4B7RanRgH3334WNRkTU7SaSCxYr1YIPsx3d6aPpPM3LgHn8DoX/+sTh7LdZ0W+YqGFEzl0nYpDnccgKaNioCSOCo9AHT7NLDI7ZbB20r"
        "Lvfs8+p4EsSnpjR85eOMbUZcvAs0Ox9JhDrjSKUthQQ2fTNEKodAtPuv8mMMbTEQgOm1ULTipeybJyb/+cW9ZM+fzWoIucEGxFZxl5TJpYJtmC"
        "JGF+4yUAhFE1QvCCxBFtpzbySMlMudSMKkjETg1MkXDnXbfggftuhXSd5TuCalxhvtygbVvM9vYun93f/Zc/++wvxgcffJC/Hg3sdVDCKrVxHS"
        "p5WYkJLIR4bDqHuYJI35/Oli6IYgMirAeQa/3BU9IxajaD0Ewie7aQAUkmsZaB0zhZhSADRZLwcblXsZ5P+YxWB1JHOohRICDvit2NEGO0WwOO"
        "sLq5BjMhhFot3TipzFwEhAi4ytxFYSCS62caZFWyjSbRUTodSBjL6y9oo8dPINIVYWqbWpuwBrRtgjQrvO/uA9x/37042KmxO3bo2kaDzDgUy+"
        "UC7XaLM2+9d79J6Z13f9fdv2Qzq9I3FAAh5jn2w8xUdfYwrwDOnECmcsOlkEeVp+7MVAlQNzGXJ25LP+mzGIhxP1X02NyghAHJsnesYBlO+e5N"
        "mHKJRDmLL1o7KrnAcaPJ7HBmuw5HTGdjIAHLozWCOLVmNfuarIWkgQOaJrr9UGrqJ7zozhPVADs4gqQtFtdfAKRCfMctIFLHD2Ujq8jEB4eu2W"
        "JWAXednWF9NAdQA2Y2XdU1nCMcHd1Eit312XT2I7OR/9GP3vvRLeGNdYO+Zi9ABrw9ypp8iBE58vBCKcLPoeDBHTOPsn66fUnvQl/OoV/1ORrk"
        "mAoZ/fgVyeNqTYTB0nMK0yucy+zhMwaiSx4KL10Zsqj0airWeEkSdvYnYE7YLlvU1fTYyLrc2y+dyII8Zss2Ks6dwnpkBPLgtjOlNbCdX8HhlZ"
        "cR43egCupZxFAAsotqktE2W6yXG1UppQjvagTv0bUNJtMKFy9eRuXppQceeOf/AWD+Rh/+19UGUt+lKOaGBZ4tXgBcziU1PGSb+JGBTCuhTCnj"
        "xBdNPCwp4xhtxnomX6iWDzmXSITUxaK5z4GQs/yCEyR7/zzF216TE+swaJsAijyLx2UfQtczj0k5j0kSDs7soZoExNQcM3DutY9cfIYos33Zpo"
        "5a3kEmLokxWveTEUjA3QaHN65itd6AmVQHKdodlKQlKInmTTF16JImo9t2i1AFLJcdXnj+EmbTGUajsTxkDaBvTgAEDDz5e7/7cqNMFp24H/LU"
        "y4byNBBRKNBoX8zmGFakUlIUsmoWICWx08Cw9+TB+DbGscmRwkXiazcaAHsbAdu7bMJs4IkGftymOCbyhWWUCZ3OqxdyIsbemT34UUCSWFq6og"
        "C+HcW9PT3ZEOzBgWLflSExKX+RgdRpb6HpGsTYaQMqo5cJCCEUcqxzHuQquCqgZd2ZJtMxPvvIl3B0OMe73v3Ou5zDH33wwT81lVcjUr5pPgD1"
        "OaBK4RVOPc5zGziESD9WWwYTQ3oPfCpTtJ1zGKT81vCRMgmFuKcicT5exB2zqCczg2Rz7VSc3xsDh1/Z4LLHNBgITa5gD2WCOHmbQ+jggsO2az"
        "AZTbB7egfzG0sTEjo4GwjBNgNkgOGqsDQ55OnDJDa8mhxi0xbGUGK1htUB2KJBwAKiEYgUIt82ER07JFSIrBPFXnj5Bp5+8jy+/OjjOHN2F+94"
        "5/2n4nb98bvvHv0N6FS/b04O4GmgDB8IQ5woFYmyOSPJYKo3BhzBvMXms1wKlMsp+wga19D1gAslmB+v9dyJjrFqS7ln5y7Za5MIRNP9omYm4J"
        "hNDNvUEsmcg+zSbY0YiMBXleIaDqjqAIagnlSY7I6xmTfw0DNeEqPQBIYmzwllRqwb5CRis4WrQGWBeF8VwgsZn0GyrR05fOlLj+Erzz0LkoTK"
        "O1TOY7XeYD4/wtnTO/jYRz/Ck8o/ztz8L/unrq2IDvibsgNUZfCSZeVQ3jrHDjvjCWahRtd0cOPxMadvNr8aDFZXlkUP5dAFMcxz9pKpggbuGL"
        "2cS3ICcmx0hq74AXHEUVn5uVtXBkcI9+WZqWyVO6iRnmXn7ICIWM55cQpTJxCmOxN02w6x6QD2CuWWYQ72Wdzx+UW95I3M8FIhXEc6K9hJUvUx"
        "9Mz3IaCTDqECPCWk2OL61bnOFCSVgdXB4YF3vhXve9875Y6zpy5w2/z52257/peIPty9mRzg1ZVBsbNs3RWZFsGhazscTHfxne95Px57+VnwNv"
        "ZSMJHBpK48elVJoz5j9cc48ig3TgY2KTTorvXwMkqzJ4+Z9aaoSYnzuGI1s6bscSyDoXA5mAkIrrRb85NKsN91KMg+DQyxXdKx2XuTGg132K4b"
        "SJfgydu2PXjYjkrFJKTbNhwhOJ03wC1UprZa42133o3peIJmsy4CWx88uq7F/t4U3/2RD2vdb9S2yXiEqiLsTMaYTUbMsXuOXPgC8KGIN3m9+g"
        "4wNk1d08F7Y6w6wqgeoVuu8B999HsxXy/xq5/9VxAfyjaYMJSTCYgqGwxpDBrXi06P5w10TAHcq2bEPHpTafjkySQoyp6+cUf23mVOoXHv/GAg"
        "BaJGaSrIIR/jLVI2lyBXuoHaUFIXsiYxxtnS1JtRhKGUBNJRr96oX97GvjLgyaw8iTAWwgd+z+/BJz72MVS2E4oH2hRt/q/ACWPsgb2dCoBHcB"
        "6ghPFoBCddik36Qj0dP3THbacuvB7q1xsKgFt2d/EyCx0dLexh9kZFgR2oZfzh7/v9+N6Pfo9Kn60UTFA1blENJSn987KaqSeHaFKJfq5fSSo1"
        "w3YDeXogdff0ojN2h1NJaHDeJwAevvwuQdFJMmjLe180gUnKMPLCAlZkmgpFTQde2EfPWzzrytctX32Ge0TDmwm68hXz2e5JS72qqjD2AQfjEd"
        "C0aDYbM5YyexgbtL2/u4Odaa3KagdUwYOcx6jyTwfnnvfe/fBdt539Ne3avvnrVQPg1B23Ho7OP/PlK1eufWy1ZF/VtU78svkA1BKo2+Juv4to"
        "TM6EpFBuKLsuXOWOnev57C1oXR4lY7w+yWaTMDm0HSXZz48pTyGVAWGVjrU/k/Cxdq3eVOX46QDM4x54/CojMUqpm0mm2ePP5crFWYcwGXwbbB"
        "GkVwynGLw6AahqtZnrOnSLVXaH0MZOSqDgsd02WCwWOHtqFzu7M8RmI9PxhMjhaQDnnQ8/Gg7Sv/zipfnibrr9G3r4rxkAH3jbPY997pHP/9Wr"
        "1658xzPPnJ+8/wPv9Mt5CyekWXLs4BJButa2Rx2NLjg++l0JDdYlJEFFAZ1w0eXlVcpZK4ekQ5IyeodkDB9BymPks+cADb3/sw5PyZSppKXZYc"
        "xcuPK0jgECiWPj6nq6OrLC1yxmi+38VwVQHvJA6E8N6sfgDZjPzCqnLRm/EUu7rkVdj1BVNT7/ud9EAOMdb78flfdSTyYI3j8dqvrhe6Zn/zEO"
        "scUumrv23vy2/3qQwLMf+uAHPjwejfwjn/0svfTSZezszFDVFRIzouiI8jLytYxhtfmCWert1f/e1WrAyF7gAgFeIF7UX4hsaqfXtiITwI5AlQ"
        "eCBzsCggdVvv8z7yDew3n9eZBO5vK5nDKWjvbpPdj54t+jLuUeMb+Py9Nl9OGq3k4/e0nonPXulb+lfYngQcGXAZtklvCwmQiZ55CMCs8E+Eon"
        "jYqZS+R7Nx5PUdUjPPvs83jq8Sdxz5234a5bz0ogodls8vR0b/Zwas/+zLl/hgXuQ/N6yR6v1wDuq67r19cf26b2Hz7x1PkzX3j0i6Ea1fjod3"
        "4Eb7n3HtTjMXJfZsC+yrt+qbtztp7LteFQpOyvQ9YKLsZp2U84z8gjraFZqGT9OluIrTKkr4au0Td/aODF0jdqBna26JtFlDt9Vs2xM6ezQT+i"
        "tK6RlL9oD9xZzpIMdSxeSYRjuY7S1h2SlX8OhNi1WK4bPPvss3js0S9gb2cXH/vYR2RvZwpK3fnpZPIXlsu9n37kkXPdJz/5yYRv8vWqAfDSS+"
        "t7fLX+89u2+yPPPPfi6PEnnvbzxRJ33H477rrnToxGYwSvqFlnXb+y/Q+aNz3vXcow6uL8YYyioU66lIJOTZcZpEaMZjIlRY08HLI4IGWinwlI"
        "hag5oPdhMP6WBzgF+jlEhWX8im6iiPn+Za0D9bNYhPsuYMkRWCDEA3a0ltWZ6aN8ig5t2+Dy5Ws4vHkTd912Rr79A9+Gvf0ZvMMzwfm/EJuz5+"
        "67Dy2Bjvl0/rYGAABcvHjxvkThz7Ud/6HLV6+Pn3vuebp89QotlivEyAje22QxV0adls6e+eXkfn1+sI5C0eeXABjsGhkBHH4yJ16tXuUYPUFb"
        "y4PJ5XoKOQwa8RZwcmykLEPFp2UgTjmL3aD5bZIQG37lxJUBzzIYQUP2dk7MrYv66ed6hnBxU1FD9MxfKDoghOCxt7eHt9x7j9x3z92ytzsBKH"
        "2l8u6hu++47RyAjogYv03X1zxMnnvu4lvh6c8x4Q81TVstlys/X66x2qx1ipV35O3mKocPg8EMugIY/FXoNPPxQY9DuLZ8MHE4ZqeVX8QNLGsG"
        "lvFl+GL+fU/HWEKwnSWPV/eZ22+v5Qfze0s7p7SKzT2Uju9ysGMoB36ZDFKGU5WhtOWo9M5L9gGqfIVJXWNvbwfj8Yir4CIBL06no4c2y1M/c5"
        "+e94LfxotemxKmHrPPPXfxrRTc/5Q4/sEY04iIaslOYRBHnJhFnKNBS9XKPHbDkXFGcwWc8fKy7sTlaVym7DKJmFbaIlSmchdnDVLlHJVWE5ez"
        "mG0Y2bHpYq/IE4qnQBl160rwmNt/qeWdJTwFkgYdy3PyQa+7zMARrP96pXNpSSiTvY8jhzp4kK6CS+Tpr0zq6aObzf6/+FY8/K+7A+QguHz5+b"
        "et2+pdXWz/mIf7PmEWEXHe0YwIjQimKYonCNjpgyDR+XgMqMcNuUQkK2bMAPEs0hLQimCm79O7aBARe6IVA5MoCAWtO7bKexqac+gbKa4vucqZ"
        "75wlk3kcnD1q0eRvyDxCmdqZm/l0rH9RACPrHZD0DalczGbWbi6O1MuRIKDWOVokMHl4ISKIFx6RX9V19cNy6eW/d8cHP7jCt/B6Q/XEpUuX7t"
        "8mugNdRBhVp1JKf8xD/jUDf1SYTuUHORRmwBGcOCEnNzuWn3CET4Jxl3P+EZHu8wL3J3SKIsCSiMiLgFck/OME94NCdL81gw0F8McBGxs9T64f"
        "RKncRDb9QNl4im2LoK8g5LV9Mocd6+OD9+SrJm3beWBNKDdAFpgG40vp14Xkf2fm5ENgAAhe2Ms4hbD/xC230ALf4utNF5QiEp6/dHjP/hg3t1"
        "u+249d1QFUma8Quk77ihVQdZCUuBuP3Uub5O/spJnsVzs3V6sbcwnTu+saZPpJG+AlicfuxbBa3RZrmgWZSDWwsCstS1gHvLK/ule0NO3fq8o+"
        "zuBHpvn1qlfxyKv6X6+6/vVes902+Jmqe8VrdvZRKyBtceOOO049h5Pr5Dq5Tq6T6+Q6uU6uk+vkOrlOrpPr5Dq5Tq6T6+Q6uU6uk+vkOrlOrp"
        "Pr5Dq5Tq7f9uv/BZr0GU3m2D+HAAAAAElFTkSuQmCC"
    ),
    "musica": (
        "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"
        "x/8HpymdpbaIpiAAAAAASUVORK5CYII="
    ),
    "conversor": (
        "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"
        "VfOO6ow2++YtpZ9d8X8/dJAMIAXp7TrGuaRwNcfH4zFkNeZubBgLxNV5x/+vrhg/rPaWjYZb704suqoaEVGZm5sG0HQhA8mtvbqJSCJnRISWCh"
        "IZFK7MUroDRmkesPGvho3hJ+9533rFQi8cL4ceNvvuqis1d83yDV3zoMDIdBf10aO5WlfbggwDFTMHRKlnYpsw8CAWBmpssvOW9meVnHxzesX5"
        "d65eU3VCyeRGZmBkzT/JexBCmVO3omFXTDC4aE7bglXqkYhseHhfMX86z3PjLb2qIvHnf0mJuv+3l4xfep+fsqAAyA/Sl7kVc3VmmKZCoWTeqC"
        "/tSvtGQpDgYTQMQ5ftp4+7WX3F5WVvLomjVrEs8+/6JqbY0hMys73cghIARAQoGlO54ubQdQCkQMpSQMw4s5c+bxzFnvmfHWphePP+GYmqsuOv"
        "sHwfx9OgLq6urwzNSRq5xUy/J405ak2bar2aNb8y+ZevhBtZ2LiDb/sfry2zt1Knps9cqV8Weef4mb22IIhDKhFKeRihQE8V7Yctu2IQTB6/Vj"
        "zkcf4/333zfjsdYXJ00+OvKrC05Z9UNh/j5ZgKqqKoXKSlWgx/+Walj7tIpuumNwJ30+Dk7a+qebr7qtc+fix1etWRP7+z+eQWs0Dp/PD00IsF"
        "Ig3XD7+JWEYegQwsBHcxfgvffnJNtam146beqkyJU/Pm11eyV50hNYP4y9gR+s2NPRF9fiw4blth6kAvDZCy+5dPrvr928Zds5JZ07ZZx9ZhV8"
        "Hh22baV9gfQQB+mY+8kivPPO7FQi0fZS1ZRTbrw4fNza9kjv7trFod27dxdu27aHiorK2gYODO3Zl4Rbu5SDx/Yu2I6DnIgItbXhHffcUvvrC6"
        "+8BVs2bT6n9pkXM049ZRIyAh6YyQQMTYChY84nSzBjxsxUPJZ46ZKfnn/DmcePWNdeVb0Xnnh96LtvzvuD7RhBX0B7u1OXnNuYefu3tSwCh+gb"
        "HHt1qqqqauf9v5/+m9KiosdXrFrRVvvcC4jGLRjeICC8mL9kKWbMmJGyrOTLl/z0rBvOPH7E+vYs6W7fGc8gGerWKbd7RYDyf7RtfctPAIiw25"
        "xzaGvY/haCuro6VVlZufPeO675dXlJ4ZOrV61re7r2OexuTeDdOYvwxluzkraTeulnP5ky/czjD1/f3s0cdozZ5w0gFAwiGApmeA1/Thos41sd"
        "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"
    ),
    "clima": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAAA9LElEQVR42u29e5xlWVUm+K29zzn3feP9ysyIfFRmPbIKLKCAAgQR0R+2LbRIVv"
        "cM3XbbjoowM4p0T6tIV1YriA/w0XY33eMoTYvOZP18jIIy4GihDGABRRb1zqzMinxEZsY74r7vOXuvNX/svc+9UQUtVGVVpRq7fvmLrMiIGzfO"
        "Xns9vu9bawO7a3ftrt21u3bX7tpdu2t37a7dtbt21+7aXbtrd+2u3bW7dtfu2l27a3ftrr95iXxlbO3C5/f9bXrPtLttV2HjVx+pXTn9Jzc1Nx"
        "a/1RpzSJX2fHRq7w2L47fccf5af+/R7vY9s7Uqq7Uz9/7fb7Ubp/+3sXJ/PEmKer15+XtWlsxxAP9RBEQEuVbfv9rdwme2iucfXeg3ln6sPkrz"
        "UwtztZG9c6WpqWQsyS6+cuuB378O1+7e7xrA1VhptkWRNAtaGyVIleG+ilWfYmXfvL197tVEJHINh9rdEPCMVxvGtpUSS8QZRCyUMiCVKdPfUr"
        "s5wN95F5CCbB+KGCIGEAKRgUiqLJlrPsneDQHPcGVZl2BTEAEChpBAEzmfz4xdA/g7XfcLAbZCYBIRsGXAAMIEor8dj3Y3BDyDzV9ZWZkpRsm7"
        "AEwRCSlSgzNFgFZq1wP8XV5VrSNhOw2RiKDBhmGNhVgLsEBr7a1l1wM8nydVbz9+z8Erlx8ut9M2pvfdgImFl26XSnPniehpbw0RiYhcaS3S+0"
        "Si3+TUzEW1IkWiYUEQIQiDrybeKs3Hpy8+eO/sxpXHBQkwNXuLmXvxbYtEC91dA/jqmx91lz7x0vOP/Ol7C9g+MhZD2mdOqbh7/nOlm978HhF5"
        "DCA8XaSOiMz5+3/7kuGi7bVWwdUIIhqtRgOWSiiM7z8iIuNEtPHMfo/GFBrLhx/+5H9+S7p95i2lghVuKbq08uhW2r7wMyLyMSLq7RrA0N6cOH"
        "FMASiff/jTP15TK6/etzCho0RjfXUdy+fvfWPa79H8y9/wHkAeBYierqOO63ub5fHrv9zYMnOd881I6xjdfqTKEwso1A+98vLa9kEAG08XEhaR"
        "8e6Fv3j7pcf+6oekf7Z2+GCpWp0aB/qMs48u7m1efvQnt7dPfxnAmV0DyB8acPcdAI4BaXu9OjUZR1GtBiuCiX3zAC7EG1c++90XPtPk+Zcmd4"
        "rIoyByldw3uD504LXnf7RU++nW+Zr0mle+09pelIyMS3n26H1IJn/uM38xctJ5i6e5+Wc+9b9cfPTPfpS3Hqwv7J9S5clxslagy2WMjI/orZXt"
        "Wrq+qXdDwNfKclWBut1t2KwLIXFGMDNKmtLoyuqDbzrz2Q/jule+5U7vCb7h17+LiN966v7N0blXnB/Z27TK9lXfFrWNRv7gK6du/n+PHcPTAg"
        "Ok8ehk+8yfvuPig5/8Udt4bOTI4TkVj5bQ67cRQYP7GTY3W0hK+wAUdquAp6xj7sP49GE0thVWLi5Bcw+CDEyM0dkZNTuptVm//02Lf/3Hx/u9"
        "yzc+3XKwVqtHnSyubPYnscmzqoOxzzIKn3vta+95+imgyfYuPfzn/0K2H6gfum5cRbUisrSPiBiaU6xcvIRGP8bUwgukUEh2DeBJ24JjOIb19X"
        "UU517E0eQLZXPdYvPSGnSWgUwGTnsYnRpXk1OlqHX5wTetfeEjd8n2Q0e+zhBD4c9xIur3i6RLNR0XSxTFZcTFmoqKo+ruu1cFOA7B4Ou/HoOS"
        "xqOTj9zzv/9Ts/XI2L4DM6o4UoM1GTQRNDO2lrdxZTVFbe9LpLz3RdJParIbAnZm55ATJwAAG9mEqe67XVLbxerK/SS8iZHJGnRcAAvT6MwkbP"
        "9KtLX8wHecf2TyNwCc/rpENMfvpLtvfph+Qk4sUO/ScU6zfyymV2CbCVRyexTZ9x479p0/BRz7q7tPPCy4G3jooaMC3CX+Nb7mpi2e/vJUtn3u"
        "TQf3FEfKI3WkfYOYFMgKtla3ceFCF2PzL5Hada/YbNDEb3S2Ssu7iqCnHiV68KGH4rhYfH2EzvsK/Ssv6K98WfWu3IupMcb4zAg41rBMUoTlx0"
        "+tNpvx9Xe8+E0f/NR/92XvhMJxKQGI0Ts9sfXEZ+/M+s1jWW+jmPbaINIgItFxWQrF8r3V2vRPFQ+/9Uv+WTNwd4foDvu1Tv82tkfPfOzXf6ba"
        "+MI/u/6GyTprDSiCMgarS+u4vJKiPHc7xg6+2vYqM2ebVP3emxYWHtj1AE91A3ILkIrIJx9+7DEx8d73V/cUbyknWi2f+zwYTYxN1xCXSkBqKI"
        "5jiv5G3B81YGnkwn2/+bbu1oWXc7pWUNx+SUytYowetBgACiRMFoKuqr2stVz+lfT0Xy5zYVKNTF5/bu7gKz8gIpcBbBPRjgTx+PHjdPz4v0qK"
        "hcrR1OhKv2NQqMcwnR5WVraxvkkY3fdSKe17pbT03GVjkw9o0zu3qwn8OgChxxcXXw/T+fmSbNyCrYdU49ynMVZqY2qiKN12m8+tRh09/Yq33f"
        "i6f3M3EWU7v3+tjt7axJl7P/pW01l7k7KtQ0lC43EMxEWNKBbEiUYURYiIIJzCZAb9doYsM8jYIEsF1hZ6Khl7rDyy//PTL3zzryKdW6V6fe1J"
        "77V48eTH37L+wB//wqhenp2ZKdH6ZgerrRLq87ehtu/F3KHxNFOVdx8+fPhDRNTZNYCv0wgeO7P47YTs/SNq4xba+IpaW/wsIt6CUkUkY0ds9b"
        "pve8jWrvvJ808sf+q2227LRJar/bXNfctnPvWGjfXHfiAxl2enxgqTpZJCsVxBVCoCccGFc60AYUiWgcVAKwIYQNaH6bbQ77bRb3XQzxS6ptRK"
        "9fyl6f0v+/j40e/5BUJlGUQ4ceKEuu22V9xST5o/b5fue93K45+Lu40lVEZnMHHgdqjxI2hQ/VJUqi8B+icOzM//+a4q+Bs0gjOXL36HtBrvKq"
        "rufukvX9dav4AoqmJ87ghsMs49RA/FceHfzE3NfW799B+8efP8F/+VtBenqiPRZGWsjFqtBkoiF86FAWZkzFAEaE0QY8EwIAiIfdovcF+b9tBt"
        "tdDYbqHXZfR5tFWauOE3Jq//nhOl6sTiqVWZSbT+eU7brytIGkl/A7a7hUJ5BCiMXW4aWiwUav9N10c/tpamG7fOzbV3DeAbNYJTUnis0qxxd+"
        "X1xSj7Pm17N8ZJ7WBmlRgRKhWJK7r7QH/tK7+3cu6LP1iklb3TY4pqk+OEQhECON6fLACBggIgEBEosWAxIDBYGGIFEIESAsRCEQNiIf0eGusb"
        "aDf7aPbqzXjixe3pAy//7V7puqPNvvoOiygSyxBORcEQUbSsouSDStX/W6FgG3NXYeP/XvcFiAgtLi4WMDpazLaXv1dx8tNxHB0AGGOlHuzGl+"
        "3Sqc/0inq7vHd+nIqjdYjfVKUIYAsRBsEV+M4ADMQ6r0BgAAQCQ8QCzBAwiC1EBAQCMaPbaKGxvo31LXA08ZLe7NE3RB29N2mkBYAhkQJZtiuF"
        "JPrg6qp86OzZL7WOHbuDr6bM/O+lHoCIcODAgf7iyZOt4v4bfsdI9F6tZHG01Edn7RFcevxzulpolhYOzVKhVgaUAhPA3uULM0gEIuw33zoCAg"
        "wR9pvMYLYQFgiMiwPkjpy1GaxkKI1UMD5dw3glpXTlvuLyg/9PnGSrqBYEmoh0lKyoYumDq6sbHzp79kutO+64w17tHoO/751BJCJ06UuXivG+"
        "/lsLvVM/fen0XyzEvIy9CxMojlTdWRaGcAaQQAkgzBDvzl2cFwi8EYiA4QyF2AIkEGucR2BxuQAZiDEAW2hFyLop1i9uY3kjQu3Id2H6pjdgo1"
        "dcjQr1D7Rj/Z+OTEy0nlwy7nqAqxQNiEg+9qWPZVMzB39/+exnT6n0Evbsm0BxtOY2yxqwsVCgwUYTA2yhBO5z3huIx3pJ2CWJJCBhKADKY8EQ"
        "C04tlBAUC0yviziJMTFZxWjFYnvx85JeeWCjqLNf7hXiDz2bm/93wQDoG/zzFEz/xIlj6od+6IeiJ774f/yPvebS0bFRhdJIFSbLXJwXC0WAwG"
        "8emzzRE7hNd9WAuNyADWAtSBgkAKy4j7AQpxWCJgJEIGyhVQzbTxFXihifqiLpX8TKqXu2psv44y+NjT2rm/+32wBE6M47he4UIRn68+T/D5+7"
        "805xOq0duQAw9dBRAlDqb576tnLB7hmdmgBzBkUA2ACwIGsAmzm3Lhaavau3BpInhAxinyPA5wchAbQMZvYGYgGyYNMHaUcJMAHWZKhUEkxPFK"
        "m7cXbm7AP3vOMNzeaYPOk9/73uDh56GApA7XQT8ZUrl9FqtXC5BbRaLQBACy1UUUUVQK0KzFZncfhwFXO1mgHQcP4ZOH6c6PhxqZ3/0q+/fev8"
        "5/7X+YWR2bGZCVjbh1LKbSw51+0SwMFmiyvuQeJdvs/0AQGzO+nOYHxo8J8TNhBrvFcBJDNQpCHWQlEM28zw+Pk2WoWbH3jJ9/70d6G09+Iz0S"
        "7+neECNkVGH9pE/fOPXKYLF1ZqK83mu/o2u5FYCwhQSgGkAVgo0iCVOrcsAOlF6JOaEk2nRkuFXzoyX2/OjiWtHzsuZm3zobe1GmvvLCX9qXqt"
        "BObMZfPWZe4sAiLxmyhgmyGKFOC8OCwbKLGO3mMDYu/i4Uk/FhCsCwEiUEQQIsCyCw8g7yksmBm6XEKt2kNr/axeuu9PJva+6geXnk1dMf1t2P"
        "i/fmxt9r6Hzv8PKxvNNzdSkbhUi6NCsr9YKpSKxQTlUhlRFCGOYihNEGFkxsJkjLTfR7vdRbeXgq3pkqSLlHWRUPaJg6Pp+ly1+84J8/DEkakO"
        "9uwpodvbREEzwJkX8VkXw8VrzYi9ZyCX/JnM1/1wIUCCYMB5DzB7owKIBWJ9Cxm7igIiIHbyYTEMrQtobWdYvNDqRzMv/9MbX//unzr+gX//2F"
        "133cV/rzzA2prUP3Nx9bpf+t37vn2z1f6fKIonyvWx8YMjFUyMj6FWL6NaLCKOBcwEj8fAskvY3MkCGOIOGwNbzXZpc3Prpu2tbXRazX2Pb7C5"
        "tKnGpgvzMFULZfqoxX30zSYiZaH8hikALBYgghbx7t4bhHgDIfd31wrsACASyqsFZnaYgAgUKUAJyDpW2MEJroJgk6JcKaAcSWFjc/UfrF5+CN"
        "//wz/8bgCPfhUj+HrFrF/z6+gajfWVD/7hyX96fn3rX/clmaiP1kf2zE3R3OwM6hX/qzDDmgxpmoF05AEZwPiHSuwQExaBKAWBAnQMHWn0UqDZ"
        "aGBjfR3ry0uw7RWMxtu4aa6Hbzok2FdrQ2eXEJk2IlhESgMiMNZCOSAAzAIlzhAUyJ1yFpBCzhEEGZCzk0GLgLAFBTDJumqBrcsdRARxUsXK+W"
        "2c3ahiz+0/kI4ceMnHVzqtnz6y/+ZHjuM43UV3ydUKC3SNgTKF3/rkmVeeWtu8daOZvmt0YmRm/74xtTA3TZVSBJNZsLGwzAARrAhIEYx1D5lF"
        "5fHaWgGDQEqDLcMyu2xbGAQFijRiHaO1vYXLS0torC8jba9hz0gLr7ouw43TDdT4AiJuuRqSCCQO3WNhaMDFbm8AAEOMgZBykC+sYwnYQcbMAm"
        "29p4JLKGEFwgIS6z7l/hFaFdHZNHj4gqB245tk7pu+PVvrqI9F5Yl/uzD7a48Ax9X66XtuWz/12T3d9dOwqUW1VIK2gLWATVwuZK0GtIYp1WXv"
        "zd/Rm7rh4OeJ9m9eeyFAhAQofOjPHv3eR88tH0ehuu/Qofnk8KFZNVaPwalFv9eHhkADIKXARGBfjimlwIF5A4HZwP2fgjXOdZNPzIgIRIAxBl"
        "lqkJQrOHTDLVhbncW5xTO40LiETz14BdvXjeDWvTFGsIQCrwG2D00aRIPNF/jY4l9bQjUgbvPZRwZmX0m4t+KMQ3xKIeyIRZ8LAAQRgySOoFUP"
        "veYq2W4zFq5/t816eOzs9911w/jDUyunv/i+3tojL6jrhmRRBmQRWDkDizMFIXGGaTQ66ytYfiheKhfpnwC4tgzgzjtFHQfiX/yjh9/yxPLG8V"
        "Jt9OCRg3N04/5paFj0O5kjYbSCVgRhBvsH5nA4BWszkDvXEAVAFMR4AoaUDwXsPwYMQIPFopemABnUxkdxQ/VmPHGmiIvLBTRPraLZV3j5/nns"
        "0T0g24BWDvcPreDw+YGw8WEncAICkPIJnj/lcCefxOcm/nPCkocDZgZbQRRFEGVByoKzNsT0SWAjY9I3VhIdbZ17ZKqzdPKlc+Nt3rNnHCbLYN"
        "g6/IEFcVJwFQYBUBrtLSunzn65cIFjdS0lgYQ7hY4fR/Kzv3ffsUvr7X9bn5g8dPON89g3XUXaTYkY0ASoOEJmLDLraVa/qfCwq9Ya1gZX60+W"
        "1oAosACWrQ92BCWEzHqMHgALQRGh2+siimMcuP4GRMU6li8Q7l1cA7PFaw4cwKgGNK85QEgEWiuAjf+ZIb7LoBfUuOTQwcMBDXQbxHl+4AxarP"
        "U0gjMeazIQClBgZDYFxEApom7GuhrLP+w0toD2KkZnywroI4osKDMgIihNgOrDsnHvMypjpKZltJBRc/38tVQF3ElyHMn7/+iBt1zeMu+pT0xe"
        "d/NNB7B3skSml0Ip7R4GAM6Mc+NKuYcK8g9ddsB67HEiIgUWB9dYcUgbxG2PEQtSPjmEcpWDtdBKoZf2EUcx9i/sRRIpPPHEGXz+7BPQXMCrDu"
        "7BODcRS+bAH86c+MPDuv4DhAUqlHyeHIL4v/vKQdjHfBbAWrB1ZWWekAlDeSAxtBSJ+N+LLaK4RIICXVpawR5UkVRKzrN4jEGMdQAWFNBP0WkK"
        "2t2U4pnyNWMAJHI8/rnfu//YxY3mewr10SM3Xr9fZidLlHb6APlTLQKlNSzbnHsXkHfjIaECLJOHX12SB9K+FHMxH8ywcKCQ+zqCtQQhATRcGc"
        "muPOv3U0gsmJydRd8I1i4afP78RRQiwav27kPJLKKABqy1rtRkduCOJ4SI4TqDAzHEHkX0IYvYlX9kA5zswwIcXCwCKFJgwyBoxFEZLAoWAtJA"
        "LzM0NnkIes9tWLn4OdgLPWjVgxKnS/RlCbTWYHY/f6tDMOX9mLnuVQB+5fk2ACER4N9/4pHvWmmZ96hi9fChQ3tlbrpMnWYHSaQBIfSNe8AmNY"
        "gijcykIFI+dg/V4aHxzj9oEYe+sTcA9n8CcgdR7jQqArMFhAClYLLUt5IppFkGIsbevbOwzLi0CHxh8SwmS5M4OtJFkrU9uie+fieAjT/xCkoY"
        "rvh37wseIBLhvAR0n3CbHxJABxwBUaTQTVMwA0lSBSsNy0CcxF3ODBoyUpo8+i2QiUl0Lj+CNG2D2KKbpS5/cHQDmASRjpFMjsrY/ttRnn/RNe"
        "MBSkvr3Vu3U3vdjTfM84G5Md1tdxHpCAyChUBT5KBVCITZiTI8uCOifKz1JZ8wmAkgh98LCYRdmHBhQeVxmglgVrkyJzOOq1dQcCSuQEhBKUJq"
        "MkxOTaPf7WH5cgt/eWYdozfO4HBxDaa/ilhZX3VYVxlwAIPESwYFZJ2HcG4+eDEXBsQ6I1ZQebgIBtHrp8ikhKRYh5UitFIdUvjNqFAomB59t0"
        "kmRgrzt5XK09cjEo2030Eca+8ZGZoIQgoMSKFSWzfJ6KWmpfT5NgACSH7u7vtfv7zd/L6phf3Yv29agY07KZrQtwytNKx1J0yD0GcDUgpiySMp"
        "AqEgzHCHOI+VNDjZDq5FHgr80IacsBHvFRQUVKRhbQa2znAsWQiAJEqwd34eZ9pdPLHJeGCpiakD06irHpRZBwGIlHI6QW9ULIEIQh7/iV3PgI"
        "j1zKAvFhgeWnbeyT0hQqffh0omkFTHYVTcSlT0W6pQeL9J0wi6+FsWeEeXSi/PMMJsBHFBoyOZe1nLY1rrKSK1bJmXY1X4tQKrz65H6+eebwOQ"
        "R1al9mu//9e3Vutje244MIliDPT7FoW4iG6/Bx05MMfaDEopWE2AaA+SiPcOGpadPo8hYOtOjQUjh+3BPkJ4DIAcViDC7rUUQSmFCK5S6GfGlW"
        "BxHMhCWGuRphm01pjZt4CLrS08srqG+bG9eEGthQJvQGBhA8rHvgkQ7DgDDg2B5DfeOuSPKFcMu/eEfKiUYoUsE/R7BlG5ikJ9qpEh+bDW0fsX"
        "Jiev+Od4YXFx5Qmj+9VCnKDR7ztev1BDIsI2Nd9JRN8XkfpIqVz4eBFY/VpC0ui5JnZ+5e4v/Isey48c2TOrR2pVspkhQJBZgziOQSQwxoD85g"
        "bcXYQA5dyqgXWJHA/SACEnwxT2+AAz2Lt+CZvP7JM154bZGM8d+OSJFKxlGGMQRbGnhN3Xjo2Pozm1F1curODBFYV9hRFUUATZdq4NJHYhJBBF"
        "zqUDzCavT0kExORl404wAhBYOfUwKYV+yuhkGroyhaQ6frZpoj86eviJVWA/hqjhK1/rOZ+8fPnDha3oD9qjZvtvko5HzyWX/9F7L7xwvdF7V7"
        "U6OjUzNao0ueQoUhEs2D0oJ6DCMNjNHiuHZZD2bpyUKw3h8X/2D53FlUKknXEoDePjcUC+Q+iw7N01nFcIiKL76IxFKYI1FnFkMT07i/bWPpxZ"
        "exyXxysYL9VR4i5iZVxJx7yjMmD2dHKuClYhgsGyhfbGpVTkmkq8x9pu9dDVNezZcz0yTmaiOLkJmPor/0js3/Ss/aa3rx1FkAgRkVxYaatM4t"
        "LURJ3q9UQsC6w1MCbzdbLOYzYLYJhhMsnBHYjym6ZgmWGMhTEW1odUhoIhgrEWzALLAjN08i07HkFIQVjlD9zlh5RvOuDCQzAErRWyNEWhXEB5"
        "bBpNW8XZ1QQt7EEmJdjUQDJAQQMssNZxFsICGOf2YQGyFpJZ2CyF8rJBTdolq8yIogi9Tg9b7QxUPYDC6P5Vq5L/SLb8EeDmjIjs1eZ51HNx8g"
        "XAycsyvbrRfoOKCsXJ8SrFGsSZ9eiV9tl9IHUAywKwy/xZBEwESwRmghVP7nilXfgeR9QIBJGP4gOZtpA4sAgY1OzOEYNzvIZywMZa61278ziO"
        "gBKMT0xCojqe2CzjSjqNVCpgAyhLMKmFzYxn9xhkjGdnHNfPXqCiBJ5qBth/XpGCMYztZg/tnkZ9zwtgSrOnWnr8N44cmWg/DVWQPH8GIEO5OR"
        "EuA5OLy+s/3k6zH6lUq5WxsVHizMdDRTBCMOxgWSeopXyzSLmT6k6n+5zb5JBAuUzfesbPlXoWlr0OwIavE0DIl5kEEQ1jxWHyoaJgyb/WeQwB"
        "KQ1rxY8FzlCu1pDUJrFmx3ChUUHGRRArCBgmTcHW6Qhg3clnCxe63Bt3GICP+1q7hFcTQesEnVaGzZZFcXQe9T03om0KbGyTB/Kia1oUKl55K3"
        "TsjjvUsWN3KxFRIjLZ7+Fdq9vtt/WN1EZGaygXtXODysG6mbH5qXc5NEHExWM21tf4GgFTsT62uhDC+fcJgIytc/twoQJwJSNbwBrnVcSSfw0f"
        "WkJG7oEdhx+41zCW80pCvEHG5TraagIXGwn6tgxrFaxhaBBgBda4fgGwPwfitIHEDt3TOgZb997BAsWAzQRbjRRtW8P4wReDyrOQuCplDvTVsy"
        "MLi64eq3ecAMHx44iBExEA+qMHlisPn1378WKl/sNnl9brxUIJ4yM1iAiMMGJx7p2U8g0VPmny8dh6jD1P3Iay/MCdM7MDgPI6P/BuboOtp2CZ"
        "yRmCJ2MEyN09h8pAVF5V5OPGhKEo9hJxF68r9Ro2V6pY7UTYNiXUOEZBMhTBYOshaK1d+AlDI/3r5aikG2EAFRdgM8HmRhtrLUK871ZEsy9C1x"
        "aWokrlvyaa27jGJ4WSiMQAqhcubOOujz7wPSut7I1djoVIJ6DodiP9EaUg9UpM5WKMzPg6O8CgpJCx9Zi6gzAFLjwE0ofZU7tC/sFi4C08WihM"
        "ecLHgZsTwAh7NNAjhN7QXFjAjtIwnLXAzCkdOSVQYO6QoVqrIZMEW6aCS+kk6qUjKGbrSKXtsg9JIez1C5S50lAsSHTeS6Aih22IJWx3DK5sMX"
        "T9MKZv/Bb0S3tgJakVyN4aRfGfAOhdkwbwoEhyMzD665949PbTlzbf3uhmSaT1IV2o7R8plTFSr6BSKSNJEiRxTElMSGLyWT/BCHtkjgelF/mY"
        "P8SoERFIK5eMwZ94EVhxU7kNB45+QPGGhE6U8tHJBVFLQU9A+etI6Nvz36McHOcdgDMwFqc9YCNICkUkpRq2G2P48uYBLLdrKGMLJWpjJMowkn"
        "RQj5qo8BaK2TpiSp1nsYwo0Y4NBCCSYGu9g/W2oJXMY+6mb4eM7EcfBegoqZOif2mtUavt9nvvvPPO5WdDGErPZAbv//mZxVffd2bp3Vda5qBK"
        "yteNjI9jZnISE2NllEsaGo5rJ6+itTYDS+DJ4ahaD5wocSkJk3/o5F2pQg7SsAzEIFa8vDqwAiIQRn7CweSNZbi8g0sAWWAt5TpCeIYwADgUKg"
        "IvBfO/r8sTiFBICnj81BPYWrmCEd1BUZpI0EJZ9VGRFkaiFkb1NvaU2thTSVHTHSR2GwXqI5I+YhIYw9hsM5Y3M6TRFKZueQNK8y9HU8oQHWOs"
        "lKAUW4jttgpx8cOmesv7KhVc8e9HnjcDEBF934Xtg586uXTksQurxyUu3DY6OaH2zU1jZnLEK6dd18yO5JU4V9MElIeHfnw46cq7bFKR/xx8Uu"
        "b0VSyubGP/2mFjxbtTR+ZEufAibL4zQAvSjmdgSzl/EBTElmXH+4EPTxKIJ+cYkEQJ1tbX0WhsQds+OOuAwIjEwnbbiGAQidv08aSDPcU2DlXb"
        "WIiXUeEVZK01NFoddFGFKR/C1I2vQ3HmJjSzIljFGK8oVLKLWDt7L5prZ1GqTrQm5l/wW6MvuuPniKqXn7cQICLqCxeyF//p//fo+xbXey+Iq2"
        "MTe/fvUfvnJ6HBkCz1ECuDlHeZ1voM27q+DSEvi3InmCT03ZErpTylKrmIwpdu4ks+SE7/DvQTTm/n/IneceLJewDrMXgnz1Z5nGcKtC0GOYCT"
        "dAx6An2xxGIRUYTMGIyNjWFkpI4ocry7tQYQhkktsn4PnVYDjfYWNjuruLixgovNbewvEsYRo4YRlGoJiqPTmD34UpjaQbSkBBQ0CgqIsg1ceu"
        "DPkW48gJG6Rn/7cvXi1pXvbzc3RKT980SVS9+AJPxqGIDQfxZEn3hk47Z7vnjqvcst8+rxqRl9w/UHaKxehLUWmTEwNgMUoHQEax20q7V2Akkv"
        "hHXnzVWMwYWL77FXUL6cI4erhw33SR385jMLjAAaDAjBWqfuYU/6D+RVnqEl5zXCSRcAlhz1CotcYEKkfMIoXr05qCjg2Ton7nC4g0MsfWgiQC"
        "uNqEgoVcYxMTkFNl10GpvYXF3G4+vLWNycxYhq4uhcAa99xTehWiuhlzJSG4G1ArFBQQs2Lz2B1pWHcf1CGZV9c8gaHVxcXKpsnv3svwSnIrL6"
        "C0RTV8UIoq9n80+cuFsdwzH17i899v1rrew1c/v2qyOHFqhcdMRJlvUhIOgogrEM47lvpWOwWBjrFT4svoHCv29fb0MIpJwOAExgCafVhxDyYg"
        "rvLawv41y+4E+sA/4HNXzI8OFzinySh0/oRLwX8SdcAAMe8iyh028wkcFnLN58Xc5gjFcHa//+Qej1+ugDUFohroxhYWIPNje2sLS4iCutNWxf"
        "bsA+luE1r7gBkBYUOUxEcQqhFGwYkdKIASDrIS4pHDg0R1eW1srLj3/+B7qdVETav0hUuRRM9ekawNczZVqdOPEO9e8+evKbz2313zozO7Pv5q"
        "PXIdZM/bQPaPFNtx7HRw4CesWupz+VHpJy+aYNz4i5RM+74YDPh1NPnghiDKheH0YoCEBy8NGfZhqUcmwpJ5cC7h/eY5CHDbAHyVHHHblA/pMp"
        "R2QClBzavckLPiGOQ/ASVDCAbr+PSq2K8fExGETY7DDOXV5DmgkO7V9AUTmEMFKuwaUSMXpr59BtrKBS1EDMQByjVIyJTCvaWl9+QefymdKvfv"
        "Ser9BddzWfiQfQf3ONfw/92sdPvubUpc2fHZmcefnRo0dUrIWMNY6vZwHBybiMYX+YKD+5pF1ZZ0zm9PyebXe1+gCMdCHDOQiCcpTXEDHEOa/u"
        "xZxh0319z74Rkwl5chhg4rD57u8q4Du+bHTvNXiV4cx4OCR5vnkHX+F+wUGYcs5MOQ/klB4QcRqDzLgOpvroOCguoNO1eOLcJUQ6wqH9e10XsX"
        "UzCbQmlAoJGo1t9JurKCcaUUIgzahWyqRMN1pfXnnB+tJD5f/wu3958q677mo9CyHAafc+8ldPvPrxS52f0YXKyw8f3EeF2Muo/KaAlMfgFXSk"
        "nRYPAwl0nowpnTdOusfuEysMqNqQcLHxp5qGEzOf/TP57h/3fUIEK95hBwWQB3wCIERwalqHACpvTH5cQ+AIBL5333X6OJVveI1B4hmk3lC+M8"
        "mXka4NICh/KP/dFAUwi2CMgRWDqakJKCIsLSp85uRZjI9U8dIb58DSB1mLHpeQTL4AdVFonvoEVpdWMQNGUi3AksX0zKjibKu8vPzQD5z95C9C"
        "pPGzRDsHTl4FLoAEAD1xYe1l2x2+fWbvXtTrZZjMuMuRfJLGufCSYYLaJm/MRB6hhF3tzkOnVqyrGMRSjvFnbGBhIRREnoEKppyoYS8GYSA/uf"
        "mptjwk/HCblrFxSWhOKjmaOMDC1qtxXb+BgpMeEAxbV30MlZuhyyiEK9dppDwETQMeTJTDLjyKGZRIIoIsMxgbn8Ds/Dy2Mo0/+8IpnN/oQRdr"
        "YBUjQwFdVUM0fRNXDrwGm3Yay5dbyNopSAygLabnRmi80K00Lj3yDxtLj4xfbTKIAOBDf/bga86vbP/jYn0ME9NTqm8y6tsMVlwiZn2TZP7w/U"
        "O2lmFCnxo7yJeh/Pc4KTRbgfVUKFtP4/rNZkUwHssPrtuKY9aYAWO93l+GNx6+BxD559kbgWX39SE0UEgQQ6NJwBLyxJ9yxhG5t6IB4OS/n7wA"
        "M4eSh35uqFasF34GTifwEcZkGBsfxcTcflzYyvCXX3wYXRsBcQk6KUListm2lW6858U8cf23YLtbwdKFDZieBcURdDmh0WpMqrvOzaWlZ6cKuL"
        "ja398x/MIDUyOoVROk3Y6flTcYt5Y3O/hYy/mngnTblUlB/+Yfo0/CPAkkQRolzp0bO1SGGa+iGcIBcqUQ5TkCfBJHufZP8tg+yB2cIYTTKz6E"
        "hfAiQ0ke4IAjdxegycEgehI6GBS94kUk4RUChQwAxnuKnGrwbeQFrTA5O4lmZwsnT1/E0cMLuPW6MbDpstbxSdHVP+xr/cPJxE17a4eNapz5NF"
        "bOL2NqogciQq/ZQVyaJRSu/o0hIueldHm1N1GqjsnYeBVZljorVu5atMzX4kaATAiGHc9uvUvlPAmTvG6Gd9nM7lSK9yQs3iNIKP1UjvaJR+gM"
        "BmSNi+OhlKMhRFDlG8lDyF5AAnNvFUpIokFymL9fyk/0oK8wmMRg48MfHv47s0MZOZSeyGVhxloYO1AkKRWhm6XQUYSxiXF0pYC/vv8MttsZR3"
        "HxfmP7Pzl1eOHXjcTH+9HUUmH+Nq4eeAW2+lO4uGRxfqmHlXYZxakjSGqTV98DfPDeL92+3e28fXZiWpfikur3DbneOg+GQPnGWPJMnR+AACd6"
        "dNkU+TLQ2Zr13HrID9hrvZwuLmj3fenoBZlOTI8hcag8KasP4A7lLWM8NAQqdNsYjxc4vH/QkGGH+F/y7t/6c0E8lIAOZUbkTzTnXIJLTEOXEp"
        "GbHUyuKPIgFuWv5UgtmzOatfooGvUpnLl0xSxe2rx/5ujMTxyc/so9RPvN+fPnf7cDUNvU3lPc/8oFNbKPWlcWQZyiWJs01fmbLpjSVP+qG8DK"
        "Zreq4mS2UquSVgrGW7s1WU6aDIsngwYfQ4NSrXE9fbDs2b3Bgw4bGeKvYQuwyiXZO+FcldfrDtGzIIpymfegLHSlpKNffXIaEkKvvQuInysDvZ"
        "GBh+I752FM7egpCHSiBEsZiEgCTORDUPAMJK4KkKdC6p5oUjDGoJCUUKjUudna7J186Pzvv/lle79A9K0GABYWFroi8tHHL5yjjin882i8SjOz"
        "N5H0e+CkvNVB8r4nHju4dFUNYGNDRu783U+/MI4LqlAuCpQik/adgoe0j+3ObUuwcA+bWj8Qgchr4DyblzN3Tn/lXLdn+QJm6x6gj+u5aMKXiT"
        "JwqZTX3gMx53CcB1ufObis3ukFPDAj4iXjoZFUclFo0IAo/1o2xHqfu6jhkEFPIo488yk+AxXlkkeRnSMKZcjjiW8dt2RRrVZUa71cWttu/vNP"
        "3rv0JwBODo227S19cel3cP34HzYBbF65QlyJhLdZbrppq3HgAJmragB//uilWzJjf0RFUaFYKJB1pDjYKjD5BkafUPmRyB71Ej8UgXwLlJ+sLc"
        "5TkJ+hTz6MDE7XEAkjTvQ5iOlBruWhQA/kOEw+iDRkgDAGzb+QDwG+TYQHSZyIB3jy9zC8kQPMT/IePgwYQc835O1cQxtrWHKYONDdRAGvph2p"
        "V2hmCVBzHMeIk1htttLahe1eJF5JHb5jz0v2dHNhSK3mP+kmnV51LmCr2dLdvikklSKSKEHWN67mz6kHlwACg4FMw/W/zdulAw3rsX07aJUaCD"
        "AoB1lE7ABS9kJNIsfB5yd8uORi8aNi+EmwrR5K7AYgkkvqaGiQo+w4wRhWBPnAkrtr0BDCKINJE0927R4WHvh9yY0svzRMdsr8LFtEhQRxoSS9"
        "diRb7c5TNvbZmhX4VQ2g2TXIhJQm7Whdw66UCU0ZcKfaYWRqh5xKWHlUz7qZHUT55ArxvW+DnvmdD4+9Z2HvQjFUu+cJ11DGHvR1gQQKCONwP2"
        "Bef4eKxIeUoComoqHNpx1yQAqlaOgmFuQcwmAoxFBocy/ufg9FO/Y6CEpCYkte+AK4CqEQJ4jiIolOap1U/aOHt2Xx6AitPx2p9zM2AJO3ZYpj"
        "9jBwpRjC5N1QhoGeznXt5pV+PlJdeIh58Fk0DxgbnwKwH+zAQzF7kNWzz9WCKic0klCu2Vd5DhI2z2kAB13EAZ4lDx/D6xEGvILk3bWSx3xBBD"
        "1khC7RU/mcYBVSEQ95B41CkJXlv6mjpHyPgybtQh555JIBpSMSKtQ6afo/Z42ObGxsfGBsbKzxnE8KZSbKKVmRgavO0aww7Jjy6tyFOcqZXhdn"
        "JW+4oDC/Jej5h+rrkPW735OGev9lKE4qn7BxXmO7ssLRxy4loFBEuB8ljqKlYeVQ+Flq0DKen/YhT0CB8fPGZtl5geDdjTcE8r+jJoL14hJFYS"
        "yNSwwZMgRmBWWTzallVwo7tZQlQmbsCLN9EzP/F7jRtnjOhkWLCAnbIltXDFkrlGYmjOaDMQxr3HBGa8XNt7NuRFuAdV1XjR/V5kdlhQdvrYVh"
        "znX5gz/iIF72ry0E6z8KI+cAmFUOueYgEg8AI869jruyJbSIOeHGoB0sz8Bt4BsGV78MDxd3Q6kGAyZCmjesEyByHUoBArZCrnVRPEQdZOEe03"
        "DaB88PsDMyY43zgspD5QB30X3Wu/ae4gEWe9g/O137fnkkK2cZK2sd+ZEal4VrrRx4EpIjoYHbziHacDGCgqIAAMngAVKgYwPW7oEc8jlEflI8"
        "CeRDxKAMC2ocVwkYoYH3CCFGAjsoOUYwqDhkB8Yw6As0nssPuYHyNwRwnvyGOQMh1zBDVYhSKg83HMo/5cOROEmZG1kjA6WyZx21cn0ENkuRJG"
        "WCMJWeg7bNp3iAA0WsQuyfJQn1MsPcy4yDea0Fkdt8x6BZ37zBHiRykiyTs4NuMzI/2JED7MsMa50LtWHUvv8ce0InKH+DsDOEAcuSw6k50QM/"
        "NoaRl5bCoavHDhi6IZ5rEHko78t3m6t9mbkT3pWhqwkCWGRzwakCEA3wi0CIketHDMLU8DqBEEPeKBLa4gSZySBskcTKTQV7Dgzgq+UAZrxabp"
        "ZihY1uF71eH0m9ABYgY+PqX97Zo0y5JkCGst4BQkegnAvYmcqyn8bt3DyrHG33lzEFvQDvaDkM/kb8cKV8AIT3NGFiV6i3hy2dfU4C7YAhwwGh"
        "HOQvTgjCQ4SX7zgiDHkOf0dx+PlDeZCb9SP+NdQONFEE0NB+eKQTzPg5Vsj6BloY1WIxg9BFYxPznHuA5c3WDVP15CfHa5Vq2uurXrfvFDoMWC"
        "swzMjC7Vc+wTFsd3TXhpianwjrx5/sIFKQky/W7CRVQsZtgx6Alft+z+c7Hh8DAsbnFhJGuTL7/GQAKbP3MPnrDzWNCgb4RHjNAF7twB54oAXc"
        "ARzJoNZXtFPRPPzvO/CCYam6ImSZhTEGMVimJ6qXSsXo5w58+tOrz2YF8FUNwJhurxLz5X1Tdcumh06jjbRnYazn4dltrrWCLLN502X4Nw79ee"
        "xEHhySPcDP9FUAA9awl4ENOnJhJYzOh7GCzBIyHy4ydgmnA450bjzw0nM8iTcIvEB44Nb/F76HRHtVcLjZSwFMIFFO4xdQvKAHJJeg5XjHV9lU"
        "p0ozufYwTDHPaXMfriwbEAFaKTcLSYB+twvb66ESWZodKZtqlq3SHV/9kuln1QD2Tk09XkviX52bqLfKEbixvYF2u4M4iiHslDiGbd6m7Z79QB"
        "lkWfyGGZ/RszMOI4OSTQbJYmjxdhXEILYaK7nSJyh3nOKIYf3wBfHfIzwQY1jrcQfRuThz+Lo4Fy4oxx6UUnkeQGrodAdwioc0oUN9CGGk3PBp"
        "HpSVMpRbDNHNOXGmwVaQWQulFRQBnW4babeF+aka6kVBEynwfCSBRMQSqe7M5Ajmp+tI21uytb2NzFqfxFifuEguCbPWlVzWMjLDXoHjDcRP9D"
        "LCuWs21n2EdaeYyfpmEPKhY2fClWf9eVjwvQDWUc9OJaxySY+IcsqbIQVPvrGO1XGj5PIRnDbvBfAib08aKXediyj3hwliKdcgMPOQyMNXIdaz"
        "ATTEegYsRBgqTCvXGhZOLt/rttHvdBCpDDccmkUlyThF8/kxACdF35LRSsQ37R+Htl1srG+i204hTMhShjECiIZhQWYFTCp395JP1xhIvMNHY5"
        "1bzHWEnkJl6/IIZzg2h33ZBPVOmAxO+cjXMCMo9BY6w3TiUxpKJmUH3j8Y1ggASuv8Z4WMHb6kdYJfybuTgycKugPxQyCZKfdQzIObxMSHuVAe"
        "YoCAO6WRUg5rZaDZaKHXXMfcaAF7p+uIYShJk+fPAEzXQNkeH9k7xkfmJ6nXaGBjbTM/XcYCaSY+pvthC1B5khVEHU4T5048e/g3DMaygDMgMK"
        "woH1p4oCiyfsNDAiGU5wCcM365iiNHFAQCJq8vhwzF36dq/EOlkt8KGi592qElwA5iKZeFsxs46Wdi+PDi1cHs+hGIIjfXyANjoV9CKULW70ET"
        "Iev10G20EaUNvOj6ORktq6YI/1824tXnzQAqheppzvq/PVam7q3X7+HRopHN1YvY3NxCkhQAYSf28JmyyayrYT154tA1ytWwxOzGt1vJkz4E1R"
        "AryA4lntop3QoiyyeFBWbr7/MV5P+JGYxND7e4YLihRAZ8jwyqhlyWLjsNBqScMimUiBQkQe7mUBfmh5NBHxZIAOWSRpAdVBHkRPPGpIhiJ1Bp"
        "bm6hu7WC6/eN4OaDE1Ig22BO/+CWhYWN580ADhyYvhwb/iUx7Q8f2TuavejQtCS2LesrV9BqbDleh1wWzUagVWiTMjn0mpeA+agUDOrp0LDhx7"
        "eJ9dq+ANUK5SJPHtLVhVia1+fkpNcBZpWgBDI2XB7kOQvOdQPMIY8YlHiDS6DxJAAoeBsfBsjJ1YUG6gAMVQV5yZnLwK1/Jj7Z1G4aaawdR7C6"
        "vIbWxgqmaxq3v/AgxssiSkw/iuqC52iprzXZ6+jRA5eJ7V+VkLa/+Zv244a9o+hvr2L10hU3s0cxsqyPOA4TP8TP7ffXrLKv/f2Uz0E9zQNRR/"
        "7AZGg8HO/I2pVycDKxDE3uGBZxDgiFMGhRUTS4JILcMGiEa+UCmORby0Imz34whISGgx3o4RCraWVwGyjvLAXhVdBEA+WRCofDMqxxreUaMbZW"
        "t9Da2kbCDbzmRQs4Mj/OsHZFEX65Y5tnnlcDCODDzJ7Je7jf+EhVtfHtr7hJDs+Upd9YwZXzT8CkGaIkgk17iEh5rlxy+bPIU2tlzq9EkVxTmJ"
        "dmYUAkD05gAHkAyUeyD7SHGHT7DAs7Q+jIX0d2xPFB5k6D/9/x/oY6mIc7m4YlbU8CdIZP/6B/hPLhE64vngLTio3VdTTWVhBl23jZzQvy4iNT"
        "VqWtK8zyvolq4cO3XXfd9vNqAMEL7KnXV0dHKvclmtemixm98VVH6chMArTWsXL+AjpbbT+h2suhxdXf4QGSWC8d8wyZB1YYdqjPLmyqdYogpS"
        "GkHPXqs3kWge/xHErk/BUsFLqCvVzMtQt5Pb9y415YvEyN8tAVPh8+OujWXwyNwR/K7wX2X8PIOYPhxxfwBSEL44djKB0hzQRZ3yBSMWxqsbq8"
        "jK31ZaC3ilfdMiWve8lB0WmThc1/uvX6+Q/PzMy08Byur2kARCQiQlQt/TFBfjmy3bU9dcZ3v/oWXD9bQNRZx/aV81i9chkEQVFHTmqNJw1cGo"
        "JOOdC3vgd/eIrHzkx96HbnHLTxQxZJ5a47eBD4Vuwny7Ny9o+eCsnmdbvsdN/D70U9Sck3/HtYm+UK5twDeJl7rN2Ekiy1SHQBWkdobG1g9cpF"
        "tFYvosINfNtLj+Cbv+kAVH8TpYK+OFor3U9ErWf7ruBveESMiNDZzc16f7359jSz7+SoNLXVB77w0CV8+dRltKQEiSqoj42jOjIC8XHb3YjKIe"
        "F26ZIa9AXkd+zkreTsw64aXLGadwXLEKQ6LN2SvBN3R/aeF90DHZ4akm7RUFUgBH/VK/y8XnHZu79YKrhxwqArSSkFtsZJ5DAYDK1JuUGQRBDl"
        "QKG0n2Jzcwvt7XWUVIrZGvCaWw/gpv0TArMt5VirYlz8dyWdvX9hYaH3bF4T+3RnBJGI0NmzZ2s9Vu+wmf0xG8VTqRqRh5/YoPseu4Cl9TZ6Jk"
        "JcqSEp1RAXyyiWitBR5NunBiLP4QcbhJLCAqWQK4rZn76cgFE7vQPRYMCTGxJh3azBoNUf+rp8nEN+8kPXmeQDol0YAIRsrvZ3CWi0Y15Q3g9A"
        "gA79i2GoNDRIGNYw0n4HaZah226i09pCQoxazLhhfgIvvWkes6NalGmRVtnZcrl+P1h95MaDs3/4ZCXwtWIAAIATJ07ol7z+9dV0c/sdJrU/1j"
        "M0haQi212mx86v4fT5LSytd9HOFIyKESUxokIBURQj1trdspVPAVe5QEOR8ncCEZgEFDR2Yt3OswdsyLVcuRCAHWwb5ZdGDUY45LoeGkjMiCgX"
        "hRIpMKwrDryWUcTmIpRALNGO5FPySSFa0Q6KwG18D/1eCjEpbNZFIQbGqxp7Jwp44aEpHJoZkYh7IMkoitS5aqX0s2Pze07ce/p0/x9cf30feD"
        "6ubsM3NiTq7ObZWrqu3iGCd/YMT6SiECU1bLQynLm4iivrbVptdLHR7KJnGJkV2CwINfVOpezQVimPwxO7U61ynYB3v2owWsYRLZxjAmEKQNDb"
        "DZM2WocR8EF+PqT8J8m7Gsirf4jYJ7IBDh4YWa5mD9cCuhsfoRQhUoDWhGIco1KMMVErY2q8jH3TI7J3uiqx9Eh6TSkmMRUSfU4XCu9treB3Xt"
        "I8leK1r7XP9cl/JmPi1ObZzdq6ar89y8yPZ5bH0ywVQCEuVVWzL9hs9rDR7KHZs9RJGf3UsYbWmnzngxRLgkzYQ7sUpocF0C0f0RZEF75z2A95"
        "ErgSPyh5KahBhk5smDIafm6QjzkDkCHFz6A/MNy7E+baBXEn/D2D4dp3rRXiSKEQEwqJQrkYo1qKMVotSi1RIJvCWsMgUCGJJNbRxUKif/bw/J"
        "6P3n333ekdzwHle7UHRZKI4OTi4kgV0Y9A5J1pltWNFfSNVaS0ZhULoGFEqzBswUpQ2A0PZqL8kk3moL5TuUsnEJSIx5R8t5HfVSIhl7BpN1F0"
        "R2bp3iN7kQZhgCAG4CeXcAkPFD5h5IsvNTW85wi9h74sVZ46FutvH1QCrYiIIJoASAaymWgRIYW21ur34kJys9bqU4r0yTUxH3/F/HyfiBjP86"
        "Jn8H1y/vzWOFP/W3s2LQEaaWq+TZjfzJaJrSUrXPS+FYYtoogGlFg+5EnyxCv043ixt58jSCRhLCSBhB3U4++Q9O7BPX3XTpD3CfodZ9+5RDsk"
        "bOEOAeJByZhPsRQ3U9SheC5HcGNn/YxDApTDPkRpHbrFiJQSTQRSlEVa96MoMoD6L+iZDxVHK/MjBf2VycnJxvOR7F3928NFBj3RQVG8ePlgau"
        "3N1oKY0yI03sbML3bVnAw520F3Dfk2csrddGgxcyUaGEXSINf+RUUi1YYgY0aNlBCAjohUlPPtPRHpCFBSRCUwS64KGsIGwh4H75AnlcpvrlcU"
        "wVcLilVODwc/5vpTqKVIWRZEpJAoRW2lIiglHwOr31NacSLmSwcPHrwyXFZfK5t/Va6PHwYunvyLnT537mYmmogyLYgAYwZSVOP0ZwNpqgGi8B"
        "e4v3eznug4er0inswsW5B+I8AfihB/xZD91wooW8Hvk+CfgXgMoL/QGr9phY5B5I0QYbFOh06KdiSHgbZVyOWGO9oDwxwBhFO/oxMSAkIDgg+A"
        "1GkFupG0vE7H+C3YOG1bOveig3OLwzy1SzCvnY2/agbwbK+L2xcn7FahICWRrJPNRVI+++EP/0rjn/zgDx6JrI0SjFzqqua8sE7Y9lZvPnTo3G"
        "OPnd/LWuaQASgDyADEsVe77JC+/Hd+cjz07/HOr48hiSpksaSnFxYWuidPnqyM7N8/dXBsbBG7a3ftrt21u3bX7tpdu2t37a7dtbt21+7aXbtr"
        "d+2u3bW7dtfu2l27a3ftrt11Taz/HyKsoSwXqtFTAAAAAElFTkSuQmCC"
    ),
    "arquivos": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAAA9bElEQVR42u29a6yl53Ue9qz1ft/e+5wzN3Io3kWJpGzJVGxLlmwltRPbLZQUTY"
        "CiQYZB0ia/gv5p+8NogQJ1HVF23RYBAhSo0Uv6L2jtmGPASVw3Chy3jh3LjnWxJIuUKJqSeL8Mh5z7OXt/71qrP9Z6L9+eM+QMSQdGcD5hNMNz"
        "9tnn29/7vuvyrGc9Czi6jq6j6+g6uo6uo+voOrqOrqPr6Dq6jq6j6+g6uo6uo+voOrqOrqPr6Dq6jq6j69/Oi97ND5tZuvz6l75n/fK396bpGq"
        "Zrr9/ye0wTMALw/5+AKf4ex/kL48sAMI4jhp3jRnv30R0f+dg5otufO1rKf4MbwMyGzRtf/cgLT335wVee+dJ/uX/h5YcwXQVsArMBajAiMAEG"
        "gGDxc/EbjQAikPktEAAmQjYA2UBEAMetqflPM7DeTBjSAuNqhWubbGlxnE/d/aHfOv2hH/rZD/3QX3v6aDn/hDeAGejs2TN85szjO0/985/7By"
        "9943f+fZ7eOHZ8Jw3DMGK5XAAQlGUnBhQGtvJrDGYGgKEAErF/DYCveYIoQGYA8ewXi2RQYsASNnnyr2Xg8jXdTLT7K/d85M//4n0/8JPfPPWB"
        "P//tss2Olvftr+GWdgsBZo/TVz73333y1a987sOnd9an7rxnj44dP4YTx08hJYaaAKZ1EygbyAhEBsB8ZZTcCCgAEphxWzEDiAxmBGbqVtHfT+"
        "K/mBmbgwO8+cblxbk3rv3Vl77523/56tULZ83e/B+IbvvO0SZ4rzfAZ8D2mKVnf+d//wtvPv37P3dqzz72/nveh9vfdzvGcYRMhpw3sEQo/zMz"
        "wAwKhar5KdcwOwaIZhAxCAY17V0MmBlGgKnBTAEmEBJAgKqCKGG5t8Bdu3fQ7rH9FZ59dTz/3Jf/k6/+ys+T2f5/T7TzHYs9e7TM73IDGECPPu"
        "nr9tzT//qvLeTCp+6/+xjuuucemqY1ZMrI6w3SOEDNF4yVYDCwWRh5g0GhhvD9fkbNFKq+UsSIf/vPyCRg9g1hYiBWEHzDSBYo3E3cdnJFw4N3"
        "pelbz/Pr3/3if/y1X/15Mtv/+aNN8PYX38yLHvsM6PHHzV548v/+NMu1Hzk2Tjh9+jTlnMHG0EmwWIxgdlNOcN8OE6gYyBiJuC18nHLT8BaxG0"
        "w5/iZIVj/xYAAMpgRYnH4A0IgqzXCw2cdqd6SHH7qTj6c3Fq8983t/4+u//vf+WzN7EGYwA5kZHS33O9gAZjVQpIuvPv+TpPZDO4sVDeNIYgKD"
        "AAkQGHLOUFWYCQzq0TwMgC8aGdU3ZA8oIjXwhQXUA8D4sqlvIBhBlaCikOzfT5zczahnHaIbnDx1HO9//51pj86vzn3rX/2NJ//JZ/4ucOGDZ8"
        "8+ziAC3PgQ/hT/sa0/b/kaA/3JuwACnjzjAZXsX0beHIBPJBPZEI+MzXrCMAwQERAxRCakSPGUzP27qp/YsqnIPEogjxNI1dM9AwwlIDSoCpgZ"
        "oASDB4ZkBBPAoEC8DyeGqGF/fYDTd9wG3Uz8/HMvr17/7hf/+jf/2f/CZ878Nz8Ls5cMZzfAE/b42Sf/1FqDs1v//fhhrznrr3uEzloLj9+Zm7"
        "ulLEDFCEwe6ZNCJgExQUxBMJhukMhaqg/fqyZxpKnlnpHd+2skUgy1mi24pyeweZyQmGD+ptCsHlwywMRQAVQ9cNRNxt133QPTgZ57+dzOuW/9"
        "1pnNm9+9f+/k7V/ZO/2R/3nnvj936cynfjge1skbf9iTN/jCxYvtexff6vUALp5s37v41r/uhtfFQ27jzEmcwQMAIB89e/YqPfqo/BtJA1UVou"
        "LWlBSqAqKF+3PLGKhY9JLv++JZSf+kLXxLKz1NLDtDxV0HM9xCqMFUoVziCncfHiEwzIAsgmEYYGbImw2wGHDnXXdisVjhldde39m89vV/dzq/"
        "/JHXv/V7PzKJTjQmAwyWBaYEYo8zTMJQmblrOcwgMtXv0cBx/5Gt9GYOgHLyZ6CGlBhEDDPt/k41HnJ3CSQQtIa3DajJBgw0AMyYNGHNS+zd9f"
        "B3zvx7f/vvm9mrAC4Qkf6JbgAeGMwEFfGbZkBk4xE8DFkNxAwKcy7ZQaFi6uvHYYaqgs3mQWE8CCKKWMIfLhFBTaEEdxDxdTVxxJEZ4UXAPPrv"
        "HQi333YCJ08ew4WLV7He5GPZ9MfKfZgZVFGhAuYUX1OYeLbhH6zFKQiLRsaxFwuIRfUzbB8YThwGmuLjcyxs6uIfc8zDAishrs/DKDYMJT8oBG"
        "w2a2x0g6uvf23/c7/0mR++6+Ef+f2P/4f/9c8//viZF888elZvxR3cmgWo+btCsoATgaAF9/NwLws4TmlKPHswalbxAQeMSiRK8WH90ZSAsDxz"
        "AwJfQDuZ3UO3AI9gBDUPOj1NFDAn3HbbcagC2Upgql1Mhe4eFVROdwc4qcqW1YrPa/HZiSNeSY5ZbGFQRORxjAFm/l4pDgEiICbPd+tP+aa3eB"
        "+GEYF4cOtIhPVmwoULl3eee+XcD1z47hc+9If/9O9dOXPm8Z9+9AxN9jiU6OY2wS1tAMSpNBP/N3OAPYHom/tkmHgEbworaZ0AiRC5vD9ejads"
        "6rscFGaUCKK+IeL8QKNGQGGi1dyxlLjA3UZsEnMrVRbGcq4P1QBIoJAMDlDC6iZQixhbLSxRWKYtWFHN/N7IMxSQIqtGDMPoo163gLmebCKCZm"
        "0HgwgEt6pQAjEBzF4fyY6FDJwgUH9XYoxLxn333QUw4YWXXt09//yXvv+lpz7/wccff/xp0KPvLQ5QX8zl4PnKkVr9IyIeI2wmqChM22knYqTk"
        "5lQtfLrFH1V4MimYJGMSwSSTP3g1iAqyCkQyVAQ5Z4gqsmSIZqhuIDZBdI0sa+S8geoEQP2EmvjdUvlvi7+7/1aNuEXj52LBi0uI15j6z4hkQP"
        "3ePfWd4vt+j6YZpgKzHLURf03OU2AjExQCkP8xEqhlGBTMBrWMKW8waQYlApLCICA4cHJt/yoAxv7BPu666zRuP70Dnq7+hT/+wq/+HeAMP3oG"
        "bDdZ5xnwDspHbAaIul9Tg1ZfyPWUgR0VlEB7/EQm9+MGWPh1FNeoAMzPu3YpH0cgCIsMIXBk6+7HYCDz+yFK8X5h0olAqn6yze8VTGBOUKMAoj"
        "g+jy88ESFXhCo2Mdh/K4WJ13AhVKyfgdjdEVP4b/hnaD+LsFgMA5DVwByFT0sOfYOAtPD35QQjAyDI8fkNwGrnmLthUbAxTpw8Za9durDE5VeP"
        "/0kGgWRGZAJoMojGByppHqM+TMGITR6RLUF4hHECDQMUKUAef0AKCZ/sgR8ZRVxUYgKKh6PVd5aTCXIf3P4OoIkIMK5BJ5mBA0dQc1xBHaQEaS"
        "ScYfINHr8QR6xBkQ0Uv8/+fiXrrrGPxcYooYJ4bMBcIg0KPx6VUQKIGcYGiIGUgMTVlZLnt7CNgkmxWhiGNGGIIF8kg0AYxxE5T1gtFlgm4GC6"
        "QgDoDM4cgii80w1gwCOP+YEjIiMYLJunTOR+Wsn8oYMxyRI2ngTGk9DhGDLvwoY90GIXzKOfcvOsIcUHcggY1Zd7amYgKMhKYBXpp7KfsDiNjh"
        "UQYNqCSQvkkeJnzTcRhQWg4CxQDUEdZXRz7BbIXblGYGY1bgFRxCvkroPc2lCJ4jl+1qxuGJqFlYSU/DNyxDwGRBBYsBM3k6SGgQwqF3CwOY+F"
        "XMYSGYYDpDRANxLZloFUoDYBgJ155OxN497DzZSCPvtZwmOPvflju7snPnVeMywZEUchRxTEAzIGHOAk8uo+6HgHcjoGLI9jSisoLwFawMDVZB"
        "r8A4Lg0aE/BX9EiSDxYDgAXE8PAeV4QCjBJ2pwWFPHSCVRs4P4GvvimWY31ZGnl4je91dLPw2+iAFRdmvINTOMmBeUELk9QObIc44XcZj8+tmZ"
        "eruKHs5jN2UgBgZKyDoBcg3T1RexvvQ00nAZaQDWB1cAAcZhCYVAZbLVzs7Hz3/9H/3k6cfsN+2zdFObYLhJ0ohifeXHx8XyR1U2KqOSBb6vqh"
        "g4YZIBsroTtz3048jD+7CmJYbVHmgYYBhgvmOg5tE5SvAd0bRhnreYRcQZkTUx1aqhRByipgEi2QxfLGbXv6JubsMVZHVsYuAxrEP8/nArSlFs"
        "KjA1RZoZHAYLHEAjLhGysAgaKaqjmJ76+WYwRCyDPoO14s9mIBO5GURKbWMyE0a6hEtPZ1w5/zXsDYpEjMnEN7cq5byxJadP5isHnwbwm/gMyD"
        "779hDxTWyAx0oKYEbk8ZgaqfqNAYRJFVkZaXkCJ+58ELK4C2m1C9DiTw3G3jJqVPDFIgcv8QIHg6mlSOQmOjhpVsx6T2+rJ2ResekO9Xty74Tb"
        "sbj/e/DKG09jmvaxYsLACVl8Q6fEJpYwFVTqJm/g1oJAD7ONFBARMDv8KpGyERiiCWsBlqYAJs8UIhgjLiBLlH2jUlhsQLEExWQb0OXoVH2pZx"
        "yGRjRsK+LfKyAS1d9T/LZCIXkDRAReMhGYOXpSVlcUmjii9naOrEPsEK7Gir0x8e+j0Zus+okORWo4FoB0aAnW8ZCAv5FgdoDFYgfACAMjqz/3"
        "xO6Dcs5gUUpMI4AlnjyzJjqr74ELeAzAZyP4cgxbkaPKl70cjAFqjr55eueBHaUEI8FAyReQtObWiMCn1A7KghMxrFUPKszaHhgXGGn+zKJWwA"
        "Z3yF3ZCUbIMmFgj5pBhnHh+TloAnQCckZ11OZZDYKkWgI9Z7lSBwfGv8GRdhZTEOwW6qBMpAYtU1l42jqm7e+ArCKrYCABenAZiQSLYYBN7IFy"
        "wPCLRKx6zXZ3dv4KDs59/df+1t/6v3D27LX3HAdgjc+gfmLFDCl5ri3T1D92/xD+/COSL8FYKhTRisHPuYeMuXHtD4fOC0k9cSGCQ9X5KcuyCf"
        "Rt39nm+So251/Eay9+G2+eewGSD4CsEDWITkgpRQbRAKFq8omgZBBVsFFN8UptoGxYKcFpDWC58hxBhmwl9VXPjMi5kom8umowjMMAwNHARAq6"
        "+jzS9BqujBuwHNQ9aJNACcjTZTr34pMPYff2n/70j37UzOwXiejae7gBCAapCJoqNZMNg9oEkQk8EkwUoOTED1igP3CLQX3hxIM75j5IpFkgBj"
        "SaGM2ceuABNfiLLILck2t1Dww2AacMvfwinvvqv8B3n/oCbLqKNCQQpwja4l4To5iAAgV7mutYgencAlA9/KXw5fgFscO8iMUum9ssyJGRqhLa"
        "exRofUwJl0QgOWNYDDDZYGc0TLrGtXyAoQSpANgYvHMctt7g5Wc+j2ee/toDx+94+Gc+8oM/ATP7JSK6+h5sAIdCVZ2oIZKBNDjZ06zCv5XQCa"
        "untFjTgmShq6CVgkt7QBRr29K3bQuBQ96jmlvMfa3F5mQcYHPxBXzxN34Rl176I9x+asSx23Zwx933YO/ESSyWC6SSFsaJzTm7G6ubkDp0cO6i"
        "rrdiEU/UWkBPf2vxRPl8aStaK1zJYRixmdYYkhNfzCSAL631ChaPa6aDqzj3yit49dXzuHL+yfu//C/P/8wHL1+Gmf0yEV1+d1lAqe2bQkQi59"
        "WGkBVgJKhhw3IR0Gb4bVNYBGclnJsBLNblw6CZmS8BHeH6/Jm0ZIteU0icvFIZqZ/IBIYA8gae+u1fxoUXvoL33XUbHvq+D+P0/fcDixSeRmLT"
        "aLUaA7qwnrkFm5TeOrwu98wOUPUYR3uPLi44NPG2upFXpSRN7PUDBLlCwh9LxmAZg53EA/fejTvOXaBvffWP6PVzz9/32ne+8tN7p973LQC//e"
        "4tgInTvQII8byXKlnT7ZiCWb1w0T0kPykpHnCgJyUCJnSnPbYIYXbCqsntnyEVF4CakqopOHnskHPGgA2GcY1Xn/g8Xnjmi7jr9DE8/AN/Bqfu"
        "vw8mGXpwDaobt2IlvugIGoXP3EgbATpZ0Nw7UKj6JglMwSOBCICtkvlKdtBjA30saJHAcD0YXoF1EMuzLzUBU6mVZ7B5PcRA2D024sOPPGTjE8"
        "/g+Ve/eeqVp29fvDtauBlh/xlS3UBUIOSFiDSMzsjJ4h84C/JmH7QUUBakpFF0EV/4YuatWIXuwwdoE9gwriPxFkTPuMKnVj90OS0OGqkJcp4w"
        "poTEgqvPfxl/9Af/D247tYMPfPT7cOqDD0L2L0E212C2BluufACOsnfZABxgTMkqlQik/uCKQ2NDI4io1WAwUemPiGC2bHRQLGggjlFtpBmB3d"
        "NACjBMdaoxiob7sfhZNoHAy+xeNxyxc3wPJ0+foHMXXx0PLj7z71y8+OQfnjz5yPl3sAE+SkRkdukp1Sz+ocMcGpHX20mhmgGbkAgYkgEpI7FX"
        "XBQFi4/qPmU/GTXymUFk3QO4vovNSGqHUXGsHjdozc1VNhhHBfM+rrz0DfzRb/8TsFzBvR/+MO743o9Arl5Cln1A9gGdImt0Vg6ZedEmrEvBC2"
        "pew1bh5eK26sKZwlLf4tTQJ9WCOjrHILEH1JUjELUPK8WlKP1SgFHOrZFACrXLgLTVRk3BBKhuYPtMJ47v4dgKO5v1wX96+dk//g0Av3dLG8DM"
        "iB4je+nZZ38IK/vRcYCROocvq2GQIGUEETRRxqjXkPIlwEaADgAevKLHaZaXF3pVBdRBHSzaGkNbatzlypbj57lCexUYUsFoE/L+JVx47Rt46v"
        "P/DNcuPI/7P/AA7v7I90NVoXIA21zBYsGQKZKUwCQ0upAk6OYFn6egQ1Uqmmll8TTAqSxYBwZtRX9q6rB2WLmeR8iKynSGpS0OgzfZFNKMhSVR"
        "1VkjLcjxAdUJy0XCwIaD6WBAFrplF+AxyObjOP/Ez1565ulPX3ntSVoNQikNmLKCaINJnBCqGDHJK3j2K78OWp6AEcGwcCPKjJQSeIh0CzwL8G"
        "pEDZoFSSUlqgFVpYRZfT2R9wtyoiBnZogKrl15A2+88m0c7F/A3ffdjw9+/8ex2FlCrr0JydfcSuUJiZv7gFl9lmjl/ohPUBlONRyN4gTFqUa8"
        "hpDcksAqmFc4lPW1cVrRlZMNGvwB8udnOWodwbquZFuKW7aauUazBVQFWQTLxIAaJSWYyLHl3olHr5h95xjRyzdvAd787sde+epXf+65p37305"
        "df+ybla+eIdMKlDTBdPgBzNGpZQhoMk76O85deBzAgAxjSAioE5sFNFREopVlq5M+x1O27h06AWqm/9zl93y7aqFrMjjmoCtJgSMOA47u7eOjh"
        "j+LUBz6E5ckTsIML0OkaEgmGgaFZ/Wdi8anLQKzlLx35swLTNdOsfbAd+7n+e8YjC26Bcf1MdZPUE60g8fQQnDzDgVYENejYdSP4s4dnBhYHAE"
        "6hJ1CwqJSGYdgddnb/o2mz+YcAbm4DmBk//f/9b49896nf+/H1tVdxzz130qkPPYhhwRjGEePASJw8h2cG0eingdkNIaVqVokGfyjUp0PmgEqc"
        "IEeDOgcQtf8aJ1RT2R4EtPl93ziBPyRyi7NcYrV3DBhH2MElWN4H2QaJAJXcUslg6xqsujOiYlGiellIIBrcvWAiFU4hzdqbtVqnwqOsOUVxBw"
        "FWlSi/kkHQIvsZttFtfiqcSC5WQQO95ka4IUPOE0QNw2oJ5qXpdAsu4Kv/4n/9wVee+NzfWY2b8Qd+7JN8+qEPE/PST3NKLS+uwQ63iIe4+Wzr"
        "k2mL2n8Jorjm3DC9Dva9Xslgi+lWgQZpD8gCbw+dAp0OoPuXQboPm/YBmwAOtm8QMWta16WbpZ7k7FxptK8u6LNKKA2SCHLDLchAJvFEyqkte9"
        "ca85m4qwwHPMxWC06VHh7ZhlWOAVWWVHELWTXYxhJcjYws6gdQQZimm9sAZjb8y//zv/qeRPKJB7/ve/muD3+UMCx9cbNESjYFeCIdbX4u7EAV"
        "Lk3xOqukUk/hrO+48E1VWDY2yw/D1HVuoPwui6zCWpnWowKB6ASVCWRrmG5gtPFgkb2eT12eTx1jv28KMVPHWiRa2bnQ0ToEkJzgyoF5mgk4uu"
        "HISom5BHA9SknRQ+HvKSJVN4FrXYqaroI1ynphUlek1VrPBAd5Josgg7C72vV0/GaDwOe/9o+/78rFcz91x95qdc/7P8AYRtL1vtOmimkKRq/D"
        "rNqtTQBCxgFoWHd6vBxbU7cOqwdTGJHwxdRFtiXX3uJmF+68htnl+nAdsydVqG7AFKQSckNfUiwrwVRB/s1mkLSq1sYUjmpjTUaso4FFrGJhUd"
        "hKd1FwFkMtpc95e4Cr/c4GlWt0TzdQrP2Misw6inqMrLoTY0jOyGoYl3vAMBYxprffALq+fDyRPLzYWaQxMWz/ShRBJhAZUhVx6JCzGqFqrc0z"
        "YdYRZJECJar8qNj9zqM3aQ+nMIFT3yVjhyCu5sTJ4iFUFExWiR8l0i6ZRfXr1k5eW9y2+MW99x1L9TPERii9kaTdhu6wAR6opm9mWwFsRI+8XT"
        "/ouqO53Aeoy5hsXgOJglLdXGpBXFZMU0bOhGG5ByNgulkXMFgyEYWYeR3aDmCqGJiCIiUd27XYOQ0ihjWseosQWaHbGsFSAzPqg+3xfgGUPQoW"
        "D3qYUnUFzSQWWjgwcMnqtBJMe5hWY/HBHAvfCk+Vo1D6zNAW1lOzzh3F5tQstdWNKiQYrGSy+rPV3Vh3UGqRrKGNjRtBzU1ttdBRt1lqo4lqRS"
        "QpUhQTgyFhWKygUkXWbmIDrI4ZDUuoXnXTygwTaZ1BJMHEpZlfauY3bgZdSxw8cqXSMILWkVN77SJTaB9YG28vJV9klVkswKxVP6DmyynkZWAR"
        "fgTsqkCiHqTBHJ5VQwmVra9Ekrrrqs0uqN0/XvnUiHs7ingUqipEbNqZ/w4DM5vhHlHRcHo6zU9+7aKqvZXtmZd/U9eXmLNCQFisjoHSQJSvrz"
        "zxIQHgydXJ0z+8XB1bZFGsr10l5Fzzc0pcOTmVEmXanaAwXYRZCmdF2aNTOEA17dJBv91DIupIFq2vj+DlUGJ1bQETcNJKBaupGhSkLlrlIE5D"
        "1epmNWnpmel1pV8i7ehpDXU0y10PYyt9l88E7Rc9YpCtErZtBXblWWlYn1KcalZjToqpPztLjjw1VFHkjcB0AA07Gyi+MAnefFsLsLn62oNpuf"
        "ufp8XieL6y5mmasBwX0PW+EyVEZycHEHA1/daaI7TPk1Hza4uTzuyVLYRyiP+0zEsB5YOpwSEDP9GOpEUPUSlDi9R4o4ZSYf6ZWvXQKuwbm6A0"
        "gHS07RmfoIhb1cebq7UqFUiKTQfj2hLn5l87YJjq5vS0kzrcBIC4y7Ri2ru4ZRYfbFUm/WMGsghv3OU0wsiwmSakcVeXq+OXd4fxF07+wsnvvu"
        "0GmLBgo3G5WO7S5pJgOlgDIi146neaSYuMa8Tb+dOwDu5XY2dGmmLqN2wz04da/CgmscYJkT+X4BClcKJa2by0zQsxc1StLmbp+mknKNjq8wdc"
        "W9FQy801pihUt3rf4d1LrQBOWbdS9S5odvQdtGJfWA3Mm09pu2W+fqZWKa1UuaCSQUvbW6PZb6YMFTHQAAyj2XKxwWev1w84pDl0fBnEv7qzu3"
        "dtWmfb7B90i031VM+aLLvybIv6rTF1OxNGHesHtf8fNTCESQR1YT3YogLnRBSV0qgZJdTgJZSTRvBKHqHxE1pxjgIf0nATzeRDrTYK94GpoZFY"
        "1RSmHm+wcS2/QqMHUEu7WYctBCWMQySLjCrejw6CrpuwPket1DhS7f4AFF1OVoNnreVhJ+cAMk2YJkEaF6C0AlYrvanu4GPHjr08DIuzO6tT13"
        "STbbN/YAitH9fyKf5cK+kRXTdOVQTh6MRh1O4YikWuZtE8ezCR1sQRIEaJoLwjVhy6VWk+1zyn5wiAOGQRWsoY96Xo2sDQpWPWMYvUu2tI60O1"
        "SKlYFRwPnNQ3F1PHVjL16iBczMEreNJZksAeguFDrW4TC9ziGlPx3wdvRKHQT6LSeAtvGWeq/NSKLFIAsKVPMmdBFgMvdsHDDrB/K4SQYQeL5R"
        "6ghM3mAJDJSQlc/F6zANX3l7Yuoln3rufcLWMgQihwtCqZL4xUMYByMinq8SYCEIfv1ijRxhPQgv5aFzA6NEuG2vJVfw+pC9Val8iSRj+gNb2D"
        "kodTCeyoKzmjFns0IOxsqLy+AkgZFXej6JKeOeZSlVWpu18vnVtgGrV6il5FhACVeTcVBGLAaPAMQIBxsQdLI/ItMYLGHRtXe6AhueaOZG9WjJ"
        "sxc0tQxKBQzFkP2YdmDkWhom6MArAAMNaGZMWD1zhVnsbFRmFCKn63z5sLuFPCLJuLPbQKTTFDht4LmilMvZScDC5GWRpP0T/wFkC6u9FWxlVr"
        "RZytok2Jh8iiqEUt8/FUTRxL0Ab3loKWWbCnS6ka0aLeuSWbUQgDOIuDlnOGZMNquQPj8VAM4MY4wDAgLUYIGFMWl0hJLs8GtrYw6BomtoCKao"
        "JBs8i1T2cYCRokR6sBjrbGy9r4qfEMbEuwhhp13HBIp1DHyLWi/UNzwkMUZkhQJWtLX1/xw7Vrt/rarlDT1RAqc60ijtZZOdt6PlqDx1INrbED"
        "U6XJW0+O7QtXHS28wM+9lBHEgSAed8Fpcat9ASPGxR7SuItNzpjWayx3Vx6dawnINWjNcVYEtZmypHYRcjcCBZXc3AkPKqVlS7roq8m2qBk4GE"
        "i9zKiqF17ag53b11mfTcHsxVr71pyI6ABThLKzPD1iFMDbsKjrBSSzLoKnrnmEOv6CNV5ARwYu8LDn+1Jw3y0OYikxt5hGLc94g1XHyDTclSOf"
        "KoLNtAYxYbHag/Hqxt7+sC9mADQsMC5WyOt95HXGcqf7sFSiV6rNlBQFD7N5H8GM1KkNGKIoFvWl4r6UaiX6LbkUXS9ZV/P5G3MaZuAMQa/j8N"
        "PW5pl9j6hhFVyk43gmPlxLw2ZbLOjOKpTiTk0nrfZDcNC61GwLHLIQ2J73T1inrEpEUSQrqmpA4tHp8FmgZkjjCsoJ+znf/AaY8gROA1a7x7Fe"
        "X8GUBeAEmybQkHz3hpZNbWig7RPZLXzBtyOoK76Zw+xruBQurWRa6gZ9Ry7VDUWzB0WziLzXDShtfFrNljOXCVoFJh1zbYWmvgBUsQSzaOmi2c"
        "JQ18g6g207VrGLP7WqH0VGYOpEUC2yOz3KR11BSmcFiLBq0vCO8nvCypWOrc0kEBBWq104P/nwRga+oQXgAcvd41hvBHm97nyrVHZrX5CocG5t"
        "hrRKapyb00PF5zqfjMa6owbQlBLo4f0KOt923alR1et0CLlKzlsP+s3h1a6vrxSNqt+lvou3a3adYffOlK7aEgawFmukFfXs78tmAaLWjWMdG2"
        "q7KljdQ+VKav1vohFpsRQk/ub66ubSzccAE0C8wGp1AjmrlxELgUOKPEsCF7EGNFWNeUePdSxgT5kcBeQqCVt3IUcgFKBOIWU45FreogsgS9dN"
        "DdK0i949syejWlouJ6eRJ9AFYVaDT9pyAVLIYgU23irHUkjCmHQUr76AE1iEE0IbPUwpUtIw384aj2BO4zmZVrdZtZGJG2jUHSgyT5dpHJBzxi"
        "RmSIPSYrk/rHb+p9//rf/3G7fgAjJ2aLBxtQdTIB+sW5EGHTFRDUwRVFUKN82i3gITE4XKqFoNuvoMlpRm0iw9F6w/Ye1HtOrqWbRS15azAvYU"
        "WddSR9DYUL0L6RnI6BMaqoSXntZVfX4siOfqzos0kUMCtFY3sc5KFEadqm5Zn3ZYqLQHFS3moK3TVu9j/YyxrUUMWRWL5QrjuLJR6cqjN9ATHm"
        "5AvyMeEo2LJYAEXWdg8oXW+OVcgSDUCL+pZnXMmwoLa6sW1vCrS49UoyjU0bRL16wxKPVl0WIWeyEY34RFhp6MvEUL2rX12YynbxU7p67GvhUo"
        "WitnU8ftLyS9chIVhmRFQLLJy5Qqam/ercNLrCOm9J+PClW84CelyFTvr6pqNeJNUO5FJkybjGG5RBp3kJFuGCkfGgNcXa9fROJfHxfHN4pk68"
        "0BIOIIlyq4lFAjG0CHnsEaOaPp/lDF7WvEXBbCOsFodalWqv4t/DvZzKUUFqwLTmZ/OIaZ3i64QLNWBR7RJYDWkTFmHb4dOQQ9iycQwSocGb5f"
        "pFgieF+/Naaw9dhIDz+owXIRnrSG96NjGBe6Oio7teISDVhrfYyGFiuoKCYxDIsd8DDihjDgjTbAQ/fe+ywx/TKvjq2JB5umjdUmiBppO+fOCx"
        "PacOta9Qr9u077r9HHWiXNyiyBgnqVr0WRg6IQ5EFVX8Bx3F1CYZO01FY66ZkIDlUEOkljy0ZGss2sqeLU1ogaPRVMo8PZgqtfeH9l03IRylRp"
        "7WPo5XBLDSNw/kqaocpqarWUxvfTmLtkW7xpKrWU4iKiBC1ZIMpIiz0wDW+1/jemhac0gIYleLGDLGtI3oAHhzRdWHGLsm1zQYdZ44Y1UznX22"
        "2uQGs8p/NW2ZI6MhpnsKZVzsNt/XzURebWKm2BXXBt02lt6qWlvShxV1OsVrn7FNQmCwy7aAh774BVM01bOEWDrKmymhnzWICozUb0mCr0iiqf"
        "onAiqC50H2cZugYReJwjWTBlw7jcdanZYf1OFEJYeVhhGJfYHFxCniYsd5bRFxdM2OD5+4mlQ1Iha5221oCklt5pFyjpbNM0rRzqhk9Qba8uPQ"
        "WMAUY5Mo9GSK3TyNQq374GONb7eKuwb+3JCDNeAy8Y2FIt7FgBp0ozalhA6fl4Wwweg0PRMOoqk5GFlPdgqnzEnjBdn0U5IMZbTCFnJMO84VTy"
        "BFXGYuc4iAes1+/AAkgeYGmJcbkLOciu/8MAbUI8kZpfQjcdtKpyxoNQBGu2BH2MGCTpsqmGjK1aredI1Jg0hK6CWOLKIjmj3t1p1Mm3a9H1L7"
        "0JncmEdQLhJS+ft3DVNn/Hv1pjaC06RYUzSjdZ1NVFSOYzDywH48VnI1ilpVMdh6MR0xD3RMEmf8taRLYjy9Foxo0aCdU0PCh6UQgyYwyLPYBG"
        "S28Bl95wA2QBaLHCcvcYpisb5Lzp6N3BpIFtdS41IoOGmnYv+sRwtEppmhdlutCspFsw7eo6toW0WW2R7gGpPmLv5WW4tymCJgRR0bpGI+u59k"
        "6GzU3mrvY0cPAh3QSnQiiFdsWnbsFLXNrpXFRwCSXg6xBMi8EbxaxHTURraZiu58dTiFSLIucJSoy03DOi4dJGdfOOBCLSuIPlahfrPCFvpgqE"
        "gEIEaou6VIpAJcXhyPnIdA72Fa7/dePJWsWrmLPGke+PaTejIAIs7gQoepXvGXGSmpKXacufFVI3Sd00RF2O3qW8RB3A1fgGBEBCQbTSw8O3F2"
        "zDKFq6RK6ThqkQdLEI8E3B1uIOJ8tJHbFTW8XIC0ApJWhWyMYwjjuaxr28WAy/tJnoG7c8LyCnAUwjhmEJyT67FzNG7fWFl9pGHYEVs4L7Kp3N"
        "inqz96NZ51dL4WqXDuxQMaa6KKVXX+16iLVL1fqcvKps1REyWtO8BhX32kRWGVHWkUfq5yCtYpjXAyvc5h4yXwflNgi6y0xqytkjqzEDISDqbc"
        "awiGDKCuMF07AYJqJPEOW7bz0G8KZ7jMs9iBE26030CFDzoz6cxVWu4mZ8EEJpAEGrD1TyiOvhuQkMzv9hHsoomkalNWR0QRxFKzh3J7paD20E"
        "0SJp6yPtpDUTU0Pc0HEKZ7fQVS9hNhczKV1CZHVyCmkrh/cqZ9Q1BlNFEed1CoLOAt/SOGol+whxbW5BWqGlNL3AqKVM08ZSWiovdqek/CtPXb"
        "r/qVuPAZCRaMByuQPQAMlamxx60gUV7fvZYCWaUaOLOS7ycX4ScjSJWC+INS+nUpf2FXGFGELBNlcSU2u9gXZIu1U5NX66JVJCqotvNT3saV2o"
        "yma4wXAokZa2EnQG0hxmsZo4lM5K59eRaUpkUkAl69DIohdQMiEiiGp0CGeoGNJqCR5XhmE8/x98L63fWQxATMudXfAwYH+9gWwmpIGLLn2TeZ"
        "vl/uKxMQ21X5D6YVBE4Ogobpy65KwjKlxq6nRzQhNHyrwc1x2AStcoHCgQpeoPW+rUaQ8XxnFw9dhCVaOUfIm3WrHsurJrk7ptQSAFBF15isZO"
        "9CjaRdp0zC3UVYv1aAMnQu9Iucnp9wM0u99PoQNAnYoKxzCpPGXkSTAcX4KGBdJbwMBvGQNcU34R4+J3h8WOpnFpecoxPcs6PUa6nhwaXt9Cd4"
        "+pUKPCgqjWfr2S2phKGyQZwaPr9LcuH+67aSPT4K5VnMv4GrG+a7FahO1++0I7N8n1/bANN0dgqebzEkUlZiVGYBv9gVzka+owbGn8hA6wAVll"
        "UDHH5igdSRqiD0V/iJoWUd9M2gLZ1mNoKhURzNMG0zRhWDgXcHPDMvrbbIDvueeeJwdO/5DSzrRY7Nkmi/mkq5gNbIfh8z7Dxv84L8058w3+ZG"
        "sDHppecEzgKgIJVIKt8rB9JmHYEQeXysMN099355YmU6r3ZfWUeyqos4CR4hSX5hd0opYqUkkjFV4WqfA3RGsbk9TfJYF6ei+jBfNXVUItTKI2"
        "wo3jT6i0DSKtkrkFa6C+fU1zrEGOQpjA2J9XzgI1YFztgtMKG3nnU8NsIxCkEcNihekgQza5Y8B2UWnhuRdufARNiu2IOaBMktkm6ucEeVerdj"
        "UHq80PFXevNQSdLXIfyBUJW3QC3cX/az2RnRk37XwtaoxRCBYMZw4XLr71oo7Rk1A2Yk0VzWZElZkCeM2C+ibRmEBqfSGqiWHO5iQqqv4A2tHA"
        "NGWIIjQBlirvZmCE8ahpHDGudnBwzatM/ZDFrnLeatl1kod1E7doHmSVoZHEnQRt48z54KaiMawdQ9h1hSphpLR/W5RjqROiKBYpMaS6reDjFf"
        "mNZqEr3Fzz/zL+pSqGWM0oGpTd9zVE53FxidQEJ0uQWny+m/LU2uSCaKNdzFFQzdJXqfDAV80wVDqaWwepxTfDNClECZQWQBrMjN/5BhDZYJF2"
        "MC6P4WIWZMmNg0ZtVxM6LrRKDYSqtFmVgGtzBJWaOJLPSWwPusq/Ekfzg7WmzdpkYTOBSC4QcNHrK2whLVS0YN8EU6jOBAx7wLNicRf911nIba"
        "hVDdzCtJcNXm/fqM04DhfFxBDVymzy4ZvWeiO5lZ51C/CyDidJnTwkylg6MyQeoJmQswKUbFzt2TAuH7+84T985xsAMAxJedxDNkCmTe0CMnhk"
        "WqTVjEN8ISLUIi3fFMA14MyuchCboZjfQm3WqrTRNknJm8lwnXg197x6I4ClqmtY4TGWDKXY73KqTeopnAW1ZfGsdjZ0/ZCFLdQoXbPswUpdIO"
        "4NZYAVN4tW0EZz8Kh+1o5rWCIljupjrUdQryASEwtiOmsWsZRG48VKOY1/8OA99zz3jieHEuuGwNcWiz2YkReEJEy0ECx3FSltpSs3pUUqzWql"
        "TajD9i2UMaXo63HrO9RoGZdcA2kV7ycgDd5c6aULv6nweYBKGp12Lb1rfjlSzOASINTF+w3FaEOk6sOOmCAxO/O2LjiFcWlKJO7KcoBixQAJBF"
        "L7DqFF41hqbAMpf6xtFus6iauoVTwftTrN3dVPBSKCLETKIzOnNGX9m88899wnttolbn4DfOfK9Pmd5fgPxuVxAVg3m8n8pNnhWvldUKfaSByl"
        "Nl4IGBzzI+rXCm6v1rqg+y7jKsKsM5TN0H4PuokkWkgU17GQ52mrQeL++iEYbd5QNzw0mkXbbINtCBZbndcFEjd0gWpxVcAM6m3YWtEW9A1vHQ"
        "uYqRWsCly9DTCJGHIWG8elDotdHVL6V+srV749L3PepAvwg/PAG/nNp57h5S6MRmz21+EBUiVMqpUoOcVkjBBQooK9p0YGDTWxQl4sWkPek9ch"
        "bZKBAq8WpIzbwOm+FcoFqLWqkbj6p9VRPiXSmzeDFF2hDu4xmxFCGqwcjBtlSJSuS4euqG9J7hbfqNXzi4u0yoQqvAmuzai1qEOtXV67uMrCqh"
        "XiB81K79RVAhkqhvVkSOMOFuOepXF8+pFHHjlvZkREdosxQJlkuADSCokGTJvJ59VyOmSwuNYGSmwVdhD1fJB10/3m5EvVXqeXZjOD+pNcFLFm"
        "mnkU/l1pVvqd4fFdda/0Ng7dLEIPI2yr4oeOglaymjaHGLTVFFrk8jqJu9LHV61IzUbaJJ35c/AB0tYNs7yub6HvDezmEbk1I/C4AxpHTPL2U+"
        "veVi5eEpAWK6Rhibx+EzYJMCT3u9xOCncIoUe4PiJVO557HQRnMttoVX1je9OUE8KDVyPR+uUrbz84ia5Irj5wslF7rm/30oYq1oSFWjNLzcdn"
        "JpZjGBhH4FUyE5uXZfvZxuEWiMJf9+1tM1WyRh8TVQxdtzWXVJpaJ/J1jbFwt2mjT1ud1LA3rsDj4r0aHTsiLZwaNgWxMhVvZDpXbg2IMnQiW+"
        "RahjlUulUnh3ZIV852yVnVF9hmIBQCIy9rLY1XaE27VwuBozKQuu5j6olBfecvXdfJTDSvbM5Lua13T0SayOSMMVW4f3NJmF4Ee0gcQaBjGmpN"
        "EV0pkNWZlHsjj6h6A48YwMsdDMN7tAEmSaBxiXG1i+nihLzeYLG3avy04ueCQSM6hYuIgQixQ2sIQ61MW5i5XBaAuvmbVlI+LcKk3chg7dKlUl"
        "fgjmNhXXk2Ko8FVuXG2asdQ7Uo0wQjVXMbYRuTzqirV1S2dl9BzdLxIQIh7Hr665QROqQRtXAGkbzp1qKuUrCMgIv93qi7B6qxhh+4AWm5A6KE"
        "PMl7sAFUwGllw3IHm6yVResogcbYM4uIv8nEMIqMKzoVUcwKSX0JtFCmtCKLQaDkXh3T5vqCwQlo/fwd86evOdBWZmGtO1dVZrq725aIupK0Bp"
        "DDXbUO6EUedSY4VbuQAqYWa8FutRCqW1oENusjmHVYW4sLZmKHkatqdoUQHlYAjxCZ3v0GEFEaxh1aLndxVRRTnmZy6MX/KrcHXzgA1DGDDdud"
        "4j3w0i2YaqOCks1Ks1aqi52QJNUefK6pU1X8t26un7VAr2+VpQ5kKSXeWktAo7NZzBaAKYQ6oQlrHUZN+IGa0FXJ35mg5Eons6C2oKFoSinW1S"
        "Sui8tnkrIRoKahCkOCBgzLPVAa7eAmLADfeFqIP4mc6UvDsPxcWuxBVW19sIFlCYTDmm5ggDWmAQqVYsWMoEF9r2gnsOjQTZU9KQMYSOeSK7Uz"
        "x2Vm1QKINgeUHJkr8RfNTlQjsrjaVu2oLeraaALYVdSyNG9EX0Itykg0bWovZY56Lz5b0ZpKaB141aqSpapYqWjd37Y1taxhGlprEm3UbiGkup"
        "tkXmAxHkNKCzt0LvGtAEFmRnff/f6vjcPyNzntwIxskydr3Pa4adG62JUqFugflWFJlRM3N99eMAk/3LU7tS2vrbOmYxgb5pAyIlCkMnvHusbL"
        "qq/bNVGozXh9td4+Y6VRB2K5dWAuE1BQa/FFDs5BolQjdMTYe8eQpNYtqPpsuZ7xTK0+0G/cxjJq9z1QahiGcdD4FkbLPSyG8Z/qtPz9/jC/47"
        "FxkhIvdnbAzMgbqYGHIYWCpxdtSlqGjqvWhfKRI1vQl0qZ3TqdH6uEUK+QNd9dpFM0lMLYus1Qijs5iCJdp85sJGwD0bcIIuLzjGP4BFFqpruD"
        "hWvU3VuwqiAeJrymqfM6RtlAMFcFMaJZX2J5U6br2czYQlx7fYLEHIZYvA4wDIZxF2D63QcffN833woEuukNkAa2cbEChgWmPEW065p5PrTqcD"
        "nzXv3Sulaq1kLdBWX9w+1SHOugSdcFikELFiLQqQ/6eDbnr41X2XIlXfNFXbxe7Do22CwIDE2jMo6lShnFqZWweKkod9fYogtGqxvAXImcqFNG"
        "7cC0wyDn7nNNqmCkRnBVgNLCZWE08XuEAwCSx0CXdnD1YAMVxZgIol4ezioYCt2rzt3p4MqyGSQ4ecWfzwo11s3RacofMx2gIkJUfjb6BYsEW0"
        "ufmh+VXlK9uC2Jhbcw22ywnOOeuWKVRZxaNfr/WnszLFtlK5cCKHVCU9pPr7EG/ghi3JyiUejKnAPmGfFjm9hKAQZ7NuITUr07aPA6wJTBwwo8"
        "7gA82M2s7U3tkiwThnGFNO4iTwwyr0onZkzTBFMfp1J2/qxkSx0jiOa9g9TNFdrudlHtmjTM+e5a6FrBTezfk7ilZtuyLr3/RIwBTkxIA+p0Ey"
        "I+5B5yqIDmSr+yQ+6773fQWe9EUwYtqcf286Fotq00eVjHlmpWonVL+WuZh0q+mcSD8s0kGHeOgxfHsdaE98wCTDnTYnWMlqtTuHbhPK5euYLb"
        "bj+OabPGcuETwfbX+1gtFnVC5kyto5ZJdQaXVnVw4yBpbInpNym9uqAwn1amNrXXBzejzONrTQHxJtpp+FPRKvCTWNJZq7Jz846nttbBZI7Xez"
        "8eNd9tXWMrzcfCzcqKPcWctKmTBgrikTx1o3caAbSgrymNmES8AAdDWgw4/+Zl7E+KndUJGnZPYq1vXwe4aQswbeiVYXH8hcXenbh6dcK0nmAb"
        "70bdHKy9Vs8x9Mi2Jde09sJ5lIxG+aY2JQtVA8cqKMSBvfM24Nz5Se04h0SElOYnubx/P6MnBeu4V+wsokxFwGl7NEvfmVZfW0Qb9cZdS9VKFA"
        "nbEr8EO9opbdFUo21yNDN3gzRahmFEmCTX+0hpAZ2ANy+uoXwCx267H8PyxAubTX7lXW8AIjIz0NeeeOPXeDz2j1anPojl7ml75dkXceXKPhbL"
        "Y1iNK1hWDFUcwVPDrBPE/MFmEWSJsS8qPmRKxWXoi0CyhSizCjgCqpoba2vbUhPvup1RvcsQKEUuyN62Iki5NwNcUoKR4aoeFExcM6lDJWrLl7"
        "L/sSCTKEW3zqzpzbujiLuCTdv8/lGdsq5183oFT8p7CYWkLEOMnFBtgKjzEjTH8ClK0e7OGIYRDMbrr17C5asD0okH7NidDyMT/9ITT7z+a76H"
        "yd6lC/gM/aW/9LGrF1757pXjd3+IVs8/YG+efxL87Mt4vwn29pZYLHYCjBAMUSnshfsteHI+mylVk+jtfMWUaRWgpcOIFTxEZW1LRKpmChFAMs"
        "2h5/iYBTHrLQN3qKD7YVQLROA6l7eKV81AGp1N6yrNLjxY1yLRUE06DPsni5lIBCS9Ll6ZiWZ3WIMYMGVB3hBef+MSXj63xnq83+5+8FPYveOD"
        "fOVA9//iX/zBa8BnCPjsu90AjwH4LK7pQOOJ++iOhz9pL+5ftNfeeI6uXPljvO+O0zhx8oRPAxu8cEKlDcz6DdARMepkC3YRxzLksSBzhQvHEU"
        "2btJbuAINmzB20LiLtuHbN16KbvtVm/3BU3CpA0wsxdIwk6+v/RLP5xfPpIj47iCVKtWx1ICWju6dQLNEirwOO0rH3/yt0PiS1F8UWwaSCSQyv"
        "n9/H5X0Cdh7A6Q/8WZx++M/RAXa/zsxfw2MgPPYeBYFmRi+88PIXkBZfuv2Bj32c02jnvvMlOrj4PP74hTfAL17GYiSMY3LOIKK/nXpqePE4gY"
        "LV0ag0nwdIc8m5KpRY5giETxXJzoLR4B12lGu1Tr6WqBOELIMWpdUJtjSmyz33EmHWzTKs9DVy329lfnIn9UJWlE6t1ZyDSOKSuqXUaz4fudQ9"
        "ALA5cdQoOJDElUCj5hqLYMa1DTDu3ovlnffi9vsfwfH7/gz2sUtk42984P33/fpjAB57m9N/Q6LgdU7AjB8D+KVXXvsf1+trP8W2b3T1HF8+9w"
        "yuvfkCbLpEOl0FpgkpDVURtLRX10oXUq+YDMyYN8Ul0DwCt741z+r3UTZFydvVy8QlxbZgylodyGhtxAr63r+ggXYDn9uhnv3yhsJZg7msS/N6"
        "jcOinFrFnQs6SdTx/7j1JXQHoGYB1sauGRWdooS02AGvbsPy5L04/r6HTZensLYFFotjf7haHf+7d3/zq/8cP/ET8nb+/6YtwGPw/ZTFPjcuj/"
        "3ZaZ0+RTsst33wdjp570do/9oF6MEaKYFUpOP3t5SoduNie9plK9laVynaPpmgeX9B0fetzdTa20z0k6uqdbA675datNGleto1k84LVdSwCuai"
        "3VhHwlInTlVInbUlqRvlYh0PkaJlXUNfqQ2B8hF5pbdyiMhfyCekq7qAV1ruGS1OYD8nE1vqsFrxsFr+wd133vYbZ3/nnD1KN3W2b84CFDeAx0"
        "Av/2dv/phN649tRP72erP5qEvH2GiTMgHIlltpl6wycBKnbiR7+NiIEzzHpw4BdBfSauCoI+EaMNIgVrOe6tmmk7XJXQWV467dOzj1BLJuBEgp"
        "5jAk+I++kGzmZNjocSxInlV9QkBZIoVNmGuFx2up0wkMmVlEZZM6C1EnqUYbO3GKkj8HqzosGi8EoLxcrpDG8cur1fAzzz5z6nc+8QkIEel7ug"
        "HKJvDU0Pill8796Dpv7j3IegcD/4Wp3G9mK1Gl0nRRu15KpaxQpyJVUvJULwUE6mmOdgGbF2msCWNVeXQXkGy1BdqSh9FSZUQ3QU5QK6SlQ6nV"
        "qFtfFnVBSSlglRhGy7haDg3ELe2A2s1TBkYVyngtXVslyxDHeJiu96/qCDFFE6iB01CtHVICMxkRHTClbw+JfyEN4yUInr3v/7j9X+Mx2M2Y/n"
        "e0AbY3Qvx7+e2XXvrhJPaDRvRTMJwItcbQX4j5vHWEKje1FWqybkZB6YqomKj0H3jaaMHeSZQa8YI4Oogp1DS0qxDqHO6wNu/Qm0qMmMmMaZeI"
        "FWYHFdePCWl18EWFFalS391SMWbDA9DkWisied2wY+qZHe1+ac6mbkJS3dwAA8BsxjhPTH9/gfTEC3fd/sVPEk14hxfh3V3107z8su3ZcPERVR"
        "kJmTrhcQDADrYUS3MXgWRgGoAdDMhvoWs54ZAB2PkmI5nyulz/k1bDoGvJf52ML4xJPrcWScPQiiiH/r63eM9ZVHXYfc1ePwBDvu7H5280AphQ"
        "tD4zBgyAiaRNziefeOAB2sfR9e6uZ8+du/fFFy/dcfQkjq6j6+g6uo6uo+voOrqOrqPr6Dq6jq6j6+g6uo6uo+voOrqOrqPr6Dq6jq6j6+j6t+"
        "v6/wHBO93uMv9hygAAAABJRU5ErkJggg=="
    ),
    "gravador": (
        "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"
    ),
    "sistema": (
        "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAABvK0lEQVR42u29d7zd11nm+13lV3Y5Vb1Lllxky45r3GLHjtMhlGTiDOUyFwih3A"
        "kMzAwMCcE2EA/cywQCJASYUJMB7DQCKaS69xJZsiRLLupdp+7yK6vcP9ba+8jBSQyTIcyQ/fnoo3K2ztl7r7Xe9b7P+zzPC99+fPvx7ce3H99+"
        "fPvx7ce/xof4Vv5w7734nT/+zOKj+48s6VQdNm06k2uuufDExWetPPE1ni9/548+tHLqRGcUUhpN7S/Z8rLDr3rVxtmv8Xz9m7/7F2uOnppupM"
        "DIyLj5wRt/6MDataL/Qs/f7X326Q98dO2B/YcSpZRoNBr+e974+t6F5yw/IISwX/38Bx54YHTrzoMr9+49IZWyYmzJUn/lS8+fufric44IIfxX"
        "P/+RXbsWP/zws0v3P72PNIU0TTlz3YoTb37z606+0PP/OR76W7v4ty/evX3fT+at9g+MjIz5nTt3iv3PPv0Xh+b8B1aNipOnb1Tvvbz51z+w5s"
        "jRqXcKra4bH19iTx06Xh04+Nf/bfuxYx/dsmxZ56u+f/of3/Xfziu69a9kzfbZop37A8ePnPr9v/i9m/bv9/d89Sbw3svfeP+fn/HUzuc+sHzp"
        "6uV5JuXs7Ax/9IcffPR973nnT910001zt9xyizn9/3zwrz7z0rmZ/m+uX78x90rJZ597Vu54cudHrr74l3/5zW9+s7399tsd4AHpvfdv/4Xf+N"
        "6yNP9pdHSCXtdSz/Q4dPTkX0zX5gPe+1Pfik3wLdoAN0nAP/rQjjcuW7r8/7nssssmVJKKg4cPsmPnk2//8z/6C7z3HxBCnAK4zd8mZ2ZYu/vp"
        "Q+888+yzbrzggvObiybHOXL0qP37z37+lz/54c/hvf+YEGIeYPv229K9J6rzDh46duv5m7dce/2rrs/SVLNn99NrP/f5v//1ex+56xe993cLsb"
        "AJDh9+NN+358CmDWds3Hj9y29Y5kwp9u3fy5e/9IUjW7c+o+E64BYRFxSAbqdunbHx7PXX33B93mokasfO3fKue+5funfvXnnbbbdZIQSAuMmH"
        "/9LtlRNnnb15w6WXXOZH2k35xPYd/gtf+uK/3/7EzqN8/xs+GCPyP+smkN+S5b8p/F5U9dj6Desmzzt3kzpz02p11lkbdFn2FuWt5ttn+/z4/L"
        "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"
        "/LVQ/n1SMe29ty5S3EQUgMT3Ohwy8a8uAvSrKoR277FO4ML4eSuln3ZO/p5r8v6Dx0/+epKo25Si43HeRZl1lickcYYViErgDjWb6S/Zsv4BD3"
        "eDLwZSbynAICC6mEkhSmCnd/anvHM/JSU7haC0taG2Jkwur2usDViAEPSl4s75zvwv+dz/udDqV6T0h5WkllJ4qUAncaQceKnpJJLb9u3f8+tH"
        "O8X705TfU8pPW2tt1S/CIEofmMmmrnCYf50RwJnAeEmSzOskQSjp0jSZmZk69f61S/X7fu/mm4/e8XO37x3RvFsn6e2NPO2F5C2aSWrpPbZOE3"
        "W4Nv6WBP56585t9+UJ7xBS3ZmopBBCI5OgHErTHGd8CWKHkvzi+MjIZ8ve/GdFwi863A5rTamUCvMIkwZJkqK1LIUQd7Uz3vlXf/HgtpUjI6eW"
        "tLit3+v+arOdHdaJNGmS+SRN0Ymi1c56Radzu4Z3X/+Lv7j3knVLjo6nvG9mevr9I+3mjPfeSam9lBopw3xxZ4x/IRHu/7kbIKpYnSv8qVNTfm"
        "6uz/TUvDt86Ijrduf//PyNq94HnLjlllvcLXfeYq+7+eZ9l25e9u7p6ZNf8N67sqp93m77oja18xzqzs39yqpFrY8IIWZe//rXl5948sltG9ef"
        "8c6pmam7yqospqb7dPuGw4dPlP2i2IEX79BwpxCit2rVql4L7rTOvqMs6x29XlmenJrj4KFjnDo563vd7pOb1i59F7D9llturIUQXggxd8GmTb"
        "f3e+VvVqYuZjtd1+0Zd/TIMWuq6guvuv6l7wb2ceedNhoLnDj//GXvK8vyLw4fOWZPzczb/UdP8OSup1y/V06Ptdrz36oI8C0pA2+55RZuvvlm"
        "MsXs9ie2TtWVGe8XJXv3PT3Tama73/jGV58Qp1m0CCE8N998aOnkxJ59B57Z99m/LxaNjIznhw4cOFQX3V/dvKH9ESHE8EO8ccuWynu/LWvqdz"
        "z3zDO3zs59/OqyKFXZ7+2U0r/j9Td8x51CiP7pAzL3e3/nqnXL3vHA/Q/cenD/oc29op/UVb+oi+7eV778ouduvPHG58Xps85aPPd///i7njp+"
        "5OiJz3/us6uVlsVze3afmmiley7ZcuahSK1fsJDz/sSf/Mlnntq69bG9J6ZOjCvBxMFDB6dMXb7vrT/zY5/4n+H1/W8FBZ+OBRyZZ/HPvP3nf/"
        "Lw4ePfj4Oxyfb/+C+/+M7fv+aiFf9AxOC9l5+46+FVf/+RTy7es/fwTznL5ULJ97zmu6/46C+89a0veIK2e5++64d/dkt3tri5rKtFiUp/5W2/"
        "8EN33XjVVf0Xev59+/c3fvMXfvvakzPTN3svJ4Qt9vz8z/zku9avH9+xZcuWfyCs+8Qndo587NN/9m868/2fdd4/eMa6xe//7je99uS1l1126I"
        "UMmT56771LP/M3X1yy7fGn3mxq85Y8Sz78C//lRz/whuuuO/Vipnz+H7UBTt8EO77y5JKqqth07qYTL6Rh/yrjCvnF+3cvN2U5snhk9ZFLL52c"
        "/QY/I/nkXVtX64pk2cRLDl56qeh93UbWoUPNZx/etSZNW2r5yuX9y1+y7oAQ4mtmac9MTY1NH5xdMZKp+bPOWnMUcN/g9YvHHz+yqPTziyeWrz"
        "hxzqrRk3z78e3Htx/ffnz78e3Htx/ffnz78e3HP+fj/wcH9SSyeZVeWwAAAABJRU5ErkJggg=="
    ),
}
