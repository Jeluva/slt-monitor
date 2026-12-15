import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import slt_check as s

EJ = os.path.join(os.path.dirname(__file__), "..", "datos", "ejemplo.csv")


class T(unittest.TestCase):
    def setUp(self):
        self.t = s.cargar(EJ)

    def test_resumen(self):
        r = s.resumen(self.t)
        self.assertEqual(r["total"], 9)
        self.assertEqual(r["latencia_max"], 640)

    def test_alertas(self):
        nombres = {n for n, _ in s.alertas(self.t)}
        self.assertEqual(nombres, {"BSEG", "LFA1", "EKPO", "VBAP"})

    def test_formato_invalido(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write("a,b\n1,2\n")
        self.assertEqual(s.main([f.name, "resumen"]), 2)
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
