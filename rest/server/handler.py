import json
import re
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

from models.livro import Livro


class RestHTTPRequestHandler(BaseHTTPRequestHandler):


    server_version = "BookCatalog/1.0"

    catalogo = None

    ROTA_COLECAO = re.compile(r"^/api/books/?$")
    ROTA_ITEM = re.compile(r"^/api/books/([^/]+)/?$")

    VERBOS_COLECAO = ("GET", "POST")
    VERBOS_ITEM = ("GET", "PUT", "DELETE")

    def _send_method_not_allowed(self, verbos):

        self._send_json(
            405,
            {"error": f"Método {self.command} não permitido nesta rota."},
            {"Allow": ", ".join(verbos)},
        )

    def _get_path(self):

        url = urlparse(self.path)
        return url.path

    def _send_json(self, status, dados=None, cabecalhos=None):
        """Monta a resposta nas quatro camadas, na ordem do capítulo."""
        corpo = b"" if dados is None else json.dumps(dados, ensure_ascii=False).encode("utf-8")


        self.send_response(status)


        if corpo:
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
        for chave, valor in (cabecalhos or {}).items():
            self.send_header(chave, valor)


        self.end_headers()


        if corpo:
            self.wfile.write(corpo)

    def _send_error(self, status, mensagem):
        """Todo erro sai no mesmo envelope: {"error": ...}."""
        self._send_json(status, {"error": mensagem})

    def _read_json_body(self):

        tipo = self.headers.get_content_type()
        if tipo and tipo != "application/json":
            self._send_error(
                415, f"Content-Type '{tipo}' não suportado; use application/json."
            )
            return False, None

        bruto_tamanho = self.headers.get("Content-Length")

        if bruto_tamanho is None:
            self._send_error(411, "Cabeçalho Content-Length é obrigatório.")
            return False, None

        try:
            tamanho = int(bruto_tamanho)
        except ValueError:
            self._send_error(400, "Cabeçalho Content-Length inválido.")
            return False, None

        if tamanho <= 0:
            self._send_error(400, "Corpo da requisição vazio; esperado um JSON.")
            return False, None
        
        bruto = self.rfile.read(tamanho)

        try:
            return True, json.loads(bruto)
        except json.JSONDecodeError:
            self._send_error(400, "JSON malformado no corpo da requisição.")
            return False, None
        except UnicodeDecodeError:
            self._send_error(400, "Corpo da requisição não está em UTF-8 válido.")
            return False, None

    def do_GET(self):
        """GET -> "me mostra"."""
        caminho = self._get_path()


        if self.ROTA_COLECAO.match(caminho):
            livros = self.catalogo.listar()
            return self._send_json(200, [l.to_dict() for l in livros])


        correspondencia = self.ROTA_ITEM.match(caminho)
        if correspondencia:
            bruto = correspondencia.group(1)

            if not bruto.isdigit():
                return self._send_error(400, "Id inválido: deve ser um número inteiro.")

            livro = self.catalogo.buscar(int(bruto))

            if livro is None:
                return self._send_error(404, f"Livro com id {bruto} não encontrado.")

            return self._send_json(200, livro.to_dict())

        self._send_error(404, "Rota não encontrada.")

    def do_POST(self):

        caminho = self._get_path()

        if self.ROTA_COLECAO.match(caminho):
            ok, dados = self._read_json_body()
            if not ok:
                return 

            try:
                livro = Livro.a_partir_de_dict(dados)
            except ValueError as erro:
                return self._send_error(400, str(erro))

            self.catalogo.adicionar(livro)

            return self._send_json(
                201,
                livro.to_dict(),
                {"Location": f"/api/books/{livro.id}"},
            )

        if self.ROTA_ITEM.match(caminho):

            return self._send_method_not_allowed(self.VERBOS_ITEM)

        self._send_error(404, "Rota não encontrada.")

    def do_PUT(self):

        caminho = self._get_path()

        correspondencia = self.ROTA_ITEM.match(caminho)
        if correspondencia:
            bruto = correspondencia.group(1)
            if not bruto.isdigit():
                return self._send_error(400, "Id inválido: deve ser um número inteiro.")

            ok, dados = self._read_json_body()
            if not ok:
                return

            try:
                livro = Livro.a_partir_de_dict(dados)
            except ValueError as erro:
                return self._send_error(400, str(erro))
            atualizado = self.catalogo.substituir(int(bruto), livro)
            if atualizado is None:
                return self._send_error(404, f"Livro com id {bruto} não encontrado.")

            return self._send_json(200, atualizado.to_dict())

        if self.ROTA_COLECAO.match(caminho):

            return self._send_method_not_allowed(self.VERBOS_COLECAO)

        self._send_error(404, "Rota não encontrada.")

    def do_DELETE(self):

        caminho = self._get_path()

        correspondencia = self.ROTA_ITEM.match(caminho)
        if correspondencia:
            bruto = correspondencia.group(1)
            if not bruto.isdigit():
                return self._send_error(400, "Id inválido: deve ser um número inteiro.")

            if not self.catalogo.remover(int(bruto)):
                return self._send_error(404, f"Livro com id {bruto} não encontrado.")


            return self._send_json(204)

        if self.ROTA_COLECAO.match(caminho):

            return self._send_method_not_allowed(self.VERBOS_COLECAO)

        self._send_error(404, "Rota não encontrada.")

    def do_PATCH(self):


        caminho = self._get_path()
        if self.ROTA_ITEM.match(caminho):
            return self._send_method_not_allowed(self.VERBOS_ITEM)
        if self.ROTA_COLECAO.match(caminho):
            return self._send_method_not_allowed(self.VERBOS_COLECAO)
        self._send_error(404, "Rota não encontrada.")


    def log_message(self, formato, *args):
        """Log enxuto: verbo e caminho de cada requisição."""
        print(f"  -> {self.command} {self.path}")
