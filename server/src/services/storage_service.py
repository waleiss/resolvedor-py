import os
from datetime import datetime
from dotenv import load_dotenv
from typing import List, Dict, Any, Optional
from bson import ObjectId
from pymongo import MongoClient, DESCENDING
from pymongo.errors import ConnectionFailure, DuplicateKeyError, PyMongoError

load_dotenv()

class StorageService:
    """Serviço para armazenar resultados, problemas, usuários e interações no MongoDB"""
    
    def __init__(self):
        """
        Inicializa o serviço de armazenamento com MongoDB.
        Conecta ao banco de dados configurado (padrão 'tcc') e collections do sistema.
        """
        mongodb_uri = os.getenv('MONGODB_URI')
        if not mongodb_uri:
            raise ValueError("MONGODB_URI não encontrada no arquivo .env")
        
        try:
            self.client = MongoClient(mongodb_uri)
            # Testa a conexão
            self.client.admin.command('ping')
            
            db_name = os.getenv('MONGODB_DB_NAME', 'tcc')
            self.db = self.client[db_name]
            self.experiments_collection = self.db['experimentsnoimpossible']
            self.problems_collection = self.db['problems']
            self.users_collection = self.db['users']
            self.interactions_collection = self.db['interactions']
            
            # Cria índices para ordenação e unicidade eficientes
            self.experiments_collection.create_index([("metadata.timestamp", DESCENDING)])
            self.problems_collection.create_index([("created_at", DESCENDING)])
            self.problems_collection.create_index([("difficulty", 1)])
            self.users_collection.create_index([("email", 1)], unique=True)
            self.interactions_collection.create_index([("user_id", 1), ("timestamp", DESCENDING)])
            
        except ConnectionFailure as e:
            raise ConnectionError(f"Falha ao conectar ao MongoDB: {str(e)}")
        except Exception as e:
            raise Exception(f"Erro ao inicializar StorageService: {str(e)}")
    
    def save_experiment_result(self, document: Dict[str, Any]) -> Dict[str, Any]:
        """
        Salva um experimento já normalizado no schema padrão.

        Args:
            document: Documento completo do experimento

        Returns:
            Dict com informações sobre o documento salvo
        """
        try:
            doc_data = dict(document)

            if "_id" not in doc_data or not doc_data["_id"]:
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                pipeline = doc_data.get("metadata", {}).get("pipeline", "experiment")
                prefix = "solver_to_llm" if pipeline == "solver_to_llm" else "llm_to_eval" if pipeline == "llm_to_evaluator" else "experiment"
                doc_data["_id"] = f"{prefix}_{timestamp_str}"

            self.experiments_collection.insert_one(doc_data)

            return {
                "success": True,
                "document_id": doc_data["_id"],
                "filename": doc_data["_id"]
            }

        except PyMongoError as e:
            return {
                "success": False,
                "error": f"Erro ao salvar no MongoDB: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_all_experiments(self) -> List[Dict[str, Any]]:
        """
        Retorna lista de todos os experimentos salvos no MongoDB.
        
        Returns:
            Lista de dicionários com informações dos experimentos
        """
        try:
            # Busca todos os documentos, ordenados por timestamp (mais recente primeiro)
            cursor = self.experiments_collection.find(
                {},
                {
                    "_id": 1,
                    "metadata.timestamp": 1,
                    "metadata.pipeline": 1,
                    "problem.description": 1
                }
            ).sort("metadata.timestamp", DESCENDING)
            
            experiments = []
            for doc in cursor:
                experiments.append({
                    "filename": doc["_id"],  # Usa _id como filename para compatibilidade
                    "timestamp": doc["metadata"]["timestamp"],
                    "problem": doc["problem"]["description"],
                    "pipeline": doc["metadata"]["pipeline"]
                })
            
            return experiments
            
        except PyMongoError as e:
            print(f"Erro ao buscar experimentos: {str(e)}")
            return []
        except Exception as e:
            print(f"Erro inesperado ao buscar experimentos: {str(e)}")
            return []

    def get_all_experiments_full(self) -> List[Dict[str, Any]]:
        """
        Retorna lista completa de todos os experimentos salvos no MongoDB.

        Returns:
            Lista de documentos completos dos experimentos
        """
        try:
            cursor = self.experiments_collection.find({}).sort("metadata.timestamp", DESCENDING)

            experiments = []
            for doc in cursor:
                doc_data = dict(doc)
                doc_data.pop("_id", None)

                if "metadata" not in doc_data:
                    doc_data["metadata"] = {}
                doc_data["metadata"]["filename"] = doc.get("_id")

                experiments.append(doc_data)

            return experiments

        except PyMongoError as e:
            print(f"Erro ao buscar experimentos completos: {str(e)}")
            return []
        except Exception as e:
            print(f"Erro inesperado ao buscar experimentos completos: {str(e)}")
            return []
    
    def get_experiments_evaluation(self) -> List[Dict[str, Any]]:
        """
        Retorna uma amostra de 20 experimentos do pipeline 'solver_to_llm',
        divididos por dificuldade (6 fáceis, 7 médios, 7 difíceis).
        Usa random no python com seed 77.
        """
        try:
            import random
            cursor = self.experiments_collection.find({"metadata.pipeline": "solver_to_llm"})
            
            experiments_by_diff = {"easy": [], "medium": [], "hard": []}
            for doc in cursor:
                doc_data = dict(doc)
                _id = doc_data.pop("_id", None)
                if "metadata" not in doc_data:
                    doc_data["metadata"] = {}
                doc_data["metadata"]["filename"] = _id
                
                diff = doc_data.get("problem", {}).get("difficulty", "medium").lower()
                if diff in experiments_by_diff:
                    experiments_by_diff[diff].append(doc_data)
                
            # Random seed 77
            rng = random.Random(77)
            
            sample = []
            
            # Sample 6 easy
            easy_pool = experiments_by_diff["easy"]
            if len(easy_pool) > 6:
                sample.extend(rng.sample(easy_pool, 6))
            else:
                sample.extend(easy_pool)
                
            # Sample 7 medium
            medium_pool = experiments_by_diff["medium"]
            if len(medium_pool) > 7:
                sample.extend(rng.sample(medium_pool, 7))
            else:
                sample.extend(medium_pool)
                
            # Sample 7 hard
            hard_pool = experiments_by_diff["hard"]
            if len(hard_pool) > 7:
                sample.extend(rng.sample(hard_pool, 7))
            else:
                sample.extend(hard_pool)
                
            return sample
            
        except PyMongoError as e:
            print(f"Erro ao buscar amostra de experimentos: {str(e)}")
            return []
        except Exception as e:
            print(f"Erro inesperado ao buscar amostra de experimentos: {str(e)}")
            return []

    def save_experiment_evaluation(self, filename: str, evaluator: str, clareza: int, justificativa: int, consistencia: int) -> Dict[str, Any]:
        """Salva a avaliação de um especialista em um experimento."""
        try:
            update_field = f"qualitative_eval.{evaluator}"
            eval_data = {
                "clareza": clareza,
                "justificativa": justificativa,
                "consistencia": consistencia
            }
            
            result = self.experiments_collection.update_one(
                {"_id": filename},
                {"$set": {update_field: eval_data}}
            )
            
            if result.matched_count == 0:
                return {"success": False, "error": "Experimento não encontrado"}
                
            return {"success": True}
            
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao salvar avaliação: {str(e)}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_experiment(self, document_id: str) -> Dict[str, Any]:
        """
        Recupera um experimento específico pelo ID do documento.
        
        Args:
            document_id: ID do documento do experimento (equivalente ao filename)
            
        Returns:
            Dados do experimento ou dict com erro
        """
        try:
            document = self.experiments_collection.find_one({"_id": document_id})
            
            if not document:
                return {
                    "success": False,
                    "error": "Experimento não encontrado"
                }
            
            # Remove o _id do retorno para evitar problemas de serialização
            doc_data = dict(document)
            doc_data.pop("_id", None)
            
            # Adiciona o _id como filename na metadata para compatibilidade
            if "metadata" not in doc_data:
                doc_data["metadata"] = {}
            doc_data["metadata"]["filename"] = document_id
            
            return {
                "success": True,
                "data": doc_data
            }
            
        except PyMongoError as e:
            return {
                "success": False,
                "error": f"Erro ao buscar experimento: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    # ========== MÉTODOS PARA GERENCIAR PROBLEMAS ==========
    
    def get_all_problems(
        self,
        difficulty: str = None
    ) -> List[Dict[str, Any]]:
        """
        Retorna lista de todos os problemas cadastrados.
        
        Args:
            difficulty: Filtrar por dificuldade (opcional)
            
        Returns:
            Lista de problemas
        """
        try:
            # Monta o filtro
            query = {}
            if difficulty:
                query["difficulty"] = difficulty.lower()
            
            # Busca os documentos
            cursor = self.problems_collection.find(query).sort("created_at", DESCENDING)
            
            problems = []
            for doc in cursor:
                problem = {
                    "id": doc["_id"],
                    "description": doc["description"],
                    "sentences": doc["sentences"],
                    "conclusion": doc["conclusion"],
                    "difficulty": doc["difficulty"],
                    "created_at": doc["created_at"]
                }
                problems.append(problem)
            
            return problems
            
        except PyMongoError as e:
            print(f"Erro ao buscar problemas: {str(e)}")
            return []
        except Exception as e:
            print(f"Erro inesperado ao buscar problemas: {str(e)}")
            return []
    
    def get_problem(self, problem_id: str) -> Dict[str, Any]:
        """
        Recupera um problema específico pelo ID.
        
        Args:
            problem_id: ID do problema
            
        Returns:
            Dados do problema ou dict com erro
        """
        try:
            document = self.problems_collection.find_one({"_id": problem_id})
            
            if not document:
                return {
                    "success": False,
                    "error": "Problema não encontrado"
                }
            
            problem = {
                "id": document["_id"],
                "description": document["description"],
                "sentences": document["sentences"],
                "conclusion": document["conclusion"],
                "difficulty": document["difficulty"],
                "created_at": document["created_at"]
            }
            
            return {
                "success": True,
                "data": problem
            }
            
        except PyMongoError as e:
            return {
                "success": False,
                "error": f"Erro ao buscar problema: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    # ========== USUÁRIOS (AUTENTICAÇÃO E PERFIL) ==========

    @staticmethod
    def _serialize_user(document: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(document["_id"]),
            "name": document["name"],
            "email": document["email"],
            "birthDate": document["birth_date"],
            "createdAt": document["created_at"]
        }

    def create_user(
        self,
        name: str,
        email: str,
        birth_date: str,
        password_hash: str
    ) -> Dict[str, Any]:
        try:
            now_iso = datetime.now().isoformat()
            doc = {
                "name": name.strip(),
                "email": email.strip().lower(),
                "birth_date": birth_date.strip(),
                "password_hash": password_hash,
                "created_at": now_iso,
                "updated_at": now_iso
            }
            result = self.users_collection.insert_one(doc)
            doc["_id"] = result.inserted_id
            return {
                "success": True,
                "user": self._serialize_user(doc)
            }
        except DuplicateKeyError:
            return {
                "success": False,
                "error": "Já existe uma conta cadastrada com este e-mail."
            }
        except PyMongoError as e:
            return {
                "success": False,
                "error": f"Erro ao cadastrar usuário: {str(e)}"
            }

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        try:
            return self.users_collection.find_one({"email": email.strip().lower()})
        except PyMongoError:
            return None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        try:
            if not ObjectId.is_valid(user_id):
                return None
            return self.users_collection.find_one({"_id": ObjectId(user_id)})
        except PyMongoError:
            return None

    def update_user_profile(
        self,
        user_id: str,
        name: str,
        email: str,
        birth_date: str
    ) -> Dict[str, Any]:
        try:
            if not ObjectId.is_valid(user_id):
                return {"success": False, "error": "Usuário inválido."}

            oid = ObjectId(user_id)
            normalized_email = email.strip().lower()
            now_iso = datetime.now().isoformat()

            result = self.users_collection.update_one(
                {"_id": oid},
                {
                    "$set": {
                        "name": name.strip(),
                        "email": normalized_email,
                        "birth_date": birth_date.strip(),
                        "updated_at": now_iso
                    }
                }
            )
            if result.matched_count == 0:
                return {"success": False, "error": "Conta não encontrada."}

            updated = self.users_collection.find_one({"_id": oid})
            if not updated:
                return {"success": False, "error": "Conta não encontrada."}

            return {
                "success": True,
                "user": self._serialize_user(updated)
            }
        except DuplicateKeyError:
            return {
                "success": False,
                "error": "Este e-mail já está em uso por outra conta."
            }
        except PyMongoError as e:
            return {
                "success": False,
                "error": f"Erro ao atualizar perfil: {str(e)}"
            }

    def update_user_password(self, user_id: str, password_hash: str) -> Dict[str, Any]:
        try:
            if not ObjectId.is_valid(user_id):
                return {"success": False, "error": "Usuário inválido."}

            result = self.users_collection.update_one(
                {"_id": ObjectId(user_id)},
                {
                    "$set": {
                        "password_hash": password_hash,
                        "updated_at": datetime.now().isoformat()
                    }
                }
            )
            if result.matched_count == 0:
                return {"success": False, "error": "Conta não encontrada."}
            return {"success": True}
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao atualizar senha: {str(e)}"}

    # ========== INTERAÇÕES DE APRENDIZAGEM ==========

    def add_interaction(
        self,
        user_id: str,
        event_type: str,
        problem_id: str,
        problem_title: str,
        topic: str,
        description: str,
        time_str: str
    ) -> Dict[str, Any]:
        try:
            now_ms = int(datetime.now().timestamp() * 1000)
            doc = {
                "user_id": user_id,
                "type": event_type,
                "problem_id": problem_id,
                "problem_title": problem_title,
                "topic": topic,
                "description": description,
                "time": time_str,
                "timestamp": now_ms
            }
            result = self.interactions_collection.insert_one(doc)
            return {
                "success": True,
                "event": {
                    "id": str(result.inserted_id),
                    "type": doc["type"],
                    "problemId": doc["problem_id"],
                    "problemTitle": doc["problem_title"],
                    "description": doc["description"],
                    "time": doc["time"],
                    "timestamp": doc["timestamp"]
                }
            }
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao registrar interação: {str(e)}"}

    def get_user_learning_summary(self, user_id: str, limit: int = 50) -> Dict[str, Any]:
        try:
            cursor = self.interactions_collection.find({"user_id": user_id}).sort("timestamp", DESCENDING)
            docs = list(cursor)

            problems: Dict[str, Dict[str, Any]] = {}
            events: List[Dict[str, Any]] = []

            for idx, doc in enumerate(docs):
                if idx < limit:
                    events.append({
                        "id": str(doc["_id"]),
                        "type": doc["type"],
                        "problemId": doc["problem_id"],
                        "problemTitle": doc["problem_title"],
                        "description": doc["description"],
                        "time": doc["time"],
                        "timestamp": doc["timestamp"]
                    })

                pid = doc["problem_id"]
                if pid not in problems:
                    problems[pid] = {
                        "problemId": pid,
                        "title": doc["problem_title"],
                        "topic": doc.get("topic", "Lógica Proposicional"),
                        "status": "pendente",
                        "successes": 0,
                        "errors": 0,
                        "hints": 0,
                        "updatedAt": doc["timestamp"]
                    }

                entry = problems[pid]
                if doc["type"] == "acerto":
                    entry["successes"] += 1
                    entry["status"] = "concluido"
                elif doc["type"] == "erro":
                    entry["errors"] += 1
                elif doc["type"] == "dica":
                    entry["hints"] += 1

            return {
                "success": True,
                "problems": problems,
                "events": events
            }
        except PyMongoError as e:
            return {
                "success": False,
                "error": f"Erro ao carregar histórico: {str(e)}",
                "problems": {},
                "events": []
            }

    def clear_user_interactions(self, user_id: str) -> Dict[str, Any]:
        try:
            self.interactions_collection.delete_many({"user_id": user_id})
            return {"success": True}
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao limpar histórico: {str(e)}"}
