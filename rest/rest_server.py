import sys
from http.server import ThreadingHTTPServer

from repository.catalogo import CatalogoLivros
from server.handler import RestHTTPRequestHandler

ENDERECO = "127.0.0.1"
PORTA_PADRAO = 8000


def run(
    server_class=ThreadingHTTPServer,
    handler_class=RestHTTPRequestHandler,
    port=PORTA_PADRAO,
):

    handler_class.catalogo = CatalogoLivros().popular_exemplos()

    server_address = (ENDERECO, port)
    httpd = server_class(server_address, handler_class)

    print(f"Servidor HTTP disponivel em http://{ENDERECO}:{port}")
    print(f"Catalogo iniciado com {len(handler_class.catalogo)} livros.\n")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando...")
        httpd.shutdown()


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else PORTA_PADRAO
    run(port=porta)
