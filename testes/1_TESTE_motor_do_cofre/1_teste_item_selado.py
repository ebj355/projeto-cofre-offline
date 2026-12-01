# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Etapa 2a dos segredos cifrados na memória: ItemSelado tem de se comportar como um dicionário comum
(o resto do programa não pode notar a diferença), mas guardar os campos secretos cifrados."""
import copy
import json
import os
import pickle
import sys
import unittest

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
import cofre_senhas as c

DADOS = dict(servico="Banco", login="ana", senha="Abc-123-xyz-987-Q", pin="4321", codigos="aaa\nbbb",
             grupo="Bancos", notas="nota", ativo=True, id="abc123", agencia="")


class TesteItemSelado(unittest.TestCase):
    def setUp(self):
        self.seg = c.SegredosEmRAM()
        self.it = c.ItemSelado(self.seg, DADOS)

    def _crus(self):
        return [v for v in dict.values(self.it)]

    def test_guarda_cifrado_e_entrega_texto(self):
        self.assertEqual(self.it["senha"], DADOS["senha"])
        self.assertEqual(self.it.get("pin"), "4321")
        self.assertEqual(self.it["servico"], "Banco")
        self.assertIs(self.it["ativo"], True)
        self.assertEqual(self.it["agencia"], "")
        for cru in self._crus():
            if isinstance(cru, bytes):
                self.assertNotIn(b"Abc-123", cru)
        self.assertIsInstance(dict.__getitem__(self.it, "senha"), bytes)       # cifrado de verdade por dentro

    def test_se_comporta_como_dict(self):
        self.assertEqual(self.it, DADOS)
        self.assertEqual(DADOS, dict(self.it))
        self.assertEqual(dict(self.it), DADOS)
        self.assertEqual({**self.it}, DADOS)
        self.assertEqual(dict(self.it.items()), DADOS)
        self.assertEqual(sorted(self.it.values(), key=str), sorted(DADOS.values(), key=str))
        self.assertEqual(set(self.it), set(DADOS))
        self.assertEqual(len(self.it), len(DADOS))
        self.assertIn("senha", self.it)
        self.assertNotEqual(self.it, dict(DADOS, senha="outra"))
        self.assertEqual(tuple(sorted((k, str(v)) for k, v in self.it.items())),
                         tuple(sorted((k, str(v)) for k, v in DADOS.items())))

    def test_json_igual_ao_de_um_dict_comum(self):
        self.assertEqual(json.dumps(self.it, ensure_ascii=True), json.dumps(DADOS, ensure_ascii=True))
        self.assertEqual(json.dumps(self.it, sort_keys=True), json.dumps(DADOS, sort_keys=True))

    def test_serializacao_real_do_cofre_igual(self):
        meta = {"x": 1}
        a = bytes(c._json_do_cofre([self.it, self.it.copy()], meta))
        b = bytes(c._json_do_cofre([dict(DADOS), dict(DADOS)], meta))
        self.assertEqual(a, b)

    def test_escrever_cifra_e_trocar_id_nao_quebra(self):
        self.it["senha"] = "Nova-Senha-9"
        self.assertEqual(self.it["senha"], "Nova-Senha-9")
        self.assertIsInstance(dict.__getitem__(self.it, "senha"), bytes)
        self.it["id"] = "outro-id"
        self.assertEqual(self.it["senha"], "Nova-Senha-9")
        self.it.update({"pin": "0000", "login": "bia"})
        self.assertEqual((self.it["pin"], self.it["login"]), ("0000", "bia"))
        self.assertIsInstance(dict.__getitem__(self.it, "pin"), bytes)
        self.assertEqual(self.it.setdefault("chave", "k-1"), "k-1")
        self.assertIsInstance(dict.__getitem__(self.it, "chave"), bytes)

    def test_pop_del_e_get_com_padrao(self):
        self.assertEqual(self.it.pop("pin"), "4321")
        self.assertNotIn("pin", self.it)
        self.assertEqual(self.it.pop("pin", "nada"), "nada")
        self.assertEqual(self.it.get("pin", "x"), "x")
        with self.assertRaises(KeyError):
            self.it.pop("pin")
        with self.assertRaises(KeyError):
            self.it["pin"]
        del self.it["codigos"]
        self.assertNotIn("codigos", self.it)

    def test_copias_independentes(self):
        for dup in (self.it.copy(), copy.copy(self.it), copy.deepcopy(self.it)):
            self.assertIsInstance(dup, c.ItemSelado)
            self.assertEqual(dup, DADOS)
            dup["senha"] = "mudou"
            self.assertEqual(self.it["senha"], DADOS["senha"])          # a cópia não altera o original
            self.assertEqual(dup["senha"], "mudou")
        lista = copy.deepcopy([self.it, self.it])
        self.assertEqual(lista[0], DADOS)

    def test_repr_nao_vaza_segredo(self):
        texto = repr(self.it) + str(self.it) + f"{self.it}"
        for segredo in ("Abc-123", "4321", "aaa"):
            self.assertNotIn(segredo, texto)
        self.assertIn("Banco", texto)

    def test_pickle_proibido_e_como_texto(self):
        with self.assertRaises(TypeError):
            pickle.dumps(self.it)
        plano = self.it.como_texto()
        self.assertIs(type(plano), dict)
        self.assertEqual(plano, DADOS)

    def test_adulteracao_ou_sessao_fechada(self):
        cru = bytearray(dict.__getitem__(self.it, "senha"))
        cru[-1] ^= 1
        dict.__setitem__(self.it, "senha", bytes(cru))
        with self.assertRaises(ValueError):
            self.it["senha"]
        outro = c.ItemSelado(self.seg, DADOS)
        self.seg.fechar()
        with self.assertRaises(RuntimeError):
            outro["senha"]
        self.assertEqual(outro["servico"], "Banco")                     # o que não é secreto continua legível

    def test_valores_nao_texto_nao_mudam(self):
        it = c.ItemSelado(self.seg, {"senha": None, "pin": 1234})
        self.assertIsNone(it["senha"])
        self.assertEqual(it["pin"], 1234)


if __name__ == "__main__":
    unittest.main()
