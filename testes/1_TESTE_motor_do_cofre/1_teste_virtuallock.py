# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Testa o VirtualLock da dek e da _ks (adendo 28, ponto 4). Usa um Windows FALSO (mock): nada é travado de
verdade, só se confere que o programa pede para travar/destravar na hora certa e que uma falha não derruba nada.
Rodar: python -m unittest teste_virtuallock -v   (na pasta do projeto)"""
import ctypes
import unittest
from unittest import mock

import cofre_senhas as c


def _windll(lock_ok=True, erro=None):
    k = mock.Mock()
    k.VirtualLock.return_value = 1 if lock_ok else 0
    if erro:
        k.VirtualLock.side_effect = erro
    w = mock.Mock()
    w.kernel32 = k
    return w, k


class TesteVirtualLock(unittest.TestCase):
    def _com_windows(self, windll):
        # No Windows o módulo já tem `ctypes`; fora dele (Linux/CI) damos um, só para o teste.
        return (mock.patch.multiple(c, EH_WINDOWS=True, ctypes=ctypes, create=True),
                mock.patch.object(ctypes, "windll", windll, create=True))

    def test_trava_e_destrava(self):
        w, k = _windll()
        p1, p2 = self._com_windows(w)
        with p1, p2:
            t = c._trancar_na_ram(bytes(range(32)))
            self.assertIsNotNone(t)
            self.assertEqual(k.VirtualLock.call_count, 1)
            c._destrancar_na_ram(t)
            self.assertEqual(k.VirtualUnlock.call_count, 1)

    def test_cota_estourada_nao_quebra(self):
        w, k = _windll(lock_ok=False)          # Windows recusa (cota): deve devolver None, sem exceção
        p1, p2 = self._com_windows(w)
        with p1, p2:
            self.assertIsNone(c._trancar_na_ram(bytes(32)))
            c._destrancar_na_ram(None)         # destravar "nada" é seguro

    def test_erro_do_sistema_nao_quebra(self):
        w, k = _windll(erro=OSError("falhou"))
        p1, p2 = self._com_windows(w)
        with p1, p2:
            self.assertIsNone(c._trancar_na_ram(bytes(32)))

    def test_fora_do_windows_nao_faz_nada(self):
        with mock.patch.object(c, "EH_WINDOWS", False):
            self.assertIsNone(c._trancar_na_ram(bytes(32)))

    def test_so_bytes_e_nao_vazio(self):
        w, k = _windll()
        p1, p2 = self._com_windows(w)
        with p1, p2:
            self.assertIsNone(c._trancar_na_ram(bytearray(32)))
            self.assertIsNone(c._trancar_na_ram(b""))
            self.assertIsNone(c._trancar_na_ram(None))
            self.assertEqual(k.VirtualLock.call_count, 0)

    def test_property_dek_e_ks_trocam_e_destravam(self):
        w, k = _windll()
        p1, p2 = self._com_windows(w)
        with p1, p2:
            cofre = object.__new__(c.Cofre)    # sem __init__: só o que a property faz
            for nome in ("dek", "_ks"):
                antes_l, antes_u = k.VirtualLock.call_count, k.VirtualUnlock.call_count
                setattr(cofre, nome, bytes([1]) * 32)          # 1ª troca: trava
                self.assertEqual(k.VirtualLock.call_count, antes_l + 1)
                self.assertEqual(getattr(cofre, nome), bytes([1]) * 32)
                setattr(cofre, nome, bytes([2]) * 32)          # 2ª: destrava a antiga, trava a nova
                self.assertEqual(k.VirtualUnlock.call_count, antes_u + 1)
                self.assertEqual(k.VirtualLock.call_count, antes_l + 2)
                setattr(cofre, nome, None)                     # fechar(): destrava e não trava nada
                self.assertEqual(k.VirtualUnlock.call_count, antes_u + 2)
                self.assertEqual(k.VirtualLock.call_count, antes_l + 2)
                self.assertIsNone(getattr(cofre, nome))


if __name__ == "__main__":
    unittest.main()
