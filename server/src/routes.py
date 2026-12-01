from flask import request, jsonify
from datetime import datetime
import re
from typing import List, Dict, Any, Optional
from src.parser import parse_expression
from src.controller import Controller
from src.services.gemini_service import GeminiService
from src.services.storage_service import StorageService
from src.services.auth_service import AuthService
from src.services.guide_agent_service import GuideAgentService
from run_solver import RULES
from run_evaluator import RULES_DICT

# Inicializa os serviços
gemini_service = GeminiService()
storage_service = StorageService()
auth_service = AuthService()
guide_agent_service = GuideAgentService()

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ISO_DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _get_authenticated_user_id() -> Optional[str]:
    token = auth_service.extract_bearer_token(request.headers.get("Authorization"))
    if not token:
        return None
    return auth_service.verify_token(token)


def _extract_solver_steps(log: List[str]) -> List[str]:
    """Extrai apenas as linhas de inferência do log do solver."""
    separator_index = -1
    for i, line in enumerate(log):
        if isinstance(line, str) and line.startswith('---'):
            separator_index = i
            break

    if separator_index >= 0:
        return [line for line in log[separator_index + 1:] if isinstance(line, str) and line.strip()]

    return [line for line in log if isinstance(line, str) and line.strip()]


def _build_problem_payload(problem: str, sentences: List[str], conclusion: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Monta o bloco problem no schema padrão."""
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return {
        "problem_id": data.get("problem_id") or f"problem_{timestamp_str}",
        "description": problem,
        "sentences": sentences,
        "conclusion": conclusion,
        "difficulty": data.get("difficulty", "medium")
    }


def register_routes(app):
    """Registra todas as rotas da aplicação"""

    @app.route('/solvejson', methods=['POST'])
    def solve_problem_json():
        """
        Endpoint para resolver problemas de lógica proposicional.
        Recebe um JSON com sentenças e conclusão, e retorna o log de resolução.
        """
        try:
            # Recebendo dados do usuário
            data = request.json
            sentences = data.get("sentences", [])
            conclusion = data.get("conclusion", "")

            # Validando dados
            if not sentences or not conclusion:
                return jsonify({"error": "Sentenças e conclusão são obrigatórios"}), 400

            # Parseando sentenças e conclusão
            memory = [parse_expression(sentence) for sentence in sentences]
            conclusion_expr = parse_expression(conclusion)
            problem = 'Problema: ' + ', '.join([str(expr) for expr in memory]) + f' ⊢ {conclusion}'
            log = [problem]
            for expr in memory:
                log.append(f'({len(log)}) {expr}')
            log.append('---------------------------------------------------------')
            
            # Resolvendo o problema
            controller = Controller(RULES, memory, conclusion_expr, log)
            controller.run_solver()
            return jsonify({"log": log}), 200

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/evaluatejson', methods=['POST'])
    def evaluate_inferences_json():
        """
        Endpoint para avaliar inferências de lógica proposicional.
        Recebe um JSON com sentenças iniciais (premissas) e inferências,
        e retorna um log da avaliação.
        """
        try:
            # Recebendo dados do usuário
            data = request.json
            premises = data.get("premises", [])
            conclusion = data.get("conclusion", "")
            inferences = data.get("inferences", [])

            # Validando dados
            if not premises or not inferences or not conclusion:
                return jsonify({"error": "Premissas, conclusão e inferências são obrigatórias"}), 400
            
            # Parseando sentenças
            parsed_premises = [parse_expression(premise) for premise in premises]
            conclusion_expr = parse_expression(conclusion)
            log = []
            # Cria e executa o controlador
            controller = Controller(rules=RULES_DICT, memory=parsed_premises, conclusion=conclusion_expr, log=log)
            controller.run_evaluator(inferences=inferences)

            return jsonify({"log": log}), 200

        except Exception as e:
            return jsonify({"error": str(e)}), 500


    # ========== NOVAS ROTAS PARA EXPERIMENTOS COM GEMINI ==========

    @app.route('/pipeline1', methods=['POST'])
    def solver_to_llm():
        """
        Endpoint para executar pipeline completo:
        1. Recebe o problema
        2. Resolve com o solver automático
        3. Envia para o Gemini avaliar
        4. Salva tudo em JSON (apenas se o Gemini responder com sucesso)
        """
        try:
            # Recebe dados
            data = request.json
            sentences = data.get("sentences", [])
            conclusion = data.get("conclusion", "")

            # Valida entrada
            if not sentences or not conclusion:
                return jsonify({"error": "Sentenças e conclusão são obrigatórios"}), 400

            # Passo 1: Resolve o problema
            memory = [parse_expression(sentence) for sentence in sentences]
            conclusion_expr = parse_expression(conclusion)
            problem = 'Problema: ' + ', '.join([str(expr) for expr in memory]) + f' ⊢ {conclusion}'
            log = [problem]
            for expr in memory:
                log.append(f'({len(log)}) {expr}')
            log.append('---------------------------------------------------------')
            
            controller = Controller(RULES, memory, conclusion_expr, log)
            controller.run_solver()

            # Passo 2: Envia para o Gemini avaliar
            gemini_evaluation = gemini_service.evaluate_solution(problem, _extract_solver_steps(log))

            # Verifica se o Gemini retornou erro
            if not gemini_evaluation.get("success", False):
                return jsonify({
                    "error": "Falha na avaliação do Gemini",
                    "solver_log": log,
                    "gemini_error": gemini_evaluation.get("error", "Erro desconhecido")
                }), 500

            # Passo 3: Monta documento no schema padrão e salva
            timestamp = datetime.now()
            timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
            doc_id = f"solver_to_llm_{timestamp_str}"

            experiment_document = {
                "_id": doc_id,
                "metadata": {
                    "timestamp": timestamp.isoformat(),
                    "pipeline": "solver_to_llm"
                },
                "problem": _build_problem_payload(problem, sentences, conclusion, data),
                "solver": {
                    "type": "agent_w",
                    "model": "solver"
                },
                "evaluator": {
                    "type": "llm",
                    "model": gemini_evaluation.get("model", "gemini-3-flash-preview")
                },
                "solver_output": {
                    "success": True,
                    "steps_raw": _extract_solver_steps(log)
                },
                "evaluation_output": {
                    "success": gemini_evaluation.get("success", False),
                    "log": gemini_evaluation.get("log")
                }
            }

            analysis_result = gemini_service.generate_structured_analysis(
                pipeline="solver_to_llm",
                problem_data=experiment_document["problem"],
                solver_output=experiment_document["solver_output"],
                evaluation_output=experiment_document["evaluation_output"],
            )
            experiment_document["analysis"] = analysis_result.get("analysis", None)

            save_result = storage_service.save_experiment_result(experiment_document)

            if not save_result["success"]:
                return jsonify({
                    "warning": "Experimento executado mas não foi possível salvar",
                    "experiment": experiment_document,
                    "save_error": save_result.get("error")
                }), 207  # Multi-Status

            # Retorna resultado completo
            return jsonify({
                "success": True,
                "experiment": experiment_document,
                "saved_to": save_result["filename"]
            }), 200

        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
    @app.route('/pipeline2', methods=['POST'])
    def llm_to_evaluator():
        """
        Endpoint para executar pipeline completo:
        1. Recebe o problema
        2. Gemini resolve o problema
        3. Avaliador verifica a solução do Gemini
        4. Salva tudo em JSON (apenas se o Gemini responder com sucesso)
        """
        try:
            # Recebe dados
            data = request.json
            sentences = data.get("sentences", [])
            conclusion = data.get("conclusion", "")

            # Valida entrada
            if not sentences or not conclusion:
                return jsonify({"error": "Sentenças e conclusão são obrigatórios"}), 400

            # Prepara o problema
            memory = [parse_expression(sentence) for sentence in sentences]
            conclusion_expr = parse_expression(conclusion)
            problem = 'Problema: ' + ', '.join([str(expr) for expr in memory]) + f' ⊢ {conclusion}'

            # Passo 1: Gemini resolve o problema
            gemini_solution = gemini_service.solve_problem(problem, sentences, conclusion)

            # Verifica se o Gemini retornou erro
            if not gemini_solution.get("success", False):
                return jsonify({
                    "error": "Falha ao solicitar solução do Gemini",
                    "gemini_error": gemini_solution.get("error", "Erro desconhecido")
                }), 500

            # Verifica se o Gemini retornou inferências
            inferences = gemini_solution.get("inferences", [])
            if not inferences:
                return jsonify({
                    "error": "Gemini não retornou inferências no formato esperado",
                    "gemini_solution": gemini_solution.get("solution", "")
                }), 422

            # Passo 2: Avaliador verifica a solução do Gemini
            log = []
            controller = Controller(rules=RULES_DICT, memory=memory, conclusion=conclusion_expr, log=log)
            controller.run_evaluator(inferences=inferences)

            # Passo 3: Monta documento no schema padrão e salva
            timestamp = datetime.now()
            timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
            doc_id = f"llm_to_eval_{timestamp_str}"

            experiment_document = {
                "_id": doc_id,
                "metadata": {
                    "timestamp": timestamp.isoformat(),
                    "pipeline": "llm_to_evaluator"
                },
                "problem": _build_problem_payload(problem, sentences, conclusion, data),
                "solver": {
                    "type": "llm",
                    "model": gemini_solution.get("model", "gemini-3-flash-preview")
                },
                "evaluator": {
                    "type": "agent_w",
                    "model": "evaluator"
                },
                "solver_output": {
                    "success": gemini_solution.get("success", False),
                    "steps_raw": gemini_solution.get("inferences", [])
                },
                "evaluation_output": {
                    "success": True,
                    "raw_text": None,
                    "log": log
                }
            }

            analysis_result = gemini_service.generate_structured_analysis(
                pipeline="llm_to_evaluator",
                problem_data=experiment_document["problem"],
                solver_output=experiment_document["solver_output"],
                evaluation_output=experiment_document["evaluation_output"],
            )
            experiment_document["analysis"] = analysis_result.get("analysis", None)

            save_result = storage_service.save_experiment_result(experiment_document)

            if not save_result["success"]:
                return jsonify({
                    "warning": "Experimento executado mas não foi possível salvar",
                    "experiment": experiment_document,
                    "save_error": save_result.get("error")
                }), 207  # Multi-Status

            # Retorna resultado completo
            return jsonify({
                "success": True,
                "experiment": experiment_document,
                "saved_to": save_result["filename"]
            }), 200

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/experiments', methods=['GET'])
    def list_experiments():
        """
        Lista todos os experimentos salvos.
        """
        try:
            experiments = storage_service.get_all_experiments()
            return jsonify({
                "success": True,
                "count": len(experiments),
                "experiments": experiments
            }), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/experiments/full', methods=['GET'])
    def list_experiments_full():
        """
        Lista todos os experimentos com o documento completo, incluindo analysis.
        """
        try:
            experiments = storage_service.get_all_experiments_full()
            return jsonify({
                "success": True,
                "count": len(experiments),
                "experiments": experiments
            }), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/experiments/evaluate", methods=["GET"])
    def list_experiments_evaluate():
        try:
            experiments = storage_service.get_experiments_evaluation()
            return jsonify({"success": True, "count": len(experiments), "experiments": experiments})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/experiments/<filename>/evaluate", methods=["POST"])
    def evaluate_experiment(filename):
        try:
            data = request.json
            evaluator = data.get("evaluator")
            clareza = data.get("clareza")
            justificativa = data.get("justificativa")
            consistencia = data.get("consistencia")
            if not evaluator or clareza is None or justificativa is None or consistencia is None:
                return jsonify({"success": False, "error": "Dados invalidos"}), 400
            result = storage_service.save_experiment_evaluation(filename, evaluator, clareza, justificativa, consistencia)
            if not result["success"]:
                return jsonify(result), 400
            return jsonify(result)
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route('/experiments/<filename>', methods=['GET'])
    def get_experiment(filename):
        """
        Recupera um experimento específico pelo nome do arquivo.
        """
        try:
            result = storage_service.get_experiment(filename)
            
            if not result["success"]:
                return jsonify({"error": result["error"]}), 404
            
            return jsonify(result["data"]), 200
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/problems', methods=['GET'])
    def list_problems():
        """
        Lista todos os problemas cadastrados.
        Query params opcionais:
        - difficulty: filtrar por dificuldade (easy, medium, hard)
        """
        try:
            # Pega o filtro opcional
            difficulty = request.args.get('difficulty')
            
            problems = storage_service.get_all_problems(difficulty=difficulty)
            
            return jsonify({
                "success": True,
                "count": len(problems),
                "problems": problems
            }), 200
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/problems', methods=['POST'])
    def add_problem():
        """
        Adiciona um novo problema ao banco de dados.
        Body JSON esperado:
        {
            "description": "p → q, p ⊢ q",
            "sentences": ["p → q", "p"],
            "conclusion": "q",
            "difficulty": "easy"  // opcional: easy, medium, hard (padrão: medium)
        }
        """
        try:
            data = request.json
            
            # Valida campos obrigatórios
            description = data.get("description")
            sentences = data.get("sentences")
            conclusion = data.get("conclusion")
            
            if not description or not sentences or not conclusion:
                return jsonify({
                    "error": "Campos obrigatórios: description, sentences, conclusion"
                }), 400
            
            # Campo opcional
            difficulty = data.get("difficulty", "medium")
            
            # Salva o problema
            result = storage_service.add_problem(
                description=description,
                sentences=sentences,
                conclusion=conclusion,
                difficulty=difficulty
            )
            
            if not result["success"]:
                return jsonify({"error": result["error"]}), 400
            
            return jsonify(result), 201
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route('/health', methods=['GET'])
    def healthcheck():
        return jsonify({"status": "ok"}), 200

    @app.route('/auth/register', methods=['POST'])
    def register_user():
        try:
            data = request.get_json(silent=True) or {}
            name = str(data.get("name", "")).strip()
            email = str(data.get("email", "")).strip().lower()
            birth_date = str(data.get("birthDate", "")).strip()
            password = str(data.get("password", ""))

            if len(name) < 2:
                return jsonify({"error": "Informe seu nome completo."}), 400
            if not EMAIL_REGEX.match(email):
                return jsonify({"error": "Informe um e-mail válido."}), 400
            if not ISO_DATE_REGEX.match(birth_date):
                return jsonify({"error": "Informe uma data de nascimento válida."}), 400
            if len(password) < 6:
                return jsonify({"error": "A senha deve ter pelo menos 6 caracteres."}), 400

            password_hash = auth_service.hash_password(password)
            result = storage_service.create_user(
                name=name,
                email=email,
                birth_date=birth_date,
                password_hash=password_hash
            )

            if not result["success"]:
                return jsonify({"error": result["error"]}), 409

            user = result["user"]
            token = auth_service.create_token(user["id"])
            return jsonify({"token": token, "user": user}), 201
        except Exception:
            return jsonify({"error": "Erro interno ao realizar cadastro."}), 500

    @app.route('/auth/login', methods=['POST'])
    def login_user():
        try:
            data = request.get_json(silent=True) or {}
            email = str(data.get("email", "")).strip().lower()
            password = str(data.get("password", ""))

            if not email or not password:
                return jsonify({"error": "Preencha e-mail e senha para entrar."}), 400

            user_doc = storage_service.get_user_by_email(email)
            if not user_doc or not auth_service.verify_password(user_doc["password_hash"], password):
                return jsonify({"error": "E-mail ou senha inválidos."}), 401

            user = storage_service._serialize_user(user_doc)
            token = auth_service.create_token(user["id"])
            return jsonify({"token": token, "user": user}), 200
        except Exception:
            return jsonify({"error": "Erro interno ao autenticar."}), 500

    @app.route('/auth/me', methods=['GET'])
    def get_current_user():
        user_id = _get_authenticated_user_id()
        if not user_id:
            return jsonify({"error": "Não autenticado."}), 401

        user_doc = storage_service.get_user_by_id(user_id)
        if not user_doc:
            return jsonify({"error": "Usuário não encontrado."}), 401

        return jsonify({"user": storage_service._serialize_user(user_doc)}), 200

    @app.route('/auth/profile', methods=['PUT'])
    def update_current_user_profile():
        user_id = _get_authenticated_user_id()
        if not user_id:
            return jsonify({"error": "Não autenticado."}), 401

        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        birth_date = str(data.get("birthDate", "")).strip()

        if len(name) < 2:
            return jsonify({"error": "Informe um nome válido."}), 400
        if not EMAIL_REGEX.match(email):
            return jsonify({"error": "Informe um e-mail válido."}), 400
        if not ISO_DATE_REGEX.match(birth_date):
            return jsonify({"error": "Informe uma data de nascimento válida."}), 400

        result = storage_service.update_user_profile(
            user_id=user_id,
            name=name,
            email=email,
            birth_date=birth_date
        )
        if not result["success"]:
            status_code = 409 if "em uso" in result["error"] else 400
            return jsonify({"error": result["error"]}), status_code

        return jsonify({"user": result["user"]}), 200

    @app.route('/auth/password', methods=['PUT'])
    def update_current_user_password():
        user_id = _get_authenticated_user_id()
        if not user_id:
            return jsonify({"error": "Não autenticado."}), 401

        data = request.get_json(silent=True) or {}
        current_password = str(data.get("currentPassword", ""))
        new_password = str(data.get("newPassword", ""))

        if not current_password:
            return jsonify({"error": "Informe sua senha atual."}), 400
        if len(new_password) < 6:
            return jsonify({"error": "A nova senha deve ter pelo menos 6 caracteres."}), 400

        user_doc = storage_service.get_user_by_id(user_id)
        if not user_doc:
            return jsonify({"error": "Conta não encontrada."}), 404

        if not auth_service.verify_password(user_doc["password_hash"], current_password):
            return jsonify({"error": "Senha atual incorreta."}), 400

        new_hash = auth_service.hash_password(new_password)
        result = storage_service.update_user_password(user_id, new_hash)
        if not result["success"]:
            return jsonify({"error": result["error"]}), 400

        return jsonify({"success": True}), 200

    # ========== INTERAÇÕES DE APRENDIZAGEM (TEMPO REAL) ==========

    @app.route('/interactions', methods=['GET'])
    def list_user_interactions():
        user_id = _get_authenticated_user_id()
        if not user_id:
            return jsonify({"error": "Não autenticado."}), 401

        summary = storage_service.get_user_learning_summary(user_id)
        if not summary["success"]:
            return jsonify({"error": summary["error"]}), 500

        return jsonify({
            "problems": summary["problems"],
            "events": summary["events"]
        }), 200

    @app.route('/interactions', methods=['POST'])
    def create_user_interaction():
        user_id = _get_authenticated_user_id()
        if not user_id:
            return jsonify({"error": "Não autenticado."}), 401

        data = request.get_json(silent=True) or {}
        event_type = str(data.get("type", "")).strip()
        problem_id = str(data.get("problemId", "")).strip()
        problem_title = str(data.get("problemTitle", "")).strip()
        topic = str(data.get("topic", "Lógica Proposicional")).strip()
        description = str(data.get("description", "")).strip()
        time_str = str(data.get("time", "")).strip() or datetime.now().strftime("%H:%M")

        if event_type not in ("acerto", "dica", "erro"):
            return jsonify({"error": "Tipo de interação inválido."}), 400
        if not problem_id or not problem_title or not description:
            return jsonify({"error": "Campos obrigatórios: problemId, problemTitle, description."}), 400

        result = storage_service.add_interaction(
            user_id=user_id,
            event_type=event_type,
            problem_id=problem_id,
            problem_title=problem_title,
            topic=topic,
            description=description,
            time_str=time_str
        )
        if not result["success"]:
            return jsonify({"error": result["error"]}), 500

        summary = storage_service.get_user_learning_summary(user_id)
        return jsonify({
            "event": result["event"],
            "problems": summary["problems"],
            "events": summary["events"]
        }), 201

    @app.route('/interactions', methods=['DELETE'])
    def delete_user_interactions():
        user_id = _get_authenticated_user_id()
        if not user_id:
            return jsonify({"error": "Não autenticado."}), 401

        result = storage_service.clear_user_interactions(user_id)
        if not result["success"]:
            return jsonify({"error": result["error"]}), 500

        return jsonify({"problems": {}, "events": []}), 200

    # ========== AGENTE GUIA (CHAT DE DICAS COM LLM) ==========

    @app.route('/guide/chat', methods=['POST'])
    def guide_agent_chat():
        try:
            data = request.get_json(silent=True) or {}
            user_message = str(data.get("userMessage", "")).strip()
            problem_title = str(data.get("problemTitle", "Desafio de Lógica")).strip()
            premises = data.get("premises") or []
            conclusion = str(data.get("conclusion", "")).strip()
            history = data.get("history") or []
            last_attempt_solution = str(data.get("lastAttemptSolution", "") or "")
            last_evaluation_errors = data.get("lastEvaluationErrors") or []
            hint_number = int(data.get("hintNumber", 1) or 1)

            if not user_message:
                return jsonify({"error": "Envie uma mensagem ou dúvida para o Agente Guia."}), 400
            if not isinstance(premises, list) or len(premises) == 0 or not conclusion:
                return jsonify({"error": "Premissas e conclusão do desafio são obrigatórias."}), 400

            result = guide_agent_service.generate_hint(
                problem_title=problem_title,
                premises=[str(p) for p in premises],
                conclusion=conclusion,
                user_message=user_message,
                history=history if isinstance(history, list) else [],
                last_attempt_solution=last_attempt_solution,
                last_evaluation_errors=(
                    [str(e) for e in last_evaluation_errors]
                    if isinstance(last_evaluation_errors, list)
                    else []
                ),
                hint_number=max(1, hint_number),
            )
            return jsonify(result), 200
        except Exception:
            return jsonify({"error": "Erro interno ao gerar dica do Agente Guia."}), 500