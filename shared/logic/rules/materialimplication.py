from ..interfaces import Observer
from ..expression import Expression

class MaterialImplication(Observer):
    def __init__(self):
        pass

    def is_negation(self, expression):
        return expression.operator == '¬'

    def get_negated(self, expression):
        if self.is_negation(expression):
            return expression.left  # Remove dupla negação
        return Expression(operator='¬', left=expression)

    def add_to_log(self, log, memory, expr, new_expr):
        log.append(
            f"({len(log) - 1}) {new_expr}  Implicação Material  "
            f"{memory.index(expr) + 1}"
        )

    def get_all_transformations(self, expr):
        """
        Retorna uma lista de todas as expressões possíveis geradas ao aplicar
        a Implicação Material exatamente uma vez em qualquer profundidade.
        """
        if not hasattr(expr, 'operator'):
            return []

        transformations = []

        # --- 1. TENTATIVA NO NÍVEL ATUAL (Topo) ---
        
        # Via 1: P → Q  ⇒  ¬P ∨ Q
        if expr.operator == '→':
            transformations.append(
                Expression(
                    operator='∨',
                    left=self.get_negated(expr.left),
                    right=expr.right
                )
            )

        # Via 2: P ∨ Q  ⇒  ¬P → Q
        # (Nota: Se a expressão original for ¬P ∨ Q, o get_negated no lado esquerdo
        # removerá a negação resultando perfeitamente em P → Q)
        if expr.operator == '∨':
            transformations.append(
                Expression(
                    operator='→',
                    left=self.get_negated(expr.left),
                    right=expr.right
                )
            )

        # --- 2. RECURSÃO NOS FILHOS ---
        if hasattr(expr, 'left') and expr.left:
            for new_left in self.get_all_transformations(expr.left):
                transformations.append(
                    Expression(operator=expr.operator, left=new_left, right=getattr(expr, 'right', None))
                )

        if hasattr(expr, 'right') and expr.right:
            for new_right in self.get_all_transformations(expr.right):
                transformations.append(
                    Expression(operator=expr.operator, left=getattr(expr, 'left', None), right=new_right)
                )

        return transformations

    def update(self, memory, log, conclusion=None):
        for expr in memory:
            possiveis_transformacoes = self.get_all_transformations(expr)
            
            for transformed in possiveis_transformacoes:
                if transformed not in memory:
                    memory.append(transformed)
                    self.add_to_log(log, memory, expr, transformed)
                    print(f"Aplicando Implicação Material: {expr} ⇒ {transformed}")
                    return 

    def verify(self, memory, proposition):
        for expr in memory:
            possiveis_transformacoes = self.get_all_transformations(expr)
            
            if proposition in possiveis_transformacoes:
                return True
                
        return False