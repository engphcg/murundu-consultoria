"""Testes comportamentais do verificador de pré-publicação."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "verificar.py"

PAGINA_DE_SERVICO = """<!doctype html><html><head>
<link rel="canonical" href="https://murundu.eng.br/pgrs/">
<link rel="stylesheet" href="../assets/styles.css">
<script type="application/ld+json">{"@type":"FAQPage","mainEntity":[{"@type":"Question",
"name":"Quem precisa de PGRS?","acceptedAnswer":{"@type":"Answer","text":"Os geradores listados na lei."}}]}</script>
</head><body><h1>PGRS</h1>
<details><summary>Quem precisa de PGRS?</summary><p>Os geradores listados na lei.</p></details>
</body></html>"""

SITEMAP_COM_SERVICO = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://murundu.eng.br/</loc></url>
<url><loc>https://murundu.eng.br/pgrs/</loc></url>
</urlset>
"""


class VerificadorTests(unittest.TestCase):
    def executar(self, arquivos: dict[str, str]) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            for nome, conteudo in arquivos.items():
                destino = raiz / nome
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_text(conteudo, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), str(raiz)],
                text=True,
                capture_output=True,
                encoding="utf-8",
                check=False,
            )

    @staticmethod
    def base() -> dict[str, str]:
        return {
            "index.html": """<!doctype html><html><head>
<link rel="canonical" href="https://murundu.eng.br/">
<meta property="og:url" content="https://murundu.eng.br/">
<link rel="stylesheet" href="assets/styles.css">
<script type="application/ld+json">{"@type":"ProfessionalService"}</script>
</head><body><h1>Murundu</h1><img src="assets/teste.svg" alt=""></body></html>""",
            "404.html": "<!doctype html><html><body><h1>Página não encontrada</h1></body></html>",
            "assets/styles.css": ":root { color: #000; }\n",
            "CNAME": "murundu.eng.br\n",
            "sitemap.xml": """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://murundu.eng.br/</loc></url>
</urlset>
""",
        }

    @classmethod
    def com_servico(cls) -> dict[str, str]:
        arquivos = cls.base()
        arquivos["pgrs/index.html"] = PAGINA_DE_SERVICO
        arquivos["sitemap.xml"] = SITEMAP_COM_SERVICO
        return arquivos

    def test_aprova_site_valido_e_informa_escopo(self) -> None:
        resultado = self.executar(self.base())
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn(
            "VERIFICADO: 9 checagens, 0 falhas "
            "(index.html, 404.html, assets/styles.css, CNAME, sitemap.xml)",
            resultado.stdout,
        )

    def test_reprova_marcador_com_arquivo_e_linha(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(
            "<h1>Murundu</h1>", "<h1>Murundu</h1>\n<p>⟨PREENCHER: dado⟩</p>"
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("index.html:7", resultado.stdout)
        self.assertIn("marcador de conteúdo pendente", resultado.stdout)

    def test_reprova_marcador_no_json_ld_separadamente(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(
            '"ProfessionalService"', '"ProfessionalService", "name":"⟨PREENCHER: nome⟩"'
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("marcador dentro do JSON-LD", resultado.stdout)

    def test_reprova_url_externa_nao_autorizada(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(
            "</body>", '<a href="https://example.com">fora</a></body>'
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("URL externa não autorizada", resultado.stdout)

    def test_reprova_importacao_externa_na_folha(self) -> None:
        arquivos = self.base()
        arquivos["assets/styles.css"] = '@import "https://example.com/style.css";\n'
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("assets/styles.css:1: URL externa não autorizada em @import", resultado.stdout)

    def test_aceita_link_autorizado_do_software(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(
            "</body>", '<a href="https://murundu.app.br">Software</a></body>'
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 0, resultado.stdout)

    def test_aceita_o_perfil_profissional_e_recusa_outro_perfil(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(
            "</body>", '<a href="https://www.instagram.com/murundu.eng/">Instagram</a></body>'
        )
        self.assertEqual(self.executar(arquivos).returncode, 0)

        arquivos["index.html"] = arquivos["index.html"].replace("murundu.eng/", "outro.perfil/")
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("URL externa não autorizada", resultado.stdout)

    def test_reprova_imagem_sem_alt(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(' alt=""', "")
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("elemento <img> sem atributo alt", resultado.stdout)

    def test_reprova_quantidade_de_h1_diferente_de_um(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace("</body>", "<h1>Outro</h1></body>")
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("esperado exatamente um <h1>; encontrados 2", resultado.stdout)

    def test_reprova_cname_incorreto(self) -> None:
        arquivos = self.base()
        arquivos["CNAME"] = "outro.example\nlinha-extra\n"
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("CNAME deve conter exatamente uma linha", resultado.stdout)

    def test_reprova_arquivo_ausente(self) -> None:
        arquivos = self.base()
        del arquivos["404.html"]
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("404.html:1: arquivo obrigatório ausente", resultado.stdout)

    def test_aprova_pagina_de_servico_e_a_lista_no_escopo(self) -> None:
        resultado = self.executar(self.com_servico())
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn(
            "(index.html, pgrs/index.html, 404.html, assets/styles.css, CNAME, sitemap.xml)",
            resultado.stdout,
        )

    def test_pasta_de_assets_nunca_e_pagina_de_servico(self) -> None:
        arquivos = self.base()
        arquivos["assets/index.html"] = "<!doctype html><html><body></body></html>"
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 0, resultado.stdout)
        self.assertNotIn("assets/index.html", resultado.stdout)

    def test_reprova_defeito_dentro_da_pagina_de_servico(self) -> None:
        arquivos = self.com_servico()
        arquivos["pgrs/index.html"] = PAGINA_DE_SERVICO.replace("</body>", "<h1>Outro</h1></body>")
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("pgrs/index.html:", resultado.stdout)
        self.assertIn("esperado exatamente um <h1>; encontrados 2", resultado.stdout)

    def test_reprova_canonical_que_aponta_para_outra_pagina(self) -> None:
        arquivos = self.com_servico()
        arquivos["pgrs/index.html"] = PAGINA_DE_SERVICO.replace(
            'href="https://murundu.eng.br/pgrs/"', 'href="https://murundu.eng.br/"'
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn(
            "pgrs/index.html:2: canonical deve ser exatamente https://murundu.eng.br/pgrs/",
            resultado.stdout,
        )

    def test_reprova_pagina_sem_canonical(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(
            '<link rel="canonical" href="https://murundu.eng.br/">', ""
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("canonical deve ser exatamente https://murundu.eng.br/", resultado.stdout)

    def test_reprova_pagina_fora_do_sitemap(self) -> None:
        arquivos = self.com_servico()
        arquivos["sitemap.xml"] = self.base()["sitemap.xml"]
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("página fora do sitemap: https://murundu.eng.br/pgrs/", resultado.stdout)

    def test_reprova_sitemap_com_url_sem_pagina(self) -> None:
        arquivos = self.base()
        arquivos["sitemap.xml"] = SITEMAP_COM_SERVICO
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn(
            "URL do sitemap sem página no site: https://murundu.eng.br/pgrs/", resultado.stdout
        )

    def test_reprova_sitemap_ausente(self) -> None:
        arquivos = self.base()
        del arquivos["sitemap.xml"]
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("sitemap.xml:1: arquivo obrigatório ausente", resultado.stdout)

    def test_reprova_resposta_do_json_ld_diferente_da_pagina(self) -> None:
        arquivos = self.com_servico()
        arquivos["pgrs/index.html"] = PAGINA_DE_SERVICO.replace(
            "<p>Os geradores listados na lei.</p>", "<p>Todo gerador.</p>"
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn(
            "dúvida do JSON-LD sem par idêntico na página: Quem precisa de PGRS?", resultado.stdout
        )
        self.assertIn("pgrs/index.html:7: dúvida da página sem par idêntico no JSON-LD", resultado.stdout)

    def test_reprova_duvida_da_pagina_que_falta_no_json_ld(self) -> None:
        arquivos = self.com_servico()
        arquivos["pgrs/index.html"] = PAGINA_DE_SERVICO.replace(
            "</body>", "<details><summary>E o PGRSS?</summary><p>É o da saúde.</p></details></body>"
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("dúvida da página sem par idêntico no JSON-LD: E o PGRSS?", resultado.stdout)

    def test_reprova_json_ld_que_nao_e_json(self) -> None:
        arquivos = self.base()
        arquivos["index.html"] = arquivos["index.html"].replace(
            '{"@type":"ProfessionalService"}', '{"@type":"ProfessionalService",}'
        )
        resultado = self.executar(arquivos)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("index.html:5: JSON-LD inválido", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
