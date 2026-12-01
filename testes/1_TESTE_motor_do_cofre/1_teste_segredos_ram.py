# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Etapa 1 dos segredos cifrados na memória: a base (SegredosEmRAM). Ainda não está ligada à interface."""
import os
import sys
import unittest

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
import cofre_senhas as c


class TesteSegredosEmRAM(unittest.TestCase):
    def setUp(self):
        self.s = c.SegredosEmRAM()
        self.item = c.novo_item(servico="Banco", login="ana", senha="Abc-123-xyz-987-Q", pin="4321",
                                codigos="aaa bbb\nccc", numero_conta="12345-6")

    def test_ida_e_volta_inclusive_acentos(self):
        for texto in ("Abc-123", "Sénha-çom-ácentos ✓", "x" * 2000):
            blob = self.s.selar(texto, "id1", "senha")
            self.assertNotIn(texto.encode("utf-8"), blob)
            self.assertEqual(self.s.abrir(blob, "id1", "senha"), texto)

    def test_vazio_continua_vazio(self):
        self.assertEqual(self.s.selar("", "id1", "pin"), b"")
        self.assertEqual(self.s.abrir(b"", "id1", "pin"), "")

    def test_cada_selagem_tem_nonce_diferente(self):
        self.assertNotEqual(self.s.selar("igual", "i", "senha"), self.s.selar("igual", "i", "senha"))

    def test_trocar_de_campo_ou_de_item_e_detectado(self):
        blob = self.s.selar("segredo", "item1", "senha")
        with self.assertRaises(ValueError):
            self.s.abrir(blob, "item1", "pin")
        with self.assertRaises(ValueError):
            self.s.abrir(blob, "item2", "senha")

    def test_adulteracao_e_detectada(self):
        blob = bytearray(self.s.selar("segredo", "i", "senha"))
        blob[-1] ^= 1
        with self.assertRaises(ValueError):
            self.s.abrir(bytes(blob), "i", "senha")

    def test_outra_sessao_nao_abre(self):
        blob = self.s.selar("segredo", "i", "senha")
        with self.assertRaises(ValueError):
            c.SegredosEmRAM().abrir(blob, "i", "senha")

    def test_item_selado_nao_tem_segredo_em_claro_e_o_resto_fica(self):
        sel = self.s.selar_item(self.item)
        for nome in c.CAMPOS_SECRETOS:
            if self.item[nome]:
                self.assertIsInstance(sel[nome], bytes)
                self.assertNotIn(self.item[nome].encode("utf-8"), sel[nome])
                self.assertEqual(self.s.campo(sel, nome), self.item[nome])
        self.assertEqual((sel["servico"], sel["login"], sel["id"]), ("Banco", "ana", self.item["id"]))
        self.assertEqual(self.item["senha"], "Abc-123-xyz-987-Q")        # o original não é alterado
        self.assertEqual(self.s.campo(sel, "agencia"), "")                # campo vazio

    def test_fechar_impede_qualquer_uso(self):
        blob = self.s.selar("segredo", "i", "senha")
        self.s.fechar()
        self.s.fechar()                                                   # repetir é seguro
        with self.assertRaises(RuntimeError):
            self.s.abrir(blob, "i", "senha")
        with self.assertRaises(RuntimeError):
            self.s.selar("outro", "i", "senha")


if __name__ == "__main__":
    unittest.main()
