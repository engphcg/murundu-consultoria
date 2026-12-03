#!/usr/bin/env python3
"""Verifica os bloqueios objetivos antes da publicação do site."""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


# Exceções externas autorizadas pelo dono e pelo contrato público da página.
# Tudo na PRÓPRIA origem é permitido: canonical, og:url, og:image e qualquer
# asset futuro. Não é exceção, é o site apontando para si mesmo.
ORIGEM_PROPRIA = "https://murundu.eng.br"
ALLOWED_EXTERNAL_URLS = {
    "https://murundu.app.br",  # Software citado com autorização expressa do dono.
    "https://www.instagram.com/murundu.eng/",  # Perfil profissional informado pelo dono em 03/12/2026.
}
ALLOWED_CONTACT_PREFIXES = (
    "https://wa.me/",  # Canal de WhatsApp declarado na página.
    "mailto:",  # Canal de e-mail declarado na página.
)
MARKER = "⟨PREENCHER"

# Pastas da raiz que nunca são página de serviço, mesmo que ganhem um index.html.
PASTAS_QUE_NAO_SAO_PAGINA = {"assets", "scripts"}

# O que este verificador confere. A contagem do relatório sai daqui.
CHECAGENS = (
    "marcador de conteúdo pendente",
    "URL externa não autorizada",
    "imagem sem texto alternativo",
    "um <h1> por página",
    "@import externo",
    "CNAME",
    "canonical de cada página",
    "sitemap igual ao conjunto de páginas",
    "dúvidas do JSON-LD iguais às da página",
)


def _texto_limpo(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.h1_lines: list[int] = []
        self.images_without_alt: list[int] = []
        self.external_urls: list[tuple[int, str, str]] = []
        self.json_ld_ranges: list[tuple[int, int]] = []
        self.json_ld_blocks: list[tuple[int, str]] = []
        self.canonicals: list[tuple[int, str]] = []
        # Cada dúvida visível: (linha, pergunta do <summary>, resposta dos <p>).
        self.duvidas: list[tuple[int, str, str]] = []
        self._json_ld_start: int | None = None
        self._json_ld_text: list[str] = []
        self._details_line: int | None = None
        self._summary: list[str] = []
        self._answer: list[str] = []
        self._capturing: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        line = self.getpos()[0]
        if tag == "h1":
            self.h1_lines.append(line)
        if tag == "img" and "alt" not in attributes:
            self.images_without_alt.append(line)
        if tag == "script" and (attributes.get("type") or "").lower() == "application/ld+json":
            self._json_ld_start = line
            self._json_ld_text = []
        if tag == "link" and (attributes.get("rel") or "").lower() == "canonical":
            self.canonicals.append((line, attributes.get("href") or ""))
        if tag == "details":
            self._details_line = line
            self._summary = []
            self._answer = []
        if self._details_line is not None and tag in {"summary", "p"}:
            self._capturing = tag

        for attribute in ("src", "href"):
            value = attributes.get(attribute)
            if value and value.lower().startswith(("http://", "https://")):
                self.external_urls.append((line, attribute, value))

    def handle_data(self, data: str) -> None:
        if self._json_ld_start is not None:
            self._json_ld_text.append(data)
        if self._capturing == "summary":
            self._summary.append(data)
        elif self._capturing == "p":
            self._answer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._json_ld_start is not None:
            self.json_ld_ranges.append((self._json_ld_start, self.getpos()[0]))
            self.json_ld_blocks.append((self._json_ld_start, "".join(self._json_ld_text)))
            self._json_ld_start = None
        if tag in {"summary", "p"} and self._capturing == tag:
            self._capturing = None
        if tag == "details" and self._details_line is not None:
            self.duvidas.append(
                (
                    self._details_line,
                    _texto_limpo("".join(self._summary)),
                    _texto_limpo("".join(self._answer)),
                )
            )
            self._details_line = None


def is_allowed_external(url: str) -> bool:
    if url == ORIGEM_PROPRIA or url.startswith(ORIGEM_PROPRIA + "/"):
        return True
    if url in ALLOWED_EXTERNAL_URLS or url.startswith(ALLOWED_CONTACT_PREFIXES):
        return True
    parsed = urlparse(url)
    return parsed.scheme == "mailto"


def paginas_de_servico(base: Path) -> list[str]:
    """Pastas da raiz que são página: toda pasta com `index.html` dentro."""
    if not base.is_dir():
        return []
    return sorted(
        pasta.name
        for pasta in base.iterdir()
        if pasta.is_dir()
        and not pasta.name.startswith(".")
        and pasta.name not in PASTAS_QUE_NAO_SAO_PAGINA
        and (pasta / "index.html").is_file()
    )


def _duvidas_do_json_ld(parser: PageParser, label: str, failures: list[str]) -> list[tuple[str, str]]:
    duvidas: list[tuple[str, str]] = []
    for line, bloco in parser.json_ld_blocks:
        try:
            dado = json.loads(bloco)
        except json.JSONDecodeError as erro:
            failures.append(f"{label}:{line}: JSON-LD inválido ({erro.msg})")
            continue
        if not isinstance(dado, dict) or dado.get("@type") != "FAQPage":
            continue
        for item in dado.get("mainEntity", []):
            resposta = item.get("acceptedAnswer", {}).get("text", "")
            duvidas.append((_texto_limpo(item.get("name", "")), _texto_limpo(resposta)))
    return duvidas


def check_html(base: Path, relativo: str, failures: list[str], canonical: str | None = None) -> None:
    """Confere uma página. `canonical` é a URL esperada; `None` dispensa (404)."""
    path = base / relativo
    label = relativo
    if not path.is_file():
        failures.append(f"{label}:1: arquivo obrigatório ausente")
        return

    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    parser = PageParser()
    parser.feed(text)

    for number, line in enumerate(lines, start=1):
        if MARKER in line:
            failures.append(f"{label}:{number}: marcador de conteúdo pendente")

    for start, end in parser.json_ld_ranges:
        for number in range(start, end + 1):
            if number <= len(lines) and MARKER in lines[number - 1]:
                failures.append(f"{label}:{number}: marcador dentro do JSON-LD")

    for line, attribute, url in parser.external_urls:
        if not is_allowed_external(url):
            failures.append(
                f"{label}:{line}: URL externa não autorizada em {attribute}: {url}"
            )

    for line in parser.images_without_alt:
        failures.append(f"{label}:{line}: elemento <img> sem atributo alt")

    if len(parser.h1_lines) != 1:
        line = parser.h1_lines[0] if parser.h1_lines else 1
        failures.append(
            f"{label}:{line}: esperado exatamente um <h1>; encontrados {len(parser.h1_lines)}"
        )

    for number, line in enumerate(lines, start=1):
        match = re.search(r"@import\s+(?:url\()?['\"]?(https?://[^\s)'\"]+)", line, re.I)
        if match and not is_allowed_external(match.group(1)):
            failures.append(
                f"{label}:{number}: URL externa não autorizada em @import: {match.group(1)}"
            )

    if canonical is not None:
        encontrados = [href for _, href in parser.canonicals]
        if encontrados != [canonical]:
            line = parser.canonicals[0][0] if parser.canonicals else 1
            failures.append(
                f"{label}:{line}: canonical deve ser exatamente {canonical}; encontrado {encontrados}"
            )

    # A resposta que o buscador lê (JSON-LD) e a que o visitante lê têm de ser a
    # mesma: são dois textos mantidos à mão, e um muda sem o outro em silêncio.
    no_json = _duvidas_do_json_ld(parser, label, failures)
    na_pagina = [(pergunta, resposta) for _, pergunta, resposta in parser.duvidas]
    for pergunta, resposta in no_json:
        if (pergunta, resposta) not in na_pagina:
            failures.append(
                f"{label}:1: dúvida do JSON-LD sem par idêntico na página: {pergunta}"
            )
    if no_json:
        for line, pergunta, resposta in parser.duvidas:
            if (pergunta, resposta) not in no_json:
                failures.append(
                    f"{label}:{line}: dúvida da página sem par idêntico no JSON-LD: {pergunta}"
                )


def check_sitemap(path: Path, esperadas: list[str], failures: list[str]) -> None:
    if not path.is_file():
        failures.append("sitemap.xml:1: arquivo obrigatório ausente")
        return
    listadas = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", path.read_text(encoding="utf-8"))
    for url in esperadas:
        if url not in listadas:
            failures.append(f"sitemap.xml:1: página fora do sitemap: {url}")
    for url in listadas:
        if url not in esperadas:
            failures.append(f"sitemap.xml:1: URL do sitemap sem página no site: {url}")


def check_cname(path: Path, failures: list[str]) -> None:
    if not path.is_file():
        failures.append("CNAME:1: arquivo obrigatório ausente")
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines != ["murundu.eng.br"]:
        failures.append(
            "CNAME:1: CNAME deve conter exatamente uma linha: murundu.eng.br"
        )


def check_stylesheet(path: Path, failures: list[str]) -> None:
    if not path.is_file():
        failures.append("assets/styles.css:1: arquivo obrigatório ausente")
        return
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        match = re.search(r"@import\s+(?:url\()?['\"]?(https?://[^\s)'\"]+)", line, re.I)
        if match and not is_allowed_external(match.group(1)):
            failures.append(
                f"assets/styles.css:{number}: URL externa não autorizada em @import: {match.group(1)}"
            )


def main(root: Path | None = None) -> int:
    # No Windows o stdout herda a página de código do console (cp1252 nesta
    # máquina): as mensagens acentuadas saem truncadas para quem lê e quebram
    # com UnicodeDecodeError quem lê pelo cano — foi assim que os testes deste
    # arquivo erravam. O relatório é sempre UTF-8, seja qual for o console.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    base = root or Path(__file__).resolve().parent
    failures: list[str] = []
    servicos = paginas_de_servico(base)
    canonicas = [f"{ORIGEM_PROPRIA}/"] + [f"{ORIGEM_PROPRIA}/{nome}/" for nome in servicos]

    check_html(base, "index.html", failures, canonical=canonicas[0])
    for nome, canonical in zip(servicos, canonicas[1:]):
        check_html(base, f"{nome}/index.html", failures, canonical=canonical)
    check_html(base, "404.html", failures)
    check_stylesheet(base / "assets" / "styles.css", failures)
    check_cname(base / "CNAME", failures)
    check_sitemap(base / "sitemap.xml", canonicas, failures)

    for failure in failures:
        print(f"FALHA: {failure}")
    conferidos = (
        ["index.html"]
        + [f"{nome}/index.html" for nome in servicos]
        + ["404.html", "assets/styles.css", "CNAME", "sitemap.xml"]
    )
    print(
        f"VERIFICADO: {len(CHECAGENS)} checagens, {len(failures)} falhas "
        f"({', '.join(conferidos)})"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    selected_root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    raise SystemExit(main(selected_root))
