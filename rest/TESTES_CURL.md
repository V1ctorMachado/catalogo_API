# Testes com `curl` — API REST de Catálogo de Livros

Todas as saídas abaixo foram **capturadas de execuções reais** do servidor, com
a opção `-i` para exibir também os cabeçalhos da resposta.

**Como reproduzir:** em um terminal, suba o servidor com `python rest_server.py`;
em um segundo terminal, execute os comandos `curl`.

> **Nota para Windows/PowerShell:** use `curl.exe` (com a extensão), pois
> `curl` no PowerShell é apelido de `Invoke-WebRequest`, que tem outra
> sintaxe. Os corpos JSON são enviados por arquivo (`-d @arquivo.json`)
> para evitar que o PowerShell quebre as aspas.

Ao iniciar, o catálogo contém dois livros de exemplo (ids 1 e 2).

---

## Parte 1 — Operações principais

### 1. Listar todos os livros

```bash
curl -i http://127.0.0.1:8000/api/books
```

```
HTTP/1.0 200 OK
Content-Type: application/json; charset=utf-8
Content-Length: 202

[{"id": 1, "title": "Clean Code", "author": "Robert C. Martin", "year": 2008, "available": true},
 {"id": 2, "title": "O Guia do Mochileiro", "author": "Douglas Adams", "year": 1979, "available": false}]
```

`GET` + `/api/books` → **coleção** de livros, código **200 OK**.

---

### 2. Consultar um livro específico

```bash
curl -i http://127.0.0.1:8000/api/books/1
```

```
HTTP/1.0 200 OK
Content-Type: application/json; charset=utf-8

{"id": 1, "title": "Clean Code", "author": "Robert C. Martin", "year": 2008, "available": true}
```

O método é o mesmo do teste anterior; o que muda é a **URI**, que identifica
um item individual em vez da coleção.

---

### 3. Cadastrar um novo livro

Conteúdo de `novo.json`:

```json
{"title": "O Cortico", "author": "Aluisio Azevedo", "year": 1890, "available": true}
```

```bash
curl -i -X POST http://127.0.0.1:8000/api/books \
     -H "Content-Type: application/json" \
     -d @novo.json
```

```
HTTP/1.0 201 Created
Content-Type: application/json; charset=utf-8
Location: /api/books/3

{"id": 3, "title": "O Cortico", "author": "Aluisio Azevedo", "year": 1890, "available": true}
```

Código **201 Created** (não 200): a requisição resultou na criação de um
recurso novo. O cabeçalho **`Location`** informa o endereço onde esse recurso
passou a existir. O `id` foi gerado pelo servidor, não enviado pelo cliente.

---

### 4. Atualizar um livro

Conteúdo de `atualiza.json`:

```json
{"title": "Clean Code", "author": "Robert C. Martin", "year": 2008, "available": false}
```

```bash
curl -i -X PUT http://127.0.0.1:8000/api/books/1 \
     -H "Content-Type: application/json" \
     -d @atualiza.json
```

```
HTTP/1.0 200 OK
Content-Type: application/json; charset=utf-8

{"id": 1, "title": "Clean Code", "author": "Robert C. Martin", "year": 2008, "available": false}
```

O campo `available` passou de `true` para `false`. `PUT` substitui a
representação **completa** do recurso, por isso todos os campos são enviados.

---

### 5. Remover um livro

```bash
curl -i -X DELETE http://127.0.0.1:8000/api/books/2
```

```
HTTP/1.0 204 No Content
```

Código **204**, e a resposta **não possui corpo** — não há representação a
devolver de um recurso que deixou de existir.

---

### 6. Conferindo o estado final

```bash
curl -i http://127.0.0.1:8000/api/books
```

```
HTTP/1.0 200 OK

[{"id": 1, "title": "Clean Code", "author": "Robert C. Martin", "year": 2008, "available": false},
 {"id": 3, "title": "O Cortico", "author": "Aluisio Azevedo", "year": 1890, "available": true}]
```

A coleção reflete as três operações anteriores: o livro 1 atualizado, o
livro 2 removido e o livro 3 criado.

---

## Parte 2 — Situações de erro

### E1. Identificador com formato inválido → 400

```bash
curl -i http://127.0.0.1:8000/api/books/abc
```

```
HTTP/1.0 400 Bad Request

{"error": "Id inválido: deve ser um número inteiro."}
```

### E2. Livro inexistente → 404

```bash
curl -i http://127.0.0.1:8000/api/books/999
```

```
HTTP/1.0 404 Not Found

{"error": "Livro com id 999 não encontrado."}
```

> **E1 vs. E2 — a distinção central.** Em `abc` o problema está na própria
> requisição: o formato do identificador é inválido, daí **400**. Em `999` a
> requisição está bem formada, mas o recurso não existe, daí **404**.

### E3. JSON malformado → 400

```bash
curl -i -X POST http://127.0.0.1:8000/api/books \
     -H "Content-Type: application/json" \
     -d '{"title": "quebrado", '
```

```
HTTP/1.0 400 Bad Request

{"error": "JSON malformado no corpo da requisição."}
```

### E4. Campos obrigatórios ausentes → 400

Enviando apenas `{"title": "Incompleto"}`:

```
HTTP/1.0 400 Bad Request

{"error": "Campos obrigatórios ausentes: author, year."}
```

A mensagem indica **quais** campos faltam, não apenas que algo está errado.

### E5. Tipo de dado incompatível → 400

Enviando `{"title": "X", "author": "Y", "year": "mil oitocentos"}`:

```
HTTP/1.0 400 Bad Request

{"error": "Campo 'year' deve ser do tipo int."}
```

### E6. Atualizar livro inexistente → 404

```bash
curl -i -X PUT http://127.0.0.1:8000/api/books/999 \
     -H "Content-Type: application/json" -d @atualiza.json
```

```
HTTP/1.0 404 Not Found

{"error": "Livro com id 999 não encontrado."}
```

### E7. Remover livro inexistente → 404

```bash
curl -i -X DELETE http://127.0.0.1:8000/api/books/999
```

```
HTTP/1.0 404 Not Found

{"error": "Livro com id 999 não encontrado."}
```

### E8. Rota não definida → 404

```bash
curl -i http://127.0.0.1:8000/api/livros
```

```
HTTP/1.0 404 Not Found

{"error": "Rota não encontrada."}
```

Diferente de E2: aqui não se procura um livro inexistente, e sim uma rota que
a aplicação não reconhece — daí a mensagem distinta.

### E9. Método não permitido na rota → 405

```bash
curl -i -X POST http://127.0.0.1:8000/api/books/1
```

```
HTTP/1.0 405 Method Not Allowed
Allow: GET, PUT, DELETE

{"error": "Método POST não permitido nesta rota."}
```

Criar é uma operação da **coleção**, não de um item específico. A rota existe,
mas não aceita esse verbo — por isso **405** e não 404. O cabeçalho `Allow`
informa quais métodos seriam aceitos ali.

### E10. Content-Type não suportado → 415

```bash
curl -i -X POST http://127.0.0.1:8000/api/books \
     -H "Content-Type: text/plain" -d "texto"
```

```
HTTP/1.0 415 Unsupported Media Type

{"error": "Content-Type 'text/plain' não suportado; use application/json."}
```

### E11. Requisição sem `Content-Length` → 411

Este caso não é reproduzível com `curl`, que sempre calcula e envia o
cabeçalho. Foi verificado enviando a requisição por um socket bruto:

```
POST /api/books HTTP/1.0
Host: 127.0.0.1:8000
Content-Type: application/json

```

```
HTTP/1.0 411 Length Required

{"error": "Cabeçalho Content-Length é obrigatório."}
```

Sem o `Content-Length`, o servidor não tem como saber onde o corpo da
requisição termina — o `rfile` é um fluxo, não um texto delimitado. Isso é
diferente de enviar o cabeçalho com um corpo vazio, situação em que a
requisição é interpretável e a resposta é **400**:

```
HTTP/1.0 400 Bad Request

{"error": "Corpo da requisição vazio; esperado um JSON."}
```

---

## Resumo dos testes

| # | Método | URI | Dados enviados | Status | Resposta |
|---|---|---|---|---|---|
| 1 | GET | `/api/books` | — | 200 | coleção de livros |
| 2 | GET | `/api/books/1` | — | 200 | representação do livro 1 |
| 3 | POST | `/api/books` | JSON do livro | 201 | livro criado + `Location` |
| 4 | PUT | `/api/books/1` | JSON completo | 200 | livro atualizado |
| 5 | DELETE | `/api/books/2` | — | 204 | sem corpo |
| E1 | GET | `/api/books/abc` | — | 400 | id inválido |
| E2 | GET | `/api/books/999` | — | 404 | livro não encontrado |
| E3 | POST | `/api/books` | JSON malformado | 400 | JSON malformado |
| E4 | POST | `/api/books` | campos faltando | 400 | campos ausentes |
| E5 | POST | `/api/books` | `year` como texto | 400 | tipo incompatível |
| E6 | PUT | `/api/books/999` | JSON completo | 404 | livro não encontrado |
| E7 | DELETE | `/api/books/999` | — | 404 | livro não encontrado |
| E8 | GET | `/api/livros` | — | 404 | rota não encontrada |
| E9 | POST | `/api/books/1` | — | 405 | método não permitido |
| E10 | POST | `/api/books` | `text/plain` | 415 | tipo de mídia não suportado |
| E11 | POST | `/api/books` | sem `Content-Length` | 411 | cabeçalho obrigatório |

Toda resposta da API — de sucesso ou de erro — é JSON, e todo erro usa o mesmo
envelope `{"error": "..."}`, de modo que o cliente nunca precisa tratar dois
formatos diferentes.
