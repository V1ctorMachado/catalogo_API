# Pensando como um Projetista de APIs

Respostas às questões propostas ao final do desafio, fundamentadas nas
decisões efetivamente tomadas durante a implementação desta API. Cada
resposta indica onde a decisão aparece no código e, quando aplicável, a
evidência obtida nos testes com `curl`.

---

## 1. Por que `/api/books/1` representa um recurso diferente de `/api/books`?

Porque um **recurso** é uma abstração identificável dentro do sistema, e
esses dois endereços identificam abstrações distintas:

- `/api/books` identifica a **coleção** — o catálogo como um todo;
- `/api/books/1` identifica um **item** — um livro específico.

A diferença não é de "granularidade de dados", é de identidade. São conceitos
distintos, e isso fica visível na forma da representação transferida: a
coleção devolve um **array** JSON; o item devolve um **objeto**.

```
GET /api/books    → [{"id": 1, ...}, {"id": 2, ...}]
GET /api/books/1  → {"id": 1, "title": "Clean Code", ...}
```

A consequência prática mais importante é que **cada recurso aceita um
conjunto próprio de operações**. Não se cria um livro em `/api/books/1`,
porque o identificador `1` é gerado pelo servidor no momento da criação — ele
ainda não existe para ser o alvo da requisição. Da mesma forma, não se
substitui ou se remove "a coleção inteira".

Na implementação, essa distinção é feita por duas expressões regulares
distintas (`server/handler.py`):

```python
ROTA_COLECAO = re.compile(r"^/api/books/?$")
ROTA_ITEM    = re.compile(r"^/api/books/([^/]+)/?$")
```

e cada método HTTP consulta a rota antes de decidir se a operação se aplica.
Quando o verbo não corresponde ao recurso, a resposta é **405 Method Not
Allowed** acompanhada do cabeçalho `Allow` — e não 404, já que a rota existe:

```
POST /api/books/1  →  405 Method Not Allowed
                      Allow: GET, PUT, DELETE
```

Uma observação de projeto: a modelagem por regex também garante que
`/api/books/1/loans` seja tratado como **rota inexistente (404)**, e não como
"id inválido". Uma implementação que extraísse o identificador com
`path.split("/")[-1]` interpretaria `loans` como o id e responderia 400 — uma
mensagem enganosa, porque o problema não está no identificador.

---

## 2. Por que o método `GET` é utilizado para consultar livros?

Porque o método HTTP expressa a **intenção semântica** da requisição, e a
intenção de `GET` é obter uma representação de um recurso sem modificá-lo.

Duas propriedades definidas pelo protocolo justificam a escolha:

- **Segurança** (*safe*): `GET` não deve produzir efeitos colaterais sobre o
  estado do recurso. O cliente pode emitir a requisição sem receio.
- **Idempotência**: repetir a mesma requisição `GET` produz o mesmo resultado.

Essas garantias não são meramente decorativas — a infraestrutura da Web conta
com elas. Navegadores pré-carregam links, proxies e CDNs armazenam respostas
em cache, e mecanismos de busca percorrem endereços automaticamente. Todos
esses comportamentos partem do pressuposto de que um `GET` é seguro. Uma API
que alterasse dados em resposta a `GET` quebraria essa expectativa de forma
silenciosa e imprevisível.

Vale notar o que o capítulo destaca: `GET /api/books/1` **não significa
"executar a função `getLivro()`"**. A requisição expressa a intenção de obter
uma representação do recurso identificado por aquele URI. A implementação
interna — dicionário em memória, banco de dados, arquivo — é uma decisão que
o cliente não precisa conhecer.

Na implementação, `do_GET` apenas lê do catálogo e serializa; nenhum caminho
de execução modifica o acervo.

---

## 3. Por que o método `POST` é utilizado para criar um novo livro?

Porque `POST` expressa a intenção de **submeter dados para processamento**
pelo recurso-alvo, frequentemente resultando na criação de um recurso
subordinado. É o verbo apropriado quando o cliente **não sabe** qual será o
endereço do recurso criado — e não sabe porque o identificador é gerado pelo
servidor.

Essa é a diferença essencial em relação ao `PUT`:

| | `POST /api/books` | `PUT /api/books/1` |
|---|---|---|
| Alvo | a coleção | um item específico |
| Quem define o id | o servidor | o cliente, na URI |
| Repetir a requisição | cria **outro** livro | mantém o **mesmo** estado |

`POST` **não é idempotente**, e isso é uma consequência direta da sua
semântica: enviar o mesmo livro duas vezes produz dois registros distintos,
com identificadores diferentes. É o comportamento correto para "cadastre mais
um".

A resposta reflete a criação com **201 Created** (não 200) e informa o
endereço do novo recurso no cabeçalho `Location`:

```
POST /api/books  →  201 Created
                    Location: /api/books/3

                    {"id": 3, "title": "O Cortico", ...}
```

O `201` carrega uma informação que o `200` não carrega: algo que não existia
passou a existir. O `Location` completa a mensagem dizendo **onde** — o
cliente não precisa adivinhar o identificador nem consultar a coleção inteira
para descobri-lo.

Na implementação (`server/handler.py`), a criação delega ao repositório a
atribuição do identificador:

```python
livro = Livro.a_partir_de_dict(dados)
self.catalogo.adicionar(livro)          # aqui o id é gerado
return self.enviar_json(201, livro.to_dict(),
                        {"Location": f"/api/books/{livro.id}"})
```

---

## 4. Qual é a diferença entre `400 Bad Request` e `404 Not Found`?

Ambos pertencem à classe `4xx` — erros atribuídos à requisição do cliente —
mas apontam para problemas de natureza diferente:

- **400 Bad Request**: a requisição em si está malformada. O servidor não
  consegue nem sequer interpretá-la o suficiente para procurar algo.
- **404 Not Found**: a requisição está perfeitamente bem formada, mas o
  recurso solicitado não foi encontrado.

A distinção fica evidente ao comparar dois testes:

```
GET /api/books/abc  →  400  {"error": "Id inválido: deve ser um número inteiro."}
GET /api/books/999  →  404  {"error": "Livro com id 999 não encontrado."}
```

Em `abc`, não faz sentido nem iniciar a busca: `abc` não é um identificador
válido nesta API. Em `999`, a busca foi realizada e simplesmente não havia
nada naquele endereço.

Essa diferença é útil ao cliente porque implica **ações corretivas
distintas**: diante de um 400, corrija a requisição; diante de um 404, o
endereço está certo, mas o recurso não existe (ou deixou de existir).

Na implementação, a separação é deliberada e ocorre em duas etapas
independentes, nesta ordem:

```python
if not bruto.isdigit():                                    # formato → 400
    return self.enviar_erro(400, "Id inválido: ...")

livro = self.catalogo.buscar(int(bruto))
if livro is None:                                          # existência → 404
    return self.enviar_erro(404, f"Livro com id {bruto} não encontrado.")
```

A API distingue ainda dois tipos de 404, com mensagens diferentes para causas
diferentes:

```
GET /api/books/999  →  404  {"error": "Livro com id 999 não encontrado."}
GET /api/livros     →  404  {"error": "Rota não encontrada."}
```

No primeiro caso procura-se um recurso inexistente; no segundo, uma rota que
a aplicação não reconhece.

Também vale registrar o que **não** é 400: um problema no processamento
interno do servidor pertence à classe `5xx`. Entrada inválida do cliente
nunca deve resultar em 500 — por isso a leitura do corpo trata
`json.JSONDecodeError` explicitamente, em vez de deixar a exceção propagar.

---

## 5. Por que uma exclusão realizada com sucesso pode retornar `204 No Content`?

Porque `204` significa exatamente: a requisição foi processada com sucesso e
**não há conteúdo a ser transferido no corpo da resposta**.

É a resposta semanticamente adequada para uma remoção. Após um `DELETE`
bem-sucedido, o recurso deixou de existir — não há representação dele para
devolver. Retornar `200 OK` com o livro removido no corpo seria contraditório:
transferir a representação de algo que a própria requisição acabou de
eliminar.

Um ponto de atenção: `204` **não** significa "resposta com corpo vazio". A
semântica é mais forte — significa que não existe corpo. Por isso a
implementação não envia nenhum byte após os cabeçalhos:

```
DELETE /api/books/2  →  HTTP/1.0 204 No Content
                        (sem corpo)
```

O par de testes abaixo demonstra o comportamento completo:

```
DELETE /api/books/2  →  204  (removido)
DELETE /api/books/2  →  404  {"error": "Livro com id 2 não encontrado."}
```

A segunda chamada retorna 404 porque o recurso já não existe. Vale observar
que `DELETE` é **idempotente** quanto ao *estado*: após a primeira chamada, o
livro está removido, e nenhuma repetição altera isso — ainda que o código de
status difira, porque ele descreve o resultado *daquela* requisição, não o
estado final do sistema.

---

## 6. O que aconteceria com os livros cadastrados se o servidor fosse encerrado?

**Todos os dados criados em tempo de execução seriam perdidos.** O catálogo
existe apenas na memória do processo: é um dicionário Python encapsulado no
objeto `CatalogoLivros`. Quando o processo termina, essa memória é liberada
pelo sistema operacional.

Isso foi verificado empiricamente. No primeiro ciclo, um livro foi criado:

```
POST /api/books  →  201  {"id": 3, "title": "Dom Casmurro", ...}

GET /api/books   →  [{"id": 1, ...}, {"id": 2, ...}, {"id": 3, "Dom Casmurro"}]
```

O servidor foi encerrado e iniciado novamente, com o mesmo código:

```
GET /api/books    →  [{"id": 1, ...}, {"id": 2, ...}]
GET /api/books/3  →  404  {"error": "Livro com id 3 não encontrado."}
```

Os dois livros que reaparecem **não sobreviveram** ao reinício: são recriados
a cada inicialização pelo método `popular_exemplos()`, chamado em `rest_server.py`.
Dom Casmurro, criado via API, desapareceu.

Um detalhe relevante: o contador de identificadores também é reiniciado. O
próximo livro criado receberá novamente o id 3 — o mesmo endereço
`/api/books/3` passará a designar um livro diferente. Em um sistema com
persistência, isso seria um problema sério, já que URIs devem manter
estabilidade referencial.

Vale distinguir duas coisas que o capítulo separa com cuidado: essa
volatilidade **não** decorre da restrição REST de ausência de estado. Aquela
restrição trata de *estado de sessão* — o servidor não deve depender de
contexto acumulado entre requisições para interpretar a próxima. Dados
pertencentes aos próprios recursos podem ser persistidos normalmente. A perda
aqui é uma consequência da decisão de implementação (armazenamento em
memória), não do estilo arquitetônico.

---

## 7. Quais limitações existem em uma aplicação que mantém seus dados exclusivamente em memória?

**Durabilidade.** Nenhum dado sobrevive ao encerramento do processo — seja um
`Ctrl+C`, uma falha, uma reinicialização da máquina ou um deploy. Não há
recuperação possível, porque não há registro em nenhum meio persistente.

**Escalabilidade horizontal.** Não é possível executar múltiplas instâncias
da aplicação atrás de um balanceador de carga: cada processo teria seu próprio
catálogo, e requisições do mesmo cliente veriam dados diferentes conforme a
instância que as atendesse. Um livro criado na instância A simplesmente não
existiria na instância B. Isso anula, na prática, a propriedade de
escalabilidade que o estilo REST procura viabilizar.

**Capacidade.** O acervo inteiro precisa caber na memória RAM disponível. Não
há paginação para disco nem carregamento sob demanda.

**Concorrência.** Esta aplicação usa `ThreadingHTTPServer`, e portanto atende
requisições simultâneas em threads distintas que compartilham o mesmo
dicionário. Operações de escrita concorrentes sobre a mesma estrutura podem
gerar condições de corrida — por exemplo, dois `POST` simultâneos disputando
o mesmo identificador. Um banco de dados ofereceria controle de transações e
isolamento; aqui não há nenhum mecanismo de sincronização explícito.

**Consultas.** Buscar por autor, filtrar por ano ou ordenar exige percorrer
toda a coleção em Python. Não há índices, e o custo cresce linearmente com o
número de livros.

**Auditoria e integridade.** Não há histórico de alterações, backup ou
possibilidade de restaurar um estado anterior.

É importante registrar que essas limitações são **aceitáveis no escopo deste
desafio**, cujo objetivo é tornar visíveis os mecanismos de HTTP e da
modelagem orientada a recursos — não construir infraestrutura de produção.

O ponto de projeto que merece destaque é que a arquitetura adotada torna essa
troca viável sem reescrever a API. Todo o acesso aos dados está isolado em
`repository/catalogo.py`, e a camada HTTP conversa apenas com os métodos
`listar()`, `buscar()`, `adicionar()`, `substituir()` e `remover()`. O
dicionário é privado (`__livros`) e não vaza para o restante do sistema.
Substituir memória por SQLite exigiria reimplementar apenas esse módulo — o
`handler.py` continuaria idêntico, porque nunca soube como os livros estavam
sendo armazenados.

Essa é, afinal, a mesma ideia que sustenta a resposta da questão 1: o recurso
é um conceito da arquitetura; a forma de armazená-lo é uma decisão de
implementação, e o cliente da API não deve depender dela.
