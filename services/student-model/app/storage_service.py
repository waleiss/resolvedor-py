import os
import random
from datetime import datetime
from typing import Any, Dict, List, Optional
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import DESCENDING, MongoClient
from pymongo.errors import ConnectionFailure, DuplicateKeyError, PyMongoError

load_dotenv()

DEFAULT_PROBLEMS: List[Dict[str, Any]] = [
    # ===== FÁCIL (4) =====
    {
        "_id": "seed_easy_01",
        "description": "Dedução Direta com Modus Ponens",
        "sentences": ["p → q", "p"],
        "conclusion": "q",
        "difficulty": "easy",
    },
    {
        "_id": "seed_easy_02",
        "description": "Negação do Consequente com Modus Tollens",
        "sentences": ["p → q", "¬q"],
        "conclusion": "¬p",
        "difficulty": "easy",
    },
    {
        "_id": "seed_easy_03",
        "description": "Eliminação com Silogismo Disjuntivo",
        "sentences": ["p ∨ q", "¬p"],
        "conclusion": "q",
        "difficulty": "easy",
    },
    {
        "_id": "seed_easy_04",
        "description": "Falácia da Afirmação do Consequente (Teste Semântico / Contraexemplo)",
        "sentences": ["p → q", "q"],
        "conclusion": "p",
        "difficulty": "easy",
    },
    # ===== MÉDIO (4) =====
    {
        "_id": "seed_medium_01",
        "description": "Encadeamento com Silogismo Hipotético e Modus Ponens",
        "sentences": ["p → q", "q → r", "p"],
        "conclusion": "r",
        "difficulty": "medium",
    },
    {
        "_id": "seed_medium_02",
        "description": "Refutação com Modus Tollens e Silogismo Disjuntivo",
        "sentences": ["p ∨ q", "p → r", "¬r"],
        "conclusion": "q",
        "difficulty": "medium",
    },
    {
        "_id": "seed_medium_03",
        "description": "Simplificação, Modus Ponens e Conjunção",
        "sentences": ["p ∧ q", "p → r"],
        "conclusion": "r ∧ q",
        "difficulty": "medium",
    },
    {
        "_id": "seed_medium_04",
        "description": "Falácia da Negação do Antecedente (Teste Semântico / Contraexemplo)",
        "sentences": ["p → q", "¬p"],
        "conclusion": "¬q",
        "difficulty": "medium",
    },
    # ===== DIFÍCIL (4) =====
    {
        "_id": "seed_hard_01",
        "description": "Cadeia Dedutiva Completa (Slide 11)",
        "sentences": ["A → B", "B → C", "C → D", "¬D", "A ∨ E"],
        "conclusion": "E",
        "difficulty": "hard",
    },
    {
        "_id": "seed_hard_02",
        "description": "Inferência com Conjunção: Toddler → Girl (Slide 16)",
        "sentences": [
            "Toddler",
            "Toddler → Child",
            "(Child ∧ Male) → Boy",
            "Infant → Child",
            "(Child ∧ Female) → Girl",
            "Female",
        ],
        "conclusion": "Girl",
        "difficulty": "hard",
    },
    {
        "_id": "seed_hard_03",
        "description": "Teoria Musical e Fluidez (Slide 20)",
        "sentences": ["(p ∧ q) → s", "r → (p ∧ q)", "r"],
        "conclusion": "q ∨ s",
        "difficulty": "hard",
    },
    {
        "_id": "seed_hard_04",
        "description": "Leis de De Morgan, Modus Tollens e Silogismo Disjuntivo",
        "sentences": ["¬(p ∨ q)", "r → p", "r ∨ s"],
        "conclusion": "s",
        "difficulty": "hard",
    },
]


class StorageService:
    """Owns MongoDB persistence for users, problems, interactions, and experiments."""

    def __init__(self, client: Optional[MongoClient] = None, db_name: Optional[str] = None):
        if client is not None:
            self.client = client
        else:
            mongodb_uri = os.getenv("MONGODB_URI") or "mongodb://mongo:27017/tcc"
            try:
                self.client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
                self.client.admin.command("ping")
            except ConnectionFailure as e:
                raise ConnectionError(f"Falha ao conectar ao MongoDB: {str(e)}")

        resolved_db = db_name or os.getenv("MONGODB_DB_NAME", "tcc")
        self.db = self.client[resolved_db]
        self.experiments_collection = self.db["experimentsnoimpossible"]
        self.problems_collection = self.db["problems"]
        self.users_collection = self.db["users"]
        self.interactions_collection = self.db["interactions"]

        self.experiments_collection.create_index([("metadata.timestamp", DESCENDING)])
        self.problems_collection.create_index([("created_at", DESCENDING)])
        self.problems_collection.create_index([("difficulty", 1)])
        self.users_collection.create_index([("email", 1)], unique=True)
        self.interactions_collection.create_index([("user_id", 1), ("timestamp", DESCENDING)])
        self.seed_default_problems_if_empty()

    def seed_default_problems_if_empty(self) -> int:
        """Populates the problems collection with 12 default problems on first run."""
        try:
            if self.problems_collection.count_documents({}) > 0:
                return 0
            base_ts = datetime.now()
            docs = []
            for idx, item in enumerate(DEFAULT_PROBLEMS):
                # Descending order keeps seed_easy_01 first when sorted by created_at DESC
                created = base_ts.replace(microsecond=max(0, 900000 - idx * 1000)).isoformat()
                docs.append({**item, "created_at": created})
            self.problems_collection.insert_many(docs)
            return len(docs)
        except Exception as err:
            print(f"[StorageService] Aviso ao popular banco de problemas inicial: {err}")
            return 0

    # ========== EXPERIMENTS ==========

    def save_experiment_result(self, document: Dict[str, Any]) -> Dict[str, Any]:
        try:
            doc_data = dict(document)
            if "_id" not in doc_data or not doc_data["_id"]:
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                pipeline = doc_data.get("metadata", {}).get("pipeline", "experiment")
                prefix = (
                    "solver_to_llm"
                    if pipeline == "solver_to_llm"
                    else "llm_to_eval"
                    if pipeline == "llm_to_evaluator"
                    else "experiment"
                )
                doc_data["_id"] = f"{prefix}_{timestamp_str}"

            self.experiments_collection.insert_one(doc_data)
            return {
                "success": True,
                "document_id": doc_data["_id"],
                "filename": doc_data["_id"],
            }
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao salvar no MongoDB: {str(e)}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_all_experiments(self) -> List[Dict[str, Any]]:
        try:
            cursor = self.experiments_collection.find(
                {},
                {
                    "_id": 1,
                    "metadata.timestamp": 1,
                    "metadata.pipeline": 1,
                    "problem.description": 1,
                },
            ).sort("metadata.timestamp", DESCENDING)
            return [
                {
                    "filename": doc["_id"],
                    "timestamp": doc["metadata"]["timestamp"],
                    "problem": doc["problem"]["description"],
                    "pipeline": doc["metadata"]["pipeline"],
                }
                for doc in cursor
            ]
        except Exception:
            return []

    def get_all_experiments_full(self) -> List[Dict[str, Any]]:
        try:
            cursor = self.experiments_collection.find({}).sort("metadata.timestamp", DESCENDING)
            experiments = []
            for doc in cursor:
                doc_data = dict(doc)
                doc_id = doc_data.pop("_id", None)
                doc_data.setdefault("metadata", {})["filename"] = doc_id
                experiments.append(doc_data)
            return experiments
        except Exception:
            return []

    def get_experiments_evaluation(self) -> List[Dict[str, Any]]:
        try:
            cursor = self.experiments_collection.find({"metadata.pipeline": "solver_to_llm"})
            by_diff: Dict[str, List[Dict[str, Any]]] = {"easy": [], "medium": [], "hard": []}
            for doc in cursor:
                doc_data = dict(doc)
                doc_id = doc_data.pop("_id", None)
                doc_data.setdefault("metadata", {})["filename"] = doc_id
                diff = doc_data.get("problem", {}).get("difficulty", "medium").lower()
                if diff in by_diff:
                    by_diff[diff].append(doc_data)

            rng = random.Random(77)
            sample: List[Dict[str, Any]] = []
            for key, limit in (("easy", 6), ("medium", 7), ("hard", 7)):
                pool = by_diff[key]
                sample.extend(rng.sample(pool, limit) if len(pool) > limit else pool)
            return sample
        except Exception:
            return []

    def save_experiment_evaluation(
        self,
        filename: str,
        evaluator: str,
        clareza: int,
        justificativa: int,
        consistencia: int,
    ) -> Dict[str, Any]:
        try:
            result = self.experiments_collection.update_one(
                {"_id": filename},
                {
                    "$set": {
                        f"qualitative_eval.{evaluator}": {
                            "clareza": clareza,
                            "justificativa": justificativa,
                            "consistencia": consistencia,
                        }
                    }
                },
            )
            if result.matched_count == 0:
                return {"success": False, "error": "Experimento não encontrado"}
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_experiment(self, document_id: str) -> Dict[str, Any]:
        try:
            doc = self.experiments_collection.find_one({"_id": document_id})
            if not doc:
                return {"success": False, "error": "Experimento não encontrado"}
            doc_data = dict(doc)
            doc_data.pop("_id", None)
            doc_data.setdefault("metadata", {})["filename"] = document_id
            return {"success": True, "data": doc_data}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== PROBLEMS ==========

    def get_all_problems(self, difficulty: Optional[str] = None) -> List[Dict[str, Any]]:
        try:
            query = {"difficulty": difficulty.lower()} if difficulty else {}
            cursor = self.problems_collection.find(query).sort("created_at", DESCENDING)
            return [
                {
                    "id": str(doc["_id"]),
                    "description": doc["description"],
                    "sentences": doc["sentences"],
                    "conclusion": doc["conclusion"],
                    "difficulty": doc["difficulty"],
                    "created_at": doc["created_at"],
                }
                for doc in cursor
            ]
        except Exception:
            return []

    def add_problem(
        self,
        description: str,
        sentences: List[str],
        conclusion: str,
        difficulty: str = "medium",
    ) -> Dict[str, Any]:
        try:
            now_iso = datetime.now().isoformat()
            problem_id = f"prob_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
            doc = {
                "_id": problem_id,
                "description": description.strip(),
                "sentences": [str(s).strip() for s in sentences if str(s).strip()],
                "conclusion": conclusion.strip(),
                "difficulty": (difficulty or "medium").strip().lower(),
                "created_at": now_iso,
            }
            self.problems_collection.insert_one(doc)
            return {
                "success": True,
                "problem": {
                    "id": problem_id,
                    "description": doc["description"],
                    "sentences": doc["sentences"],
                    "conclusion": doc["conclusion"],
                    "difficulty": doc["difficulty"],
                    "created_at": doc["created_at"],
                },
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== USERS ==========

    @staticmethod
    def _serialize_user(document: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(document["_id"]),
            "name": document["name"],
            "email": document["email"],
            "birthDate": document["birth_date"],
            "createdAt": document["created_at"],
        }

    def create_user(
        self, name: str, email: str, birth_date: str, password_hash: str
    ) -> Dict[str, Any]:
        try:
            now_iso = datetime.now().isoformat()
            doc = {
                "name": name.strip(),
                "email": email.strip().lower(),
                "birth_date": birth_date.strip(),
                "password_hash": password_hash,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
            result = self.users_collection.insert_one(doc)
            doc["_id"] = result.inserted_id
            return {"success": True, "user": self._serialize_user(doc)}
        except DuplicateKeyError:
            return {
                "success": False,
                "error": "Já existe uma conta cadastrada com este e-mail.",
            }
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao cadastrar usuário: {str(e)}"}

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
        self, user_id: str, name: str, email: str, birth_date: str
    ) -> Dict[str, Any]:
        try:
            if not ObjectId.is_valid(user_id):
                return {"success": False, "error": "Usuário inválido."}
            oid = ObjectId(user_id)
            result = self.users_collection.update_one(
                {"_id": oid},
                {
                    "$set": {
                        "name": name.strip(),
                        "email": email.strip().lower(),
                        "birth_date": birth_date.strip(),
                        "updated_at": datetime.now().isoformat(),
                    }
                },
            )
            if result.matched_count == 0:
                return {"success": False, "error": "Conta não encontrada."}
            updated = self.users_collection.find_one({"_id": oid})
            if not updated:
                return {"success": False, "error": "Conta não encontrada."}
            return {"success": True, "user": self._serialize_user(updated)}
        except DuplicateKeyError:
            return {
                "success": False,
                "error": "Este e-mail já está em uso por outra conta.",
            }
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao atualizar perfil: {str(e)}"}

    def update_user_password(self, user_id: str, password_hash: str) -> Dict[str, Any]:
        try:
            if not ObjectId.is_valid(user_id):
                return {"success": False, "error": "Usuário inválido."}
            result = self.users_collection.update_one(
                {"_id": ObjectId(user_id)},
                {
                    "$set": {
                        "password_hash": password_hash,
                        "updated_at": datetime.now().isoformat(),
                    }
                },
            )
            if result.matched_count == 0:
                return {"success": False, "error": "Conta não encontrada."}
            return {"success": True}
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao atualizar senha: {str(e)}"}

    # ========== INTERACTIONS ==========

    def add_interaction(
        self,
        user_id: str,
        event_type: str,
        problem_id: str,
        problem_title: str,
        topic: str,
        description: str,
        time_str: str,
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
                "timestamp": now_ms,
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
                    "timestamp": doc["timestamp"],
                },
            }
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao registrar interação: {str(e)}"}

    def get_user_learning_summary(self, user_id: str, limit: int = 50) -> Dict[str, Any]:
        try:
            docs = list(
                self.interactions_collection.find({"user_id": user_id}).sort("timestamp", DESCENDING)
            )
            problems: Dict[str, Dict[str, Any]] = {}
            events: List[Dict[str, Any]] = []
            for idx, doc in enumerate(docs):
                if idx < limit:
                    events.append(
                        {
                            "id": str(doc["_id"]),
                            "type": doc["type"],
                            "problemId": doc["problem_id"],
                            "problemTitle": doc["problem_title"],
                            "description": doc["description"],
                            "time": doc["time"],
                            "timestamp": doc["timestamp"],
                        }
                    )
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
                        "updatedAt": doc["timestamp"],
                    }
                entry = problems[pid]
                if doc["type"] == "acerto":
                    entry["successes"] += 1
                    entry["status"] = "concluido"
                elif doc["type"] == "erro":
                    entry["errors"] += 1
                elif doc["type"] == "dica":
                    entry["hints"] += 1
            return {"success": True, "problems": problems, "events": events}
        except PyMongoError as e:
            return {
                "success": False,
                "error": f"Erro ao carregar histórico: {str(e)}",
                "problems": {},
                "events": [],
            }

    def clear_user_interactions(self, user_id: str) -> Dict[str, Any]:
        try:
            self.interactions_collection.delete_many({"user_id": user_id})
            return {"success": True}
        except PyMongoError as e:
            return {"success": False, "error": f"Erro ao limpar histórico: {str(e)}"}
