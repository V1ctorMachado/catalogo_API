from models.livro import Livro


class CatalogoLivros:


    def __init__(self):
        self.__livros = {}
        self.__proximo_id = 1



    def listar(self):

        return list(self.__livros.values())

    def buscar(self, livro_id):

        return self.__livros.get(livro_id)

    def existe(self, livro_id):
        return livro_id in self.__livros



    def adicionar(self, livro):

        livro.definir_id(self.__proximo_id)
        self.__livros[self.__proximo_id] = livro
        self.__proximo_id += 1
        return livro

    def substituir(self, livro_id, livro):

        if livro_id not in self.__livros:
            return None
        livro.definir_id(livro_id)
        self.__livros[livro_id] = livro
        return livro

    def remover(self, livro_id):

        if livro_id not in self.__livros:
            return False
        del self.__livros[livro_id]
        return True



    def __len__(self):
        return len(self.__livros)

    def popular_exemplos(self):

        self.adicionar(Livro("Clean Code", "Robert C. Martin", 2008))
        self.adicionar(Livro("O Guia do Mochileiro", "Douglas Adams", 1979, available=False))
        return self
