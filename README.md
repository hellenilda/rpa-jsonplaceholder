# RPA de tarefas com JSONPlaceholder

Automação em Python que consulta `/todos`, valida e classifica tarefas e envia
PATCH para marcar tarefas pendentes como concluídas.

## Regras

- `id` deve ser um inteiro positivo, `title` uma string não vazia e `completed`
  um booleano. Registros que não atendem aos critérios são `REJEITADA`.
- `completed=true` é classificada como `FINALIZADA` e não precisa de PATCH.
- `completed=false` é classificada como `PENDENTE` e recebe PATCH com
  `{"completed": true}`.
- Cada requisição tem timeout de 10 segundos e até 3 tentativas, com intervalo
  de 2 segundos entre tentativas. Erros HTTP permanentes (4xx, exceto 408 e
  429) não são repetidos.

O JSONPlaceholder é uma API de demonstração: responde ao PATCH, mas não
persiste a alteração no servidor.

## Execução

1. Crie um ambiente virtual:
   ```bash
   python -m venv venv
   ```

2. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

3. Execute:

   ```bash
   python main.py
   ```

A execução registra operações em `automacao.log` e exibe um relatório com:

- **Consultados:** itens recebidos da API.
- **Processados:** itens avaliados, inclusive os rejeitados.
- **Atualizados:** PATCHs concluídos com sucesso.
- **Ignorados:** tarefas rejeitadas ou já finalizadas.
- **Erros:** falhas finais de consulta ou atualização, após as tentativas.
- **Tempo de execução:** duração total em segundos.

---

## Exemplo de saída

```plaintext
... INFO Consulta concluída: 200 tarefa(s) recebida(s).
... INFO Tarefa 1 classificada como PENDENTE e atualizada para completed=true.
...
... INFO Tarefa 199 já está finalizada; PATCH não necessário.
... INFO Tarefa 200 classificada como PENDENTE e atualizada para completed=true.
... INFO  | Relatório da automação | Consultados: 200 | Processados: 200 | Atualizados: 110 | Ignorados: 90 | Erros: 0 | Tempo de execução: 30.10 segundos
```