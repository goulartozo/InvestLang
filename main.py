
# ==========================================
# INVESTLANG - PROGRAMA PRINCIPAL
#
# Uso: python main.py examples/carteira.inv
#
# 1. Análise léxica   (src/lexer.py)
# 2. Análise sintática (src/parse.py)
# 3. Interpretação e geração do relatório .md (src/interpreter.py)
# ==========================================

import os
import sys

from src.lexer import reset_lexer
from src.parse import parser, syntax_errors
from src.interpreter import Interpreter


def main():

    sys.stdout.reconfigure(encoding="utf-8")  # acentos no terminal do Windows

    if len(sys.argv) < 2:
        print("Uso: python main.py <arquivo.inv>")
        return

    path = sys.argv[1]

    with open(path, "r", encoding="utf-8") as file:
        codigo = file.read()

    # ======================================
    # 1. ANÁLISE LÉXICA
    # ======================================

    lexer = reset_lexer()
    lexer.input(codigo)

    print("TOKENS RECONHECIDOS:")
    print("--------------------")

    for token in lexer:
        print(f"Tipo: {token.type:<28} Valor: {token.value}")

    if lexer.errors:
        print(f"\nAnálise léxica falhou com {len(lexer.errors)} erro(s).")
        return

    print("\nAnálise léxica concluída sem erros.")

    # ======================================
    # 2. ANÁLISE SINTÁTICA
    # ======================================

    lexer = reset_lexer()
    syntax_errors.clear()

    ast = parser.parse(codigo, lexer=lexer)

    if syntax_errors or not ast:
        print("\nAnálise sintática falhou. Relatório não gerado.")
        return

    print("Análise sintática concluída sem erros.")

    # ======================================
    # 3. INTERPRETAÇÃO
    # ======================================

    name = os.path.splitext(os.path.basename(path))[0]
    output_path = os.path.join("output", name + ".md")

    Interpreter(ast, output_path).execute()


if __name__ == "__main__":
    main()
