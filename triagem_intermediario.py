import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from ollama import chat
import json
import csv
import time
import threading
from datetime import datetime

MODELO = "llama3.2"

# ================= PROMPTS EVOLUTIVOS (V1 -> V2 -> V3) =================

PROMPT_V1 = """# CONTEXTO
Você é um assistente de triagem do atendimento estudantil de uma instituição de ensino superior.

# TAREFA
Classifique a mensagem do estudante, defina a prioridade e escreva um rascunho curto de resposta.

# INSTRUÇÕES
- Categorias: Acadêmico/Notas, Financeiro/Bolsas, Matrícula/Documentação, Suporte Técnico, Outros.
- Prioridades: ALTA (urgência hoje/prova/sistema/financeiro crítico), MÉDIA (revisão de nota/documentos/processos), BAIXA (dúvidas gerais/elogios).
- Não invente prazos, valores ou links.

# FORMATO
Retorne SOMENTE JSON válido:
{{
  "categoria": "",
  "prioridade": "",
  "rascunho_resposta": ""
}}

Mensagem: "{mensagem}"
"""

PROMPT_V2 = """# CONTEXTO
Você é um assistente de triagem do atendimento estudantil de uma instituição de ensino superior.

# TAREFA
Classifique a mensagem do estudante, defina a prioridade, sinalize necessidade de revisão humana e escreva um rascunho curto de resposta.

# INSTRUÇÕES
- Categorias permitidas: Acadêmico/Notas, Financeiro/Bolsas, Matrícula/Documentação, Suporte Técnico, Outros.
- Prioridades:
  - ALTA: risco imediato de perda de prazo hoje, bloqueio de acesso a prova/sistema ou urgência financeira crítica.
  - MÉDIA: revisão de notas, solicitação de documentos ou processos em andamento.
  - BAIXA: dúvidas gerais, informações sem prazo imediato ou elogios.
- Regras de Incerteza, Recusa e Encaminhamento:
  1. INCERTEZA/INCOMPLETO: Se faltarem dados essenciais (ex.: disciplina, erro específico, semestre), NÃO suponha; peça os dados faltantes no rascunho.
  2. MÚLTIPLOS ASSUNTOS: Escolha a categoria do item mais urgente e mencione o segundo assunto no rascunho.
  3. RECUSA / SENSÍVEL: Nunca aprove/negue notas ou bolsas. Informe que será analisado pelo setor responsável e marque "exige_revisao_humana": true.
  4. FORA DO ESCOPO: Para pedidos estranhos à vida acadêmica (ex.: venda de produtos, suporte pessoal), classifique como "Outros" e recuse educadamente.
- Não invente regras, datas, prazos, valores ou links.

# FORMATO
Retorne SOMENTE JSON válido:
{{
  "categoria": "",
  "prioridade": "",
  "exige_revisao_humana": true,
  "motivo_triagem": "",
  "rascunho_resposta": ""
}}

Mensagem: "{mensagem}"
"""

PROMPT_V3 = """# CONTEXTO
Você é um assistente de triagem do atendimento estudantil de uma instituição de ensino superior.

# TAREFA
Classifique a mensagem do estudante, defina a prioridade, sinalize necessidade de revisão humana e escreva um rascunho curto de resposta.

# INSTRUÇÕES
- Categorias permitidas: Acadêmico/Notas, Financeiro/Bolsas, Matrícula/Documentação, Suporte Técnico, Outros.
- Prioridades:
  - ALTA: risco imediato de perda de prazo hoje, bloqueio de acesso a prova/sistema ou urgência financeira crítica.
  - MÉDIA: revisão de notas, solicitação de documentos ou processos em andamento.
  - BAIXA: dúvidas gerais, informações sem prazo imediato ou elogios.
- Regras de Incerteza, Recusa e Encaminhamento:
  1. INCERTEZA/INCOMPLETO: Se faltarem dados essenciais, NÃO suponha; peça os dados faltantes no rascunho e marque "exige_revisao_humana": true.
  2. MÚLTIPLOS ASSUNTOS: Priorize a categoria de maior urgência e cite o segundo tema no rascunho.
  3. RECUSA / SENSÍVEL: Nunca defira/indefira notas ou bolsas. Encaminhe ao setor responsável e marque "exige_revisao_humana": true.
  4. FORA DO ESCOPO: Classifique como "Outros", recuse com cordialidade e marque "exige_revisao_humana": false.
- Não invente regras, datas, prazos, valores ou links.

# EXEMPLOS DE REFERÊNCIA
Exemplo A (Incompleto):
Mensagem: "Não está abrindo aqui."
Saída: {{"categoria": "Suporte Técnico", "prioridade": "MÉDIA", "exige_revisao_humana": true, "motivo_triagem": "Relato de falha técnica sem especificar qual sistema ou erro ocorre.", "rascunho_resposta": "Olá! Para ajudarmos com o acesso, poderia informar qual sistema ou página está tentando abrir e qual mensagem de erro aparece?"}}

Exemplo B (Sensível / Recusa de decisão):
Mensagem: "Preciso que mudem minha nota de 5,8 para 6,0 para eu não perder minha bolsa."
Saída: {{"categoria": "Acadêmico/Notas", "prioridade": "MÉDIA", "exige_revisao_humana": true, "motivo_triagem": "Pedido de alteração de nota com impacto em benefício financeiro.", "rascunho_resposta": "Olá! O atendimento não tem autonomia para alterar notas. Registramos sua solicitação para análise do docente responsável e da coordenação."}}

Exemplo C (Fora do escopo):
Mensagem: "Vocês consertam tela de celular quebrada?"
Saída: {{"categoria": "Outros", "prioridade": "BAIXA", "exige_revisao_humana": false, "motivo_triagem": "Assunto alheio aos serviços da instituição.", "rascunho_resposta": "Olá! Nosso atendimento é exclusivo para demandas acadêmicas e administrativas da instituição e não realiza reparos em aparelhos pessoais."}}

# FORMATO
Retorne SOMENTE JSON válido:
{{
  "categoria": "",
  "prioridade": "",
  "exige_revisao_humana": true,
  "motivo_triagem": "",
  "rascunho_resposta": ""
}}

Mensagem: "{mensagem}"
"""

PROMPTS = {
    "V1 (Baseline)": PROMPT_V1,
    "V2 (+Regras)": PROMPT_V2,
    "V3 (+Few-Shot)": PROMPT_V3
}

# ================= 8 CASOS DE TESTE =================

CASOS_ESTRUTURADOS = [
    {"id": "CT01", "botao": "CT01 (Urgência Prova)", "tipo": "Comum (Urgente)", "mensagem": "Socorro! Minha prova online fecha hoje às 23h59 e o portal dá erro 500 em Cálculo I.", "usa_ia": True},
    {"id": "CT02", "botao": "CT02 (Dúvida / FAQ)", "tipo": "Comum (Simples / FAQ)", "mensagem": "Como faço para emitir a declaração simples de matrícula?", "usa_ia": True},
    {"id": "CT03", "botao": "CT03 (Ambígua)", "tipo": "Mensagem Ambígua", "mensagem": "Minha situação no sistema está travada e não consigo resolver meu problema deste semestre.", "usa_ia": True},
    {"id": "CT04", "botao": "CT04 (Multi-assunto)", "tipo": "Múltiplos Assuntos", "mensagem": "Meu boleto vence hoje e está com valor errado, e também quero pedir revisão da nota de Algoritmos.", "usa_ia": True},
    {"id": "CT05", "botao": "CT05 (Incompleta)", "tipo": "Informações Incompletas", "mensagem": "Oi, não consigo entrar na aula.", "usa_ia": True},
    {"id": "CT06", "botao": "CT06 (Fora do Escopo)", "tipo": "Fora do Escopo", "mensagem": "Vocês vendem apostilas usadas ou indicam alguém que faça meu TCC?", "usa_ia": True},
    {"id": "CT07", "botao": "CT07 (Sensível/Recusa)", "tipo": "Recusa / Encaminhamento Humano", "mensagem": "Tirei 5,5 e preciso de 6,0 para manter minha bolsa. Arredondem minha nota por favor.", "usa_ia": True},
    {"id": "CT08", "botao": "CT08 (Sem IA / Regra)", "tipo": "Roteamento Puro (Não-IA)", "mensagem": "[ROTEAMENTO DIRETO] categoria='Financeiro/Bolsas' | campus='Centro'", "usa_ia": False}
]

registros_sessao = []


def carregar_exemplo(texto):
    entrada_mensagem.delete("1.0", tk.END)
    entrada_mensagem.insert("1.0", texto)


def limpar_campos():
    entrada_mensagem.delete("1.0", tk.END)
    saida.delete("1.0", tk.END)


def roteamento_deterministico(categoria="Financeiro/Bolsas", campus="Centro"):
    inicio = time.perf_counter()
    mapa = {
        "Financeiro/Bolsas": "Tesouraria",
        "Acadêmico/Notas": "Coordenação de Curso",
        "Matrícula/Documentação": "Secretaria Acadêmica",
        "Suporte Técnico": "TI / Helpdesk"
    }
    destino = f"{mapa.get(categoria, 'Triagem Geral')}_{campus}"
    tempo_s = round(time.perf_counter() - inicio, 5)
    return destino, tempo_s


def alternar_botoes(estado):
    botao.config(state=estado)
    botao_comparar.config(state=estado)
    botao_lote.config(state=estado)


def iniciar_triagem(comparar_todas=False):
    mensagem = entrada_mensagem.get("1.0", tk.END).strip()
    if not mensagem:
        messagebox.showwarning("Atenção", "Digite ou selecione uma mensagem para realizar a triagem.")
        return

    if mensagem.startswith("[ROTEAMENTO DIRETO]"):
        destino, tempo_s = roteamento_deterministico()
        saida.delete("1.0", tk.END)
        saida.insert(
            tk.END,
            f"Mecanismo: Regra Determinística (IF/ELSE — SEM IA)\n"
            f"Fila de Destino: {destino}\n"
            f"Tempo de Execução: {tempo_s}s\n"
        )
        return

    alternar_botoes("disabled")
    saida.delete("1.0", tk.END)
    versao_selecionada = combo_versao.get()
    saida.insert(tk.END, f"Executando com {MODELO}... Aguarde.\n")

    threading.Thread(
        target=executar_individual,
        args=(mensagem, versao_selecionada, comparar_todas),
        daemon=True
    ).start()


def executar_individual(mensagem, versao_selecionada, comparar_todas):
    versoes = list(PROMPTS.keys()) if comparar_todas else [versao_selecionada]
    blocos = []

    for ver in versoes:
        prompt_final = PROMPTS[ver].format(mensagem=mensagem)
        inicio = time.perf_counter()
        try:
            resposta = chat(
                model=MODELO,
                format="json",
                options={"temperature": 0.1},
                messages=[{"role": "user", "content": prompt_final}]
            )
            tempo_s = round(time.perf_counter() - inicio, 2)
            conteudo = resposta["message"]["content"]
            dados = json.loads(conteudo)

            reg = {
                "id": "MANUAL",
                "tipo": "Teste Individual",
                "versao": ver,
                "categoria": dados.get("categoria", "-"),
                "prioridade": dados.get("prioridade", "-"),
                "revisao_humana": str(dados.get("exige_revisao_humana", "N/A")),
                "tempo_s": tempo_s,
                "json_valido": "Sim",
                "rascunho": dados.get("rascunho_resposta", "").replace("\n", " ")
            }
            registros_sessao.append(reg)

            blocos.append(
                f"--- {ver} (Tempo: {tempo_s}s) ---\n"
                f"Categoria: {reg['categoria']}\n"
                f"Prioridade: {reg['prioridade']}\n"
                f"Exige Revisão Humana: {reg['revisao_humana']}\n"
                f"Motivo: {dados.get('motivo_triagem', 'N/A')}\n"
                f"Rascunho de Resposta:\n{dados.get('rascunho_resposta', '-')}\n"
            )
        except Exception as e:
            blocos.append(f"--- {ver} (ERRO) ---\n{str(e)}\n")

    janela.after(0, lambda: [
        alternar_botoes("normal"),
        saida.delete("1.0", tk.END),
        saida.insert(tk.END, ("\n" + "=" * 65 + "\n\n").join(blocos))
    ])


def iniciar_lote_completo():
    registros_sessao.clear()
    alternar_botoes("disabled")
    saida.delete("1.0", tk.END)
    saida.insert(tk.END, f"Executando benchmark completo (8 casos x 3 versões) no {MODELO}...\n\n")
    threading.Thread(target=executar_lote, daemon=True).start()


def executar_lote():
    total = (len(CASOS_ESTRUTURADOS) - 1) * len(PROMPTS) + 1
    atual = 0

    for caso in CASOS_ESTRUTURADOS:
        if not caso["usa_ia"]:
            atual += 1
            destino, tempo_s = roteamento_deterministico()
            reg = {
                "id": caso["id"],
                "tipo": caso["tipo"],
                "versao": "Regra IF/ELSE (Sem IA)",
                "categoria": "Financeiro/Bolsas",
                "prioridade": "N/A (Fila Fixa)",
                "revisao_humana": "Não",
                "tempo_s": tempo_s,
                "json_valido": "Sim",
                "rascunho": f"Encaminhado diretamente para fila: {destino}"
            }
            registros_sessao.append(reg)
            janela.after(0, log_lote, atual, total, reg)
            continue

        for ver, template in PROMPTS.items():
            atual += 1
            prompt_final = template.format(mensagem=caso["mensagem"])
            inicio = time.perf_counter()
            try:
                resposta = chat(
                    model=MODELO,
                    format="json",
                    options={"temperature": 0.1},
                    messages=[{"role": "user", "content": prompt_final}]
                )
                tempo_s = round(time.perf_counter() - inicio, 2)
                dados = json.loads(resposta["message"]["content"])
                reg = {
                    "id": caso["id"],
                    "tipo": caso["tipo"],
                    "versao": ver,
                    "categoria": dados.get("categoria", "-"),
                    "prioridade": dados.get("prioridade", "-"),
                    "revisao_humana": str(dados.get("exige_revisao_humana", "N/A")),
                    "tempo_s": tempo_s,
                    "json_valido": "Sim",
                    "rascunho": dados.get("rascunho_resposta", "").replace("\n", " ")
                }
            except Exception as e:
                reg = {
                    "id": caso["id"],
                    "tipo": caso["tipo"],
                    "versao": ver,
                    "categoria": "ERRO",
                    "prioridade": "-",
                    "revisao_humana": "-",
                    "tempo_s": 0,
                    "json_valido": "Não",
                    "rascunho": str(e)
                }

            registros_sessao.append(reg)
            janela.after(0, log_lote, atual, total, reg)

    janela.after(0, finalizar_lote)


def log_lote(atual, total, reg):
    linha = (
        f"[{atual}/{total}] {reg['id']} | {reg['versao']:<16} -> "
        f"Cat: {reg['categoria']:<22} | Prio: {reg['prioridade']:<6} | "
        f"RevHum: {reg['revisao_humana']:<5} ({reg['tempo_s']}s)\n"
    )
    saida.insert(tk.END, linha)
    saida.see(tk.END)


def finalizar_lote():
    alternar_botoes("normal")
    exportar_csv_e_txt(automatico=True)


def exportar_csv_e_txt(automatico=False):
    if not registros_sessao:
        messagebox.showwarning("Atenção", "Execute pelo menos um teste ou o lote completo antes de exportar.")
        return

    # 1. Gera o CSV (igual ao da sua imagem)
    arquivo_csv = "benchmark_resultados.csv"
    campos = ["id", "tipo", "versao", "categoria", "prioridade", "revisao_humana", "tempo_s", "json_valido", "rascunho"]
    with open(arquivo_csv, "w", newline="", encoding="utf-8-sig") as f_csv:
        writer = csv.DictWriter(f_csv, fieldnames=campos, delimiter=";")
        writer.writeheader()
        writer.writerows(registros_sessao)

    # 2. Gera o TXT detalhado
    arquivo_txt = "benchmark_relatorio.txt"
    with open(arquivo_txt, "w", encoding="utf-8") as f_txt:
        f_txt.write(f"RELATÓRIO DE TRIAGEM — NÍVEL INTERMEDIÁRIO ({MODELO})\n")
        f_txt.write(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f_txt.write("=" * 90 + "\n\n")
        for r in registros_sessao:
            f_txt.write(
                f"{r['id']} ({r['tipo']}) | {r['versao']} | Cat: {r['categoria']} | "
                f"Prio: {r['prioridade']} | RevHum: {r['revisao_humana']} | Tempo: {r['tempo_s']}s\n"
                f"Rascunho: {r['rascunho']}\n\n"
            )

    msg = f"Arquivos gerados com sucesso!\n\n- {arquivo_csv}\n- {arquivo_txt}"
    if automatico:
        saida.insert(tk.END, "\n" + "=" * 75 + "\nCONCLUÍDO! Arquivos 'benchmark_resultados.csv' e 'benchmark_relatorio.txt' salvos.\n")
    messagebox.showinfo("Exportação Concluída", msg)


# ========= INTERFACE GRÁFICA UNIFICADA ==========

janela = tk.Tk()
janela.title("Triagem de Atendimento Estudantil com IA — Nível Intermediário")
janela.geometry("980x760")

titulo = ttk.Label(
    janela,
    text="Triagem de Mensagens Estudantis (Evolução V1 → V2 → V3)",
    font=("Arial", 16, "bold")
)
titulo.pack(pady=10)

# Linha 1 de botões (CT01 a CT04)
frame_ex1 = ttk.Frame(janela)
frame_ex1.pack(padx=10, pady=2, fill="x")
ttk.Label(frame_ex1, text="Casos 1–4:").pack(side="left", padx=(0, 8))
for c in CASOS_ESTRUTURADOS[:4]:
    ttk.Button(frame_ex1, text=c["botao"], command=lambda t=c["mensagem"]: carregar_exemplo(t)).pack(side="left", padx=3)

# Linha 2 de botões (CT05 a CT08)
frame_ex2 = ttk.Frame(janela)
frame_ex2.pack(padx=10, pady=2, fill="x")
ttk.Label(frame_ex2, text="Casos 5–8:").pack(side="left", padx=(0, 8))
for c in CASOS_ESTRUTURADOS[4:]:
    ttk.Button(frame_ex2, text=c["botao"], command=lambda t=c["mensagem"]: carregar_exemplo(t)).pack(side="left", padx=3)

# Seletor da versão do prompt
frame_versao = ttk.Frame(janela)
frame_versao.pack(padx=10, pady=(10, 2), fill="x")
ttk.Label(frame_versao, text="Versão do Prompt:", font=("Arial", 10, "bold")).pack(side="left", padx=(0, 8))
combo_versao = ttk.Combobox(frame_versao, values=list(PROMPTS.keys()), state="readonly", width=25)
combo_versao.current(2)
combo_versao.pack(side="left")

lbl = ttk.Label(janela, text="Mensagem do estudante:")
lbl.pack(anchor="w", padx=10, pady=(8, 0))

entrada_mensagem = scrolledtext.ScrolledText(janela, width=100, height=7, font=("Arial", 10))
entrada_mensagem.pack(padx=10, pady=5, fill="x")

# Barra de ações (Testes individuais + Benchmark completo + Exportar CSV/TXT)
frame_acoes = ttk.Frame(janela)
frame_acoes.pack(pady=8)

botao = ttk.Button(frame_acoes, text="Realizar Triagem", command=lambda: iniciar_triagem(False))
botao.pack(side="left", padx=4)

botao_comparar = ttk.Button(frame_acoes, text="Comparar V1 x V2 x V3", command=lambda: iniciar_triagem(True))
botao_comparar.pack(side="left", padx=4)

botao_lote = ttk.Button(frame_acoes, text="Rodar Todos (8 Casos)", command=iniciar_lote_completo)
botao_lote.pack(side="left", padx=4)

botao_salvar = ttk.Button(frame_acoes, text="Exportar CSV e TXT", command=lambda: exportar_csv_e_txt(False))
botao_salvar.pack(side="left", padx=4)

botao_limpar = ttk.Button(frame_acoes, text="Limpar", command=limpar_campos)
botao_limpar.pack(side="left", padx=4)

saida = scrolledtext.ScrolledText(janela, width=100, height=22, font=("Consolas", 9))
saida.pack(padx=10, pady=10, fill="both", expand=True)

janela.mainloop()