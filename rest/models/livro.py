class Livro:

    ANO_MINIMO = 0
    ANO_MAXIMO = 2100

    def __init__(self, title, author, year, available=True, id=None):

        self.__id = id
        self.title = title
        self.author = author
        self.year = year
        self.available = available


    @property
    def id(self):
        return self.__id

    def definir_id(self, novo_id):

        self.__id = novo_id


    @property
    def title(self):
        return self.__title

    @title.setter
    def title(self, valor):
        if not isinstance(valor, str):
            raise ValueError("Campo 'title' deve ser do tipo str.")
        if not valor.strip():
            raise ValueError("Campo 'title' não pode ser vazio.")
        self.__title = valor.strip()


    @property
    def author(self):
        return self.__author

    @author.setter
    def author(self, valor):
        if not isinstance(valor, str):
            raise ValueError("Campo 'author' deve ser do tipo str.")
        if not valor.strip():
            raise ValueError("Campo 'author' não pode ser vazio.")
        self.__author = valor.strip()


    @property
    def year(self):
        return self.__year

    @year.setter
    def year(self, valor):

        if isinstance(valor, bool) or not isinstance(valor, int):
            raise ValueError("Campo 'year' deve ser do tipo int.")
        if not (self.ANO_MINIMO <= valor <= self.ANO_MAXIMO):
            raise ValueError(
                f"Campo 'year' deve estar entre {self.ANO_MINIMO} e {self.ANO_MAXIMO}."
            )
        self.__year = valor


    @property
    def available(self):
        return self.__available

    @available.setter
    def available(self, valor):
        if not isinstance(valor, bool):
            raise ValueError("Campo 'available' deve ser booleano (true/false).")
        self.__available = valor


    CAMPOS_OBRIGATORIOS = ("title", "author", "year")

    @classmethod
    def a_partir_de_dict(cls, dados):

        if not isinstance(dados, dict):
            raise ValueError("O corpo deve ser um objeto JSON.")

        faltando = [c for c in cls.CAMPOS_OBRIGATORIOS if c not in dados]
        if faltando:
            raise ValueError(f"Campos obrigatórios ausentes: {', '.join(faltando)}.")

        return cls(
            title=dados["title"],
            author=dados["author"],
            year=dados["year"],
            available=dados.get("available", True),
        )

    def to_dict(self):

        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "year": self.year,
            "available": self.available,
        }

    def __str__(self):
        estado = "disponível" if self.available else "emprestado"
        return f"[{self.id}] {self.title} — {self.author} ({self.year}, {estado})"

    def __repr__(self):
        return f"Livro(id={self.id!r}, title={self.title!r})"
