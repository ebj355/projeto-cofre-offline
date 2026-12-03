"""Ícones locais de marcas e sugestões offline para o Cofre."""
import hashlib
import io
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


_CACHE_ICONES = {}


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
_FONTE_SIGLA = []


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
    ("notas", "Bloco de Notas", "#a16207"),
    ("pdf", "Leitor de PDF", "#0f766e"),
    ("planilha", "Planilha de Contas", "#15803d"),
    ("agenda", "Agenda", "#7c3aed"),
    ("cronometro", "Cronômetro", "#c2410c"),
    ("fotos", "Visualizador de Fotos", "#0e7490"),
    ("musica", "Player de Música", "#be185d"),
    ("conversor", "Conversor de Unidades", "#4338ca"),
    ("tarefas", "Lista de Tarefas", "#4d7c0f"),
    ("ebooks", "Leitor de E-books", "#7c2d12"),
    ("gravador", "Gravador de Voz", "#b91c1c"),
    ("documento", "Documento de Texto", "#2563eb"),         # estilo de pacote de escritório: discretos entre os outros
    ("tabela", "Tabela de Cálculo", "#16a34a"),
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
    'd' desenha numa camada transparente; o brilho e a sombra são acrescentados depois por 'icone_discreto'."""
    PAPEL, PAPEL2, CINZA, ESCURO = "#fbfbfd", "#dfe3ec", "#9aa3b5", "#1e293b"
    lw = max(2, s // 16)

    def r(x0, y0, x1, y1, raio=0.04, **kw):
        d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], radius=raio * s, **kw)

    def linha(x0, y0, x1, y1, w=lw, fill=PAPEL):
        d.line([x0 * s, y0 * s, x1 * s, y1 * s], fill=fill, width=w)

    def bola(x0, y0, x1, y1, **kw):
        d.ellipse([x0 * s, y0 * s, x1 * s, y1 * s], **kw)

    def poli(*pts, **kw):
        d.polygon([(x * s, y * s) for x, y in pts], **kw)

    if chave == "calculadora":
        r(0.24, 0.12, 0.76, 0.88, raio=0.07, fill=PAPEL)
        r(0.24, 0.70, 0.76, 0.88, raio=0.07, fill=PAPEL2)          # base um pouco mais escura (volume)
        r(0.24, 0.62, 0.76, 0.80, raio=0.0, fill=PAPEL2)
        r(0.24, 0.12, 0.76, 0.80, raio=0.07, fill=PAPEL)
        r(0.30, 0.18, 0.70, 0.33, raio=0.025, fill="#14532d")
        r(0.34, 0.235, 0.58, 0.275, raio=0.01, fill="#86efac")
        for i in range(4):
            for j in range(4):
                x, y = 0.30 + j * 0.105, 0.40 + i * 0.105
                r(x, y, x + 0.08, y + 0.075, raio=0.02, fill="#f97316" if j == 3 else "#94a3b8")
    elif chave == "notas":
        r(0.22, 0.14, 0.78, 0.88, raio=0.045, fill="#fef08a")
        r(0.22, 0.14, 0.78, 0.27, raio=0.045, fill="#f59e0b")
        r(0.22, 0.20, 0.78, 0.27, raio=0.0, fill="#f59e0b")
        for k in range(4):
            linha(0.30, 0.40 + k * 0.115, 0.70 - (0.12 if k == 3 else 0), 0.40 + k * 0.115, w=max(1, lw - 1),
                  fill="#c9b458")
        for x in (0.32, 0.50, 0.68):
            bola((x - 0.025), 0.175, (x + 0.025), 0.225, fill="#78350f")
    elif chave == "pdf":
        poli((0.24, 0.12), (0.60, 0.12), (0.78, 0.30), (0.78, 0.88), (0.24, 0.88), fill=PAPEL)
        poli((0.60, 0.12), (0.60, 0.30), (0.78, 0.30), fill=CINZA)
        r(0.17, 0.50, 0.66, 0.70, raio=0.03, fill="#dc2626")
        for k in range(3):
            r(0.23 + k * 0.13, 0.57, 0.31 + k * 0.13, 0.63, raio=0.01, fill=PAPEL)
        for k in range(2):
            linha(0.32, 0.77 + k * 0.05, 0.70 - k * 0.12, 0.77 + k * 0.05, w=max(1, lw - 1), fill=CINZA)
        linha(0.32, 0.36, 0.52, 0.36, w=max(1, lw - 1), fill=CINZA)
    elif chave == "planilha":
        r(0.20, 0.16, 0.80, 0.84, raio=0.045, fill=PAPEL)
        r(0.20, 0.16, 0.80, 0.33, raio=0.045, fill="#16a34a")
        r(0.20, 0.25, 0.80, 0.33, raio=0.0, fill="#16a34a")
        for k in (0.47, 0.60, 0.73):
            linha(0.20, k, 0.80, k, w=max(1, lw - 1), fill=CINZA)
        for k in (0.40, 0.60):
            linha(k, 0.33, k, 0.84, w=max(1, lw - 1), fill=CINZA)
        r(0.42, 0.49, 0.58, 0.58, raio=0.01, fill="#bbf7d0")
    elif chave == "agenda":
        r(0.18, 0.20, 0.82, 0.86, raio=0.07, fill=PAPEL)
        r(0.18, 0.20, 0.82, 0.39, raio=0.07, fill="#ef4444")
        r(0.18, 0.30, 0.82, 0.39, raio=0.0, fill="#ef4444")
        for x in (0.33, 0.67):
            r(x - 0.03, 0.12, x + 0.03, 0.28, raio=0.03, fill=ESCURO)
        for i in range(2):
            for j in range(3):
                x, y = 0.27 + j * 0.17, 0.48 + i * 0.17
                r(x, y, x + 0.11, y + 0.11, raio=0.025, fill="#f59e0b" if (i, j) == (1, 1) else "#cbd5e1")
    elif chave == "cronometro":
        r(0.44, 0.09, 0.56, 0.19, raio=0.02, fill="#cbd5e1")
        r(0.47, 0.17, 0.53, 0.27, raio=0.0, fill="#94a3b8")
        bola(0.18, 0.22, 0.82, 0.86, fill="#cbd5e1")
        bola(0.22, 0.26, 0.78, 0.82, fill=PAPEL)
        for k in range(12):                                         # marcas das horas
            import math
            ang = k * math.pi / 6
            linha(0.50 + 0.25 * math.sin(ang), 0.54 - 0.25 * math.cos(ang),
                  0.50 + 0.21 * math.sin(ang), 0.54 - 0.21 * math.cos(ang), w=max(1, lw - 2), fill=CINZA)
        linha(0.50, 0.54, 0.50, 0.37, w=lw + 1, fill="#334155")
        linha(0.50, 0.54, 0.64, 0.62, w=lw + 1, fill="#ea580c")
        bola(0.46, 0.50, 0.54, 0.58, fill="#334155")
    elif chave == "fotos":
        r(0.14, 0.20, 0.86, 0.82, raio=0.06, fill=PAPEL)
        r(0.20, 0.26, 0.80, 0.76, raio=0.03, fill="#7dd3fc")
        bola(0.58, 0.31, 0.72, 0.45, fill="#fde047")
        poli((0.20, 0.76), (0.20, 0.62), (0.38, 0.44), (0.56, 0.66), (0.66, 0.54), (0.80, 0.68), (0.80, 0.76),
             fill="#22c55e")
        poli((0.20, 0.76), (0.20, 0.66), (0.34, 0.54), (0.50, 0.76), fill="#15803d")
    elif chave == "musica":
        bola(0.14, 0.14, 0.86, 0.86, fill="#111827")
        bola(0.22, 0.22, 0.78, 0.78, outline="#374151", width=max(1, lw - 2))
        bola(0.30, 0.30, 0.70, 0.70, outline="#374151", width=max(1, lw - 2))
        bola(0.39, 0.39, 0.61, 0.61, fill="#f472b6")
        bola(0.475, 0.475, 0.525, 0.525, fill="#111827")
        d.pieslice([0.14 * s, 0.14 * s, 0.86 * s, 0.86 * s], start=200, end=250, fill="#4b5563")
    elif chave == "conversor":
        r(0.20, 0.31, 0.64, 0.45, raio=0.05, fill=PAPEL)
        poli((0.58, 0.20), (0.82, 0.38), (0.58, 0.56), fill=PAPEL)
        r(0.36, 0.56, 0.80, 0.70, raio=0.05, fill="#c7d2fe")
        poli((0.42, 0.45), (0.18, 0.63), (0.42, 0.81), fill="#c7d2fe")
    elif chave == "tarefas":
        r(0.22, 0.14, 0.78, 0.88, raio=0.06, fill=PAPEL)
        r(0.38, 0.09, 0.62, 0.20, raio=0.03, fill="#475569")
        for k in range(3):
            y = 0.30 + k * 0.19
            bola(0.28, y, 0.40, y + 0.12, fill="#22c55e" if k < 2 else "#cbd5e1")
            if k < 2:
                d.line([0.305 * s, (y + 0.06) * s, 0.335 * s, (y + 0.095) * s, 0.375 * s, (y + 0.03) * s],
                       fill="#ffffff", width=max(2, lw - 1))
            linha(0.46, y + 0.06, 0.70 - k * 0.06, y + 0.06, w=lw, fill=CINZA)
    elif chave == "ebooks":
        r(0.10, 0.26, 0.90, 0.84, raio=0.04, fill="#431407")
        poli((0.14, 0.22), (0.49, 0.30), (0.49, 0.80), (0.14, 0.72), fill=PAPEL)
        poli((0.86, 0.22), (0.51, 0.30), (0.51, 0.80), (0.86, 0.72), fill=PAPEL2)
        for k in range(3):
            linha(0.20, 0.38 + k * 0.11, 0.43, 0.43 + k * 0.11, w=max(1, lw - 2), fill=CINZA)
            linha(0.57, 0.43 + k * 0.11, 0.80, 0.38 + k * 0.11, w=max(1, lw - 2), fill=CINZA)
    elif chave == "gravador":
        r(0.38, 0.12, 0.62, 0.56, raio=0.12, fill="#e5e7eb")
        for k in range(4):
            linha(0.41, 0.22 + k * 0.08, 0.59, 0.22 + k * 0.08, w=max(1, lw - 2), fill=CINZA)
        d.arc([0.28 * s, 0.30 * s, 0.72 * s, 0.70 * s], start=0, end=180, fill=PAPEL, width=lw + 1)
        linha(0.50, 0.70, 0.50, 0.82, w=lw + 1)
        r(0.36, 0.80, 0.64, 0.85, raio=0.025, fill=PAPEL)
    elif chave == "documento":                  # folha branca com linhas de texto e o "A" de texto
        r(0.22, 0.10, 0.78, 0.90, raio=0.05, fill=PAPEL)
        for k in range(5):
            linha(0.30, 0.52 + k * 0.075, 0.70 - (0.14 if k == 4 else 0), 0.52 + k * 0.075, w=max(1, lw - 1),
                  fill=CINZA)
        poli((0.38, 0.40), (0.50, 0.16), (0.62, 0.40), (0.56, 0.40), (0.50, 0.27), (0.44, 0.40), fill=cor)
        linha(0.43, 0.34, 0.57, 0.34, w=max(1, lw - 1), fill=cor)
    elif chave == "tabela":                     # folha branca com grade e a primeira linha em destaque
        r(0.18, 0.18, 0.82, 0.82, raio=0.04, fill=PAPEL)
        r(0.18, 0.18, 0.82, 0.34, raio=0.04, fill=cor)
        r(0.18, 0.26, 0.82, 0.34, raio=0.0, fill=cor)
        for k in (0.50, 0.66):
            linha(0.18, k, 0.82, k, w=max(1, lw - 1), fill=CINZA)
        for k in (0.39, 0.61):
            linha(k, 0.18, k, 0.82, w=max(1, lw - 1), fill=CINZA if k else PAPEL)
        r(0.40, 0.52, 0.60, 0.64, raio=0.01, fill="#bbf7d0")
    elif chave == "slides":                     # tela de apresentação com um gráfico de barras
        r(0.14, 0.20, 0.86, 0.74, raio=0.04, fill=PAPEL)
        for k, alt in enumerate((0.16, 0.26, 0.20, 0.34)):
            r(0.24 + k * 0.14, 0.64 - alt, 0.32 + k * 0.14, 0.64, raio=0.01, fill=cor if k % 2 == 0 else "#fdba74")
        linha(0.50, 0.74, 0.50, 0.84, w=lw)
        linha(0.36, 0.85, 0.64, 0.85, w=lw)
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


def icone_discreto(chave, tam=32):
    """Imagem (Pillow, RGBA) do ícone da aparência discreta 'chave', no tamanho 'tam' (lado em pixels).
    Estilo de aplicativo do Windows: quadrado arredondado com degradê, brilho no alto, desenho colorido com sombra
    suave. Desenha 4x maior e reduz, para bordas suaves em todos os tamanhos (16 a 256)."""
    cor = next((c for k, _n, c in APARENCIAS_DISCRETAS if k == chave), None)
    if cor is None:
        raise ValueError(f"Aparência discreta desconhecida: {chave}")
    s = max(16, int(tam)) * 4
    mascara = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=255)
    # degradê vertical: mais claro em cima, mais escuro embaixo
    topo, fundo = _misturar(cor, (255, 255, 255), 0.08), _misturar(cor, (0, 0, 0), 0.12)   # quase chapado, como os ícones comuns do PC
    faixa = Image.new("RGB", (1, s))
    faixa.putdata([tuple(int(topo[i] + (fundo[i] - topo[i]) * y / (s - 1)) for i in range(3)) for y in range(s)])
    tile = faixa.resize((s, s)).convert("RGBA")
    # brilho suave na metade de cima
    brilho = Image.new("L", (1, s), 0)
    brilho.putdata([int(14 * max(0.0, 1 - y / (s * 0.45))) for y in range(s)])
    tile.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (s, s), (255, 255, 255)).split(),
                                              brilho.resize((s, s)))))
    # borda interna clara bem fina
    borda = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(borda).rounded_rectangle([1, 1, s - 2, s - 2], radius=int(s * 0.22), outline=(255, 255, 255, 22),
                                            width=max(1, s // 64))
    tile.alpha_composite(borda)
    # desenho em camada própria + sombra suave por baixo
    camada = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    _desenho_discreto(chave, ImageDraw.Draw(camada), s, cor)
    sombra = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sombra.putalpha(camada.getchannel("A").point(lambda v: int(v * 0.25)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(s * 0.018))
    deslocada = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    deslocada.paste(sombra, (0, int(s * 0.02)))
    tile.alpha_composite(deslocada)
    tile.alpha_composite(camada)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    img.paste(tile, (0, 0), mascara)
    return img.resize((int(tam), int(tam)), Image.LANCZOS)


def fotos_discretas(chave, master=None, tamanhos=TAMANHOS_ICONE_DISCRETO):
    """Lista de PhotoImage (maior primeiro) do ícone discreto, para root.iconphoto (janela e barra de tarefas)."""
    return [ImageTk.PhotoImage(icone_discreto(chave, t), master=master) for t in sorted(tamanhos, reverse=True)]
