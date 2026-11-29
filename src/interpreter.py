
import os

# ==========================================
# INVESTLANG - INTERPRETADOR
# ==========================================

class Interpreter:

    def __init__(self, ast, output_path=None):
        self.ast = ast
        self.carteira = {}
        self.resultados = []
        self.capital = 0

        self.messages = []             # textos dos comandos imprimir
        self.analyze_requested = False
        self.report_requested = False
        self.output_path = output_path or os.path.join("output", "relatorio.md")

    # ======================================
    # EXECUÇÃO PRINCIPAL
    # ======================================

    def execute(self):

        if not self.ast:
            print("Erro: AST vazia.")
            return

        self.process_statements(self.ast["statements"])

        self.validate_capital()
        self.validate_allocations()
        self.validate_diversification()
        self.validate_restrictions()

        self.show_results()

        if self.report_requested:
            self.generate_report()

        return {
            "carteira": self.carteira,
            "resultados": self.resultados
        }

    # ======================================
    # PROCESSAMENTO DAS DECLARAÇÕES
    # ======================================

    def process_statements(self, statements, scope="global"):

        for statement in statements:

            statement_type = statement["type"]

            if statement_type == "assignment":

                name = statement["name"]
                value = self.resolve_value(statement["value"])

                if scope not in self.carteira:
                    self.carteira[scope] = {}

                self.carteira[scope][name] = value

                if name == "capital_total":
                    self.capital = value["value"]

            elif statement_type == "section":

                self.process_statements(
                    statement["statements"],
                    statement["name"]
                )

            elif statement_type == "conditional":

                if self.evaluate_condition(statement["condition"]):
                    self.process_statements(
                        statement["statements"],
                        scope
                    )
                else:
                    self.process_statements(
                        statement["else_statements"],
                        scope
                    )

            elif statement_type == "print":

                text = " ".join(
                    self.value_to_text(self.resolve_value(value))
                    for value in statement["values"]
                )
                print(text)
                self.messages.append(text)

            elif statement_type == "command":

                if statement["name"] == "analisar":
                    self.analyze_requested = True

                elif statement["name"] == "gerar_relatorio":
                    self.report_requested = True

    # ======================================
    # AVALIAÇÃO DE VALORES E EXPRESSÕES
    # ======================================

    def resolve_value(self, value):
        """Transforma um nó de valor em {"type": ..., "value": ...}."""

        if value["type"] == "binop":
            return self.evaluate_binop(value)

        # um identificador pode ser uma variável já declarada
        # ou apenas uma palavra (ex.: frequencia = trimestral;)
        if value["type"] == "identifier":
            variable = self.get_item(value["value"])
            if variable is not None:
                return variable

        return value

    def evaluate_binop(self, node):

        left = self.resolve_value(node["left"])
        right = self.resolve_value(node["right"])
        operator = node["operator"]

        numeric_types = ("number", "percentage", "years")

        if left["type"] not in numeric_types or right["type"] not in numeric_types:
            self.results_error(
                f"Operação '{operator}' exige valores numéricos."
            )
            return {"type": "number", "value": 0}

        a, b = left["value"], right["value"]

        if operator == "/" and b == 0:
            self.results_error("Divisão por zero.")
            return {"type": "number", "value": 0}

        operations = {
            "+": lambda: a + b,
            "-": lambda: a - b,
            "*": lambda: a * b,
            "/": lambda: a / b
        }

        # se algum operando é percentual, o resultado também é
        if "percentage" in (left["type"], right["type"]):
            result_type = "percentage"
        else:
            result_type = left["type"]

        return {"type": result_type, "value": operations[operator]()}

    # ======================================
    # AVALIAÇÃO DE CONDIÇÕES
    # ======================================

    def evaluate_condition(self, condition):

        name = condition["left"]
        operator = condition["operator"]
        right = self.resolve_value(condition["right"])["value"]

        left = self.get_value(name)

        if left is None:
            self.results_error(
                f"Variável '{name}' não encontrada."
            )
            return False

        if isinstance(left, str) != isinstance(right, str):
            self.results_error(
                f"Comparação inválida entre '{name}' e '{right}'."
            )
            return False

        operations = {
            "==": lambda: left == right,
            "!=": lambda: left != right,
            "<": lambda: left < right,
            ">": lambda: left > right,
            "<=": lambda: left <= right,
            ">=": lambda: left >= right
        }

        return operations[operator]()

    def get_item(self, name):

        for scope in self.carteira.values():

            if name in scope:
                return scope[name]

        return None

    def get_value(self, name):

        item = self.get_item(name)
        return None if item is None else item["value"]

    # ======================================
    # VALIDAÇÃO DO CAPITAL
    # ======================================

    def validate_capital(self):

        if self.capital <= 0:
            self.results_error(
                "O capital total deve ser maior que zero."
            )
        else:
            self.results_success(
                f"Capital total válido: {format_currency(self.capital)}"
            )

    # ======================================
    # VALIDAÇÃO DA ALOCAÇÃO
    # ======================================

    def validate_allocations(self):

        allocation = self.carteira.get("alocacao", {})

        if not allocation:
            self.results_error(
                "Nenhuma alocação foi informada."
            )
            return

        total = sum(
            item["value"]
            for item in allocation.values()
            if item["type"] == "percentage"
        )

        if abs(total - 100) < 0.000001:
            self.results_success(
                "A alocação totaliza 100%."
            )
        else:
            self.results_error(
                f"A alocação totaliza {format_number(total)}%, e não 100%."
            )

        print("\nDISTRIBUIÇÃO DA CARTEIRA")

        for name, item in allocation.items():

            percentage = item["value"]

            value = self.capital * percentage / 100

            print(
                f"{name}: {format_number(percentage)}% "
                f"= {format_currency(value)}"
            )

    # ======================================
    # VALIDAÇÃO DA DIVERSIFICAÇÃO
    # ======================================

    def validate_diversification(self):

        sections = ["setorial", "geografico"]

        for section_name in sections:

            section = self.carteira.get(section_name, {})

            if not section:
                continue

            total = sum(
                item["value"]
                for item in section.values()
                if item["type"] == "percentage"
            )

            if abs(total - 100) < 0.000001:
                self.results_success(
                    f"A diversificação {section_name} totaliza 100%."
                )
            else:
                self.results_error(
                    f"A diversificação {section_name} "
                    f"totaliza {format_number(total)}%, e não 100%."
                )

    # ======================================
    # VALIDAÇÃO DAS RESTRIÇÕES
    # ======================================

    def validate_restrictions(self):

        restrictions = self.carteira.get(
            "restricoes", {}
        )

        percentage_fields = [
            "volatilidade_maxima",
            "taxa_administrativa_maxima"
        ]

        for name in percentage_fields:

            item = restrictions.get(name)

            if item is None:
                continue

            value = item["value"]

            if 0 <= value <= 100:
                self.results_success(
                    f"Limite '{name}' declarado: {format_number(value)}%."
                )
            else:
                self.results_error(
                    f"O limite '{name}' deve estar entre 0% e 100%."
                )

        concentration = self.carteira.get(
            "concentracao", {}
        )

        for name, item in concentration.items():

            value = item["value"]

            if item["type"] == "percentage" and 0 <= value <= 100:
                self.results_success(
                    f"Restrição '{name}' declarada: {format_number(value)}%."
                )
            else:
                self.results_error(
                    f"Restrição '{name}' inválida."
                )

    # ======================================
    # RESULTADOS
    # ======================================

    def results_success(self, message):
        self.resultados.append({
            "status": "SUCESSO",
            "message": message
        })

    def results_error(self, message):
        self.resultados.append({
            "status": "ERRO",
            "message": message
        })

    def show_results(self):

        print("\nRESULTADO DA ANÁLISE")
        print("====================")

        for result in self.resultados:

            print(
                f"[{result['status']}] "
                f"{result['message']}"
            )

    # ======================================
    # GERAÇÃO DO RELATÓRIO MARKDOWN
    # ======================================

    def generate_report(self):

        general = self.carteira.get("global", {})
        name = self.value_to_text(general.get("nome", {"type": "string", "value": "Carteira"}))

        lines = [f"# Relatório da Carteira: {name}", ""]

        # ---------- dados gerais ----------
        lines += ["## Dados gerais", "", "| Campo | Valor |", "|---|---|"]
        for field in ["perfil", "objetivo", "horizonte_temporal", "capital_total"]:
            if field == "capital_total":
                lines.append(f"| Capital total | {format_currency(self.capital)} |")
            elif field in general:
                lines.append(f"| {label(field)} | {self.value_to_text(general[field])} |")
        lines.append("")

        # ---------- alocação ----------
        lines += self.percentage_table("Alocação", "alocacao", "Classe de ativo")

        # ---------- diversificação ----------
        lines += self.percentage_table("Diversificação setorial", "setorial", "Setor")
        lines += self.percentage_table("Diversificação geográfica", "geografico", "Região")

        # ---------- restrições ----------
        restrictions = {}
        for section in ["restricoes", "concentracao"]:
            restrictions.update(self.carteira.get(section, {}))
        if restrictions:
            lines += ["## Restrições", "", "| Restrição | Limite |", "|---|---:|"]
            for field, item in restrictions.items():
                lines.append(f"| {label(field)} | {self.value_to_text(item)} |")
            lines.append("")

        # ---------- rebalanceamento ----------
        rebalance = self.carteira.get("rebalanceamento", {})
        if rebalance:
            lines += ["## Rebalanceamento", "", "| Campo | Valor |", "|---|---|"]
            for field, item in rebalance.items():
                lines.append(f"| {label(field)} | {self.value_to_text(item)} |")
            lines.append("")

        # ---------- mensagens do programa ----------
        if self.messages:
            lines += ["## Mensagens", ""]
            lines += [f"- {message}" for message in self.messages]
            lines.append("")

        # ---------- resultado da análise ----------
        if self.analyze_requested:
            errors = [r for r in self.resultados if r["status"] == "ERRO"]
            lines += ["## Resultado da análise", "", "| Status | Mensagem |", "|---|---|"]
            for result in self.resultados:
                lines.append(f"| {result['status']} | {result['message']} |")
            lines.append("")
            if errors:
                lines.append(f"**Situação: carteira com {len(errors)} problema(s).**")
            else:
                lines.append("**Situação: carteira aprovada em todas as validações.**")
            lines.append("")

        folder = os.path.dirname(self.output_path)
        if folder:
            os.makedirs(folder, exist_ok=True)

        with open(self.output_path, "w", encoding="utf-8") as file:
            file.write("\n".join(lines))

        print(f"\nRelatório gerado em: {self.output_path}")

    def percentage_table(self, title, section_name, column):
        """Tabela com o percentual e o valor em reais de cada item da seção."""

        section = self.carteira.get(section_name, {})
        if not section:
            return []

        lines = [f"## {title}", "", f"| {column} | Percentual | Valor |", "|---|---:|---:|"]
        total = 0
        for field, item in section.items():
            percentage = item["value"]
            total += percentage
            value = self.capital * percentage / 100
            lines.append(
                f"| {label(field)} | {format_number(percentage)}% | {format_currency(value)} |"
            )
        lines.append(
            f"| **Total** | **{format_number(total)}%** | "
            f"**{format_currency(self.capital * total / 100)}** |"
        )
        lines.append("")
        return lines

    def value_to_text(self, item):

        kind, value = item["type"], item["value"]

        if kind == "percentage":
            return f"{format_number(value)}%"
        if kind == "years":
            return f"{format_number(value)} anos"
        if kind == "number":
            return format_number(value)
        return str(value)


# ==========================================
# FUNÇÕES AUXILIARES DE FORMATAÇÃO
# ==========================================

def format_number(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int):
        return str(value)
    return f"{value:.2f}".replace(".", ",")


def format_currency(value):
    text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {text}"


def label(name):
    """acoes_nacionais -> Acoes nacionais"""
    return name.replace("_", " ").capitalize()
