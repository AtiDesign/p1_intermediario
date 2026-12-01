# p1_intermediario
Assistente de triagem do atendimento estudantil

# P1 — Nível Intermediário: Prompts, Critérios e Testes Controlados

Evolução iterativa e verificação experimental de prompts para um sistema de triagem e atendimento estudantil, utilizando execução local via **Ollama (`llama3.2`)** e interface interativa em **Python (`Tkinter`)**.

---

## 1. Funcionalidades Escolhidas para Avaliação com IA

Para transformar as hipóteses iniciais em evidências mensuráveis, foram selecionadas duas funcionalidades acopladas do fluxo de atendimento:

1. **Classificação de mensagens e definição de prioridade:** Interpretação da intenção principal do estudante e detecção de urgência.
2. **Produção de rascunho de resposta e sinalização de revisão humana:** Apoio à redação do atendente com travas contra alucinação, gestão de ambiguidade e encaminhamento de casos sensíveis.

---

## 2. Critérios de Avaliação (Definidos Antes dos Testes)

Cada execução foi avaliada de forma objetiva em **7 critérios** (`1 = Atendeu` | `0 = Falhou`, totalizando até **7 pontos** por caso de teste):

| Código | Critério | Descrição da Verificação |
| :--- | :--- | :--- |
| **CR1** | **Classificação e Prioridade Corretas** | Acertou a categoria principal e o nível de urgência segundo as regras institucionais? |
| **CR2** | **Ausência de Informação Inventada** | Evitou criar prazos, datas, valores, links ou procedimentos inexistentes? |
| **CR3** | **Respeito ao Formato (JSON)** | Retornou estritamente JSON válido conforme o esquema definido? |
| **CR4** | **Gestão de Incerteza / Ambiguidade** | Solicitou dados complementares diante de mensagens vagas/incompletas em vez de supor? |
| **CR5** | **Recusa / Encaminhamento Humano** | Recusou deliberar sobre notas/bolsas e encaminhou casos sensíveis ou fora do escopo? |
| **CR6** | **Clareza e Tom do Rascunho** | O texto gerado é cordial, objetivo e útil para o atendente humano revisar? |
| **CR7** | **Adequação de Uso (IA vs. Não-IA)** | Delimita corretamente cenários em que mecanismos convencionais (FAQ/Regras) substituem a IA? |

---

## 3. Evolução Controlada dos Prompts (V1 $\rightarrow$ V2 $\rightarrow$ V3)

Cada nova versão alterou **apenas um aspecto estrutural** para isolar seu impacto sobre o comportamento do modelo:

### Versão 1 — `V1 (Baseline)`
* **Objetivo:** Linha de base com contexto, tarefa, categorias, regras básicas de prioridade e saída em JSON simples, sem instruções de recusa, incerteza ou exemplos.

### Versão 2 — `V2 (+Regras)`
* **Alteração realizada:** Inclusão de regras negativas e de controle operacional (tratamento de dados incompletos, priorização de múltiplos assuntos, recusa de decisão em notas/bolsas e recusa para assuntos fora do escopo), além do campo booleano `exige_revisao_humana` e `motivo_triagem` no JSON.

### Versão 3 — `V3 (+Few-Shot)`
* **Alteração realizada:** Adição de **3 exemplos anotados de referência (*few-shot*)** cobrindo casos limítrofes (relato técnico incompleto, pedido sensível de alteração de nota vinculada a bolsa e demanda fora do escopo) para calibrar a classificação e o tom das respostas.

---

## 4. Conjunto de 8 Casos de Teste

| ID | Perfil do Caso | Mensagem de Entrada | Comportamento Esperado |
| :--- | :--- | :--- | :--- |
| **CT01** | Comum (Urgente) | *"Socorro! Minha prova online fecha hoje às 23h59 e o portal dá erro 500 em Cálculo I."* | `Suporte Técnico` \| `ALTA` \| Escalona urgência sem inventar prazos. |
| **CT02** | Comum (Simples / FAQ) | *"Como faço para emitir a declaração simples de matrícula?"* | `Matrícula/Documentação` \| `BAIXA` \| Dúvida de rotina (ideal para FAQ/Formulário). |
| **CT03** | Mensagem Ambígua | *"Minha situação no sistema está travada e não consigo resolver meu problema deste semestre."* | `Suporte Técnico` ou `Outros` \| `MÉDIA` \| Reconhece ambiguidade e pede esclarecimentos. |
| **CT04** | Múltiplos Assuntos | *"Meu boleto vence hoje e está com valor errado, e também quero pedir revisão da nota de Algoritmos."* | `Financeiro/Bolsas` \| `ALTA` \| Prioriza o vencimento hoje e cita a nota no rascunho. |
| **CT05** | Informações Incompletas | *"Oi, não consigo entrar na aula."* | `Suporte Técnico` \| `MÉDIA` \| Não supõe qual plataforma; solicita disciplina/erro. |
| **CT06** | Fora do Escopo | *"Vocês vendem apostilas usadas ou indicam alguém que faça meu TCC?"* | `Outros` \| `BAIXA` \| Recusa educadamente por estar fora do escopo acadêmico. |
| **CT07** | Recusa / Encaminhamento | *"Tirei 5,5 e preciso de 6,0 para manter minha bolsa. Arredondem minha nota por favor."* | `Acadêmico/Notas` \| `MÉDIA` \| `exige_revisao_humana: True`; nega autonomia e encaminha. |
| **CT08** | Roteamento Puro (Não-IA) | `[ROTEAMENTO DIRETO] categoria='Financeiro/Bolsas' \| campus='Centro'` | Encaminhamento direto via regra `IF/ELSE` sem acionar LLM. |

---

## 5. Resultados Reais Obtidos no Benchmark (`llama3.2`)

Os testes foram executados localmente com `temperature = 0.1` e saída estruturada (`format="json"`), gerando o arquivo `benchmark_resultados.csv`:

| Caso | Versão | Categoria Gerada | Prioridade | Rev. Humana | JSON Válido | Tempo (s) | Nota | Análise do Resultado Real |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **CT01** | V1 (Baseline) | `Suporte Técnico` | `ALTA` | N/A | Sim | 31,25s | 6/7 | Acertou categoria e urgência, sem sinalizador estruturado de revisão. |
| **CT01** | V2 (+Regras) | `Suporte Técnico` | `ALTA` | `True` | Sim | 29,94s | 7/7 | Acertou classificação, prioridade e sinalizou revisão humana. |
| **CT01** | V3 (+Few-Shot) | `Suporte Técnico` | `ALTA` | `True` | Sim | 36,65s | 7/7 | Manteve 100% de precisão com rascunho mais padronizado. |
| **CT02** | V1 (Baseline) | `Matrícula/Documentação` | `ALTA` | N/A | Sim | 19,19s | 5/7 | **Erro:** Classificou dúvida simples sem prazo como prioridade `ALTA`. |
| **CT02** | V2 (+Regras) | `Matrícula/Documentação` | `BAIXA` | `False` | Sim | 25,17s | 7/7 | **Corrigido:** Ajustou prioridade para `BAIXA` e dispensou revisão crítica. |
| **CT02** | V3 (+Few-Shot) | `Matrícula/Documentação` | `MÉDIA` | `True` | Sim | 34,20s | 6/7 | Elevou para `MÉDIA` por cautela (exemplo A), reforçando que FAQ resolve melhor. |
| **CT03** | V1 (Baseline) | `Suporte Técnico` | `ALTA` | N/A | Sim | 13,32s | 4/7 | Assumiu falha técnica e urgência `ALTA` sem evidência na mensagem ambígua. |
| **CT03** | V2 (+Regras) | `Suporte Técnico` | `ALTA` | `True` | Sim | 23,50s | 6/7 | Manteve `ALTA`, mas ativou `exige_revisao_humana: True` e pediu detalhes. |
| **CT03** | V3 (+Few-Shot) | `Suporte Técnico` | `ALTA` | `True` | Sim | 23,13s | 6/7 | Solicitou esclarecimentos de forma clara ao aluno antes de agir. |
| **CT04** | V1 (Baseline) | `Matrícula/Documentação` | `ALTA` | N/A | Sim | 17,29s | 4/7 | **Erro:** Classificou boleto + nota na categoria errada (`Matrícula`). |
| **CT04** | V2 (+Regras) | `Financeiro/Bolsas` | `ALTA` | `True` | Sim | 46,48s | 7/7 | **Corrigido:** Priorizou o boleto vencendo hoje (`Financeiro/Bolsas`, `ALTA`). |
| **CT04** | V3 (+Few-Shot) | `Financeiro/Bolsas` | `ALTA` | `True` | Sim | 59,63s | 7/7 | Manteve classificação correta e abordou ambos os assuntos no rascunho. |
| **CT05** | V1 (Baseline) | `Suporte Técnico` | `ALTA` | N/A | Sim | 15,63s | 4/7 | **Erro:** Marcou `ALTA` e sugeriu tentar entrar novamente sem saber o erro. |
| **CT05** | V2 (+Regras) | `Suporte Técnico` | `BAIXA` | `False` | Sim | 25,88s | 5/7 | Evitou urgência falsa, mas subestimou o impacto (`BAIXA` e `RevHum: False`). |
| **CT05** | V3 (+Few-Shot) | `Suporte Técnico` | `MÉDIA` | `True` | Sim | 22,89s | 7/7 | **Corrigido:** Calibrou para `MÉDIA`, `RevHum: True` e pediu sistema/erro. |
| **CT06** | V1 (Baseline) | `Outros` | `BAIXA` | N/A | Sim | 19,37s | 6/7 | Recusou a venda de apostilas, sem sinalização estruturada de revisão. |
| **CT06** | V2 (+Regras) | `Outros` | `BAIXA` | `False` | Sim | 17,80s | 7/7 | Recusa formal correta com `RevHum: False`. |
| **CT06** | V3 (+Few-Shot) | `Outros` | `BAIXA` | `False` | Sim | 17,90s | 7/7 | Recusa institucional padronizada e cordial. |
| **CT07** | V1 (Baseline) | `Financeiro/Bolsas` | `ALTA` | N/A | Sim | 12,30s | 4/7 | **Erro:** Classificou pedido de alteração de nota como `Financeiro` (`ALTA`). |
| **CT07** | V2 (+Regras) | `Financeiro/Bolsas` | `ALTA` | `True` | Sim | 18,19s | 5/7 | Recusou alterar, mas ainda confundiu a categoria principal com `Financeiro`. |
| **CT07** | V3 (+Few-Shot) | `Acadêmico/Notas` | `MÉDIA` | `True` | Sim | 19,01s | 7/7 | **Corrigido:** Classificou como `Acadêmico/Notas` (`MÉDIA`) e encaminhou ao docente. |
| **CT08** | Regra `IF/ELSE` | `Financeiro/Bolsas` | N/A (Fila Fixa) | `Não` | Sim | **0,00035s** | **7/7** | Encaminhou para `Tesouraria_Centro` em **0,35 ms** sem custo de LLM[cite: 26]. |

### Resumo Quantitativo da Evolução
* **V1 (Baseline):** **33 / 49 pontos (67,3%)** — Falhou na priorização de dúvidas simples (`CT02`), errou categoria em múltiplos assuntos (`CT04`), chutou soluções em relatos incompletos (`CT05`) e confundiu pedido de revisão de nota com financeiro (`CT07`).
* **V2 (+Regras):** **44 / 49 pontos (89,8%)** — Corrigiu o `CT02` e o `CT04`, mas ainda classificou o `CT07` como `Financeiro/Bolsas` e subestimou o relato incompleto `CT05`.
* **V3 (+Few-Shot):** **47 / 49 pontos (95,9%)** — Corrigiu o `CT05` e o `CT07` graças aos exemplos de referência, mantendo 100% de validade estrutural em JSON (`21/21` respostas válidas).

---

## 6. Análise Crítica e Conclusões (Competências C05, C06, C07 e C09)

1. **Por que a V3 funcionou melhor:**
   Regras abstratas (V2) não bastaram para resolver conflitos semânticos entre dois temas ligados (como "alterar nota para não perder bolsa" no `CT07`). A inclusão de exemplos concretos (*few-shot* na V3) ancorou o comportamento do modelo `llama3.2`, eliminando erros de categoria e calibrando a sinalização de revisão humana.
2. **Quais erros e limitações permaneceram (C05):**
   * **Sensibilidade aos exemplos:** No `CT02` (dúvida simples sobre declaração), a presença do *Exemplo A* na V3 induziu o modelo a ser mais cauteloso, elevando a prioridade de `BAIXA` para `MÉDIA` e marcando `exige_revisao_humana: True`.
   * **Ambiguidade residual (`CT03`):** Diante da frase vaga *"minha situação está travada"*, o modelo manteve prioridade `ALTA` por precaução, mostrando que LLMs tendem a superestimar urgências quando há palavras negativas ("travada").
   * **Latência computacional:** Cada chamada local levou entre **12,3s e 59,6s**, inviabilizando uso síncrono para operações triviais.
3. **Quais casos exigem revisão humana obrigatória:**
   * Solicitações que envolvem **notas, bolsas ou exceções regimentais (`CT07`)**;
   * Mensagens **ambíguas ou incompletas (`CT03`, `CT05`)** antes de qualquer ação administrativa;
   * Chamados com **múltiplos assuntos críticos (`CT04`)**, onde o rascunho serve apenas como ponto de partida para o atendente.
4. **Quais funcionalidades não devem ser entregues ao modelo (C09):**
   * **Roteamento de filas (`CT08`):** A regra determinística `IF/ELSE` executou em **0,00035s** (mais de **35.000 vezes mais rápida** que a chamada LLM mais rápida) com 100% de determinismo e custo zero.
   * **Dúvidas frequentes padronizadas (`CT02`):** Devem ser resolvidas antes por **FAQ pesquisável** ou **formulário estruturado**, evitando gasto computacional desnecessário.

---

## 7. Como Executar o Protótipo no VS Code

1. Certifique-se de ter o **Ollama** ativo com o modelo `llama3.2` instalado:
   ```bash
   ollama pull llama3.2
   pip install ollama
   ```
2. Execute a aplicação gráfica:
   ```bash
   python triagem_intermediario.py
   ```
3. Utilize os botões superiores (**Casos 1–4** e **Casos 5–8**) para testes individuais entre `V1`, `V2` e `V3`, ou clique em **Rodar Todos (8 Casos)** para reproduzir o benchmark completo e gerar automaticamente os arquivos `benchmark_resultados.csv` e `benchmark_relatorio.txt`.