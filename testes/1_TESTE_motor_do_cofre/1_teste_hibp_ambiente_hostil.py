# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Consulta de senha vazada com ambiente HOSTIL: um programa na mesma conta define SSLKEYLOGFILE (para gravar as chaves
da conexão), SSL_CERT_FILE (autoridade falsa) e HTTPS_PROXY (intermediário). O cofre tem de ignorar os três, não seguir
redirecionamentos e exigir TLS 1.2+ com certificado e nome conferidos. Não usa a rede."""
import os, sys, ssl, tempfile, urllib.request
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
W = tempfile.mkdtemp(prefix="cofre_hibp_")
os.environ["SSLKEYLOGFILE"] = os.path.join(W, "chaves.log")
os.environ["SSL_CERT_FILE"] = os.path.join(W, "ca_falsa.pem")
os.environ["HTTPS_PROXY"] = os.environ["https_proxy"] = "http://127.0.0.1:9"
import cofre_senhas as c
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))

ctx = c._hibp_contexto_tls()
ok(getattr(ctx, "keylog_filename", None) in (None, ""), "SSLKEYLOGFILE ignorado (nenhum arquivo de chaves de sessão)")
ok(ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname, "certificado e nome do servidor conferidos")
ok(ctx.minimum_version >= ssl.TLSVersion.TLSv1_2, "TLS 1.2 ou mais novo")
ab = c._hibp_abridor()
proxies = [h for h in ab.handlers if isinstance(h, urllib.request.ProxyHandler)]
ok(all(not getattr(h, "proxies", {}) for h in proxies), "HTTPS_PROXY do ambiente ignorado (sem intermediário)")
red = [h for h in ab.handlers if isinstance(h, urllib.request.HTTPRedirectHandler)]
ok(red and all(h.redirect_request(None, None, 302, "", {}, "http://x/") is None for h in red), "não segue redirecionamento")
ok(not os.path.exists(os.environ["SSLKEYLOGFILE"]), "nenhum arquivo de chaves foi criado")
ok(c.HIBP_URL.startswith("https://api.pwnedpasswords.com/"), "endereço fixo do serviço, só HTTPS")
print("FALHAS:", [n for n in range(len(f)) if not f[n]])
print("TODOS OS TESTES PASSARAM" if all(f) else "HOUVE FALHAS")
sys.exit(0 if all(f) else 1)
