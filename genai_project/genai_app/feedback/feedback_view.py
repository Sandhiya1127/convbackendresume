# import json
# from django.views.decorators.csrf import csrf_exempt
# from django.http import JsonResponse
# # from langchain.vectorstores import Chroma
# # from langchain.embeddings import HuggingFaceEmbeddings
# from langchain_community.vectorstores import Chroma
# from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain_huggingface import HuggingFaceEmbeddings
# from sentence_transformers import CrossEncoder
# # Load or initialize your vector store
# # embedding_model = HuggingFaceEmbeddings(model_name="BAAI/bge-large-en-v1.5", model_kwargs={"device": "cpu"})


# # Initialize models
# # Initialize models
# try:
#     embedding_model = HuggingFaceEmbeddings(model_name="BAAI/bge-large-en-v1.5",model_kwargs={"device": "cpu"})

#     # embedding_model = OpenAIEmbeddings(
#     #     model="text-embedding-3-large",
#     #     openai_api_key=OPENROUTER_API_KEY
#     # )
#     rerank_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-12-v2')
# except Exception as e:
#     # logger.error(f"Failed to initialize models: {e}")
#     embedding_model = HuggingFaceEmbeddings(
#     model_name="BAAI/bge-small-en-v1.5",
#     model_kwargs={"device_map": "cpu", "torch_dtype": "float32"}
# )
#     rerank_model = None

# vector_db = Chroma(persist_directory="db/chroma_feedback", embedding_function=embedding_model)

# @csrf_exempt
# def feedback_view(request):
#     if request.method != "POST":
#         return JsonResponse({"error": "Invalid method"}, status=405)

#     try:
#         data = json.loads(request.body)
#         feedback = data.get("feedback")
#         question = data.get("question", "")
#         answer = data.get("answer", "")
#         sql = data.get("sql", "")
#         summary = data.get("summary", "")
#         recommendation = data.get("recommendation", "")
#         session_id = data.get("session_id", "")

#         if feedback == "yes":
#             print(f"✅ Storing feedback for question: {question}")
#             vector_db.add_texts(
#                 texts=[question],
#                 metadatas=[{
#                     "answer": answer,
#                     "sql": sql,
#                     "summary": summary,
#                     "recommendation": recommendation,
#                     "session_id": session_id,
#                     "feedback": "positive"
#                 }]
#             )
#             return JsonResponse({"status": "stored", "success": True})

#         elif feedback == "no":
#             print(f"🔁 Triggering re-generation for question: {question}")
#             return JsonResponse({
#                 "status": "regenerating",
#                 "success": True,
#                 "message": "Re-run the query on frontend"
#             })

#         return JsonResponse({"error": "Invalid feedback option"}, status=400)

#     except Exception as e:
#         print("❌ Error in feedback_view:", str(e))
#         return JsonResponse({"error": str(e)}, status=500)



import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
# from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings   # ✅ keep only this
from sentence_transformers import CrossEncoder
from langchain_chroma import Chroma
from langchain.schema import Document
# from .utils.stream import store_general_feedback
from django.utils.timezone import now
import re
from sqlalchemy import text
from .utils.stream import jsonl_line


import os, logging
from typing import Any, List

logger = logging.getLogger(__name__)

# ------------------------------
# Lazy RERANKER (CrossEncoder)
# ------------------------------
_rerank_singleton = None

class _NoOpReranker:
    def predict(self, pairs: List[Any]):
        # same interface as CrossEncoder.predict
        return [0.0] * len(pairs)

def get_reranker():
    """
    Load CrossEncoder on first use. Will NOT hit network if HF_LOCAL_ONLY=1
    or if RERANK_LOCAL_DIR is provided. Falls back to a no-op reranker.
    """
    global _rerank_singleton
    if _rerank_singleton is not None:
        return _rerank_singleton
    try:
        from sentence_transformers import CrossEncoder
        model_id = os.getenv("RERANK_MODEL_ID", "cross-encoder/ms-marco-MiniLM-L-12-v2")
        local_dir = os.getenv("RERANK_LOCAL_DIR", "").strip()
        local_only = os.getenv("HF_LOCAL_ONLY", "1") == "1"

        if local_dir:
            logger.info("Loading reranker from local: %s", local_dir)
            _rerank_singleton = CrossEncoder(local_dir)
        else:
            kwargs = {"local_files_only": True} if local_only else {}
            logger.info("Loading reranker: %s (local_files_only=%s)", model_id, kwargs.get("local_files_only"))
            _rerank_singleton = CrossEncoder(model_id, **kwargs)

    except Exception as e:
        logger.exception("Reranker load failed; using NoOp: %s", e)
        _rerank_singleton = _NoOpReranker()

    return _rerank_singleton

# ------------------------------
# Lazy EMBEDDINGS + CHROMA
# ------------------------------
_embedding_singleton = None
_vector_db_singleton = None
_general_db_singleton = None

def get_embedding():
    """
    Load embeddings on first use.
    Honors HF_LOCAL_ONLY=1 to avoid network downloads in prod.
    """
    global _embedding_singleton
    if _embedding_singleton is not None:
        return _embedding_singleton

    from langchain_community.embeddings import HuggingFaceEmbeddings  # import lazily
    model_main = os.getenv("EMBED_MODEL_ID", "BAAI/bge-large-en-v1.5")
    model_fallback = os.getenv("EMBED_MODEL_FALLBACK", "BAAI/bge-small-en-v1.5")
    local_only = os.getenv("HF_LOCAL_ONLY", "1") == "1"

    try:
        logger.info("Loading embedding model: %s (local_only=%s)", model_main, local_only)
        _embedding_singleton = HuggingFaceEmbeddings(
            model_name=model_main,
            model_kwargs={"device": "cpu", **({"local_files_only": True} if local_only else {})}
        )
    except Exception as e:
        logger.warning("Embedding load failed (%s). Falling back to %s", e, model_fallback)
        _embedding_singleton = HuggingFaceEmbeddings(
            model_name=model_fallback,
            model_kwargs={"device": "cpu", **({"local_files_only": True} if local_only else {})}
        )
    return _embedding_singleton

def get_vector_db():
    """Chroma for SQL-feedback."""
    global _vector_db_singleton
    if _vector_db_singleton is not None:
        return _vector_db_singleton
    from langchain_chroma import Chroma  # import lazily
    embed = get_embedding()
    _vector_db_singleton = Chroma(
        persist_directory=os.getenv("CHROMA_SQL_FEEDBACK_DIR", "/home/prochurn/ConvoBackend/genai_project/chroma/chroma_feedback"),
        embedding_function=embed
    )
    return _vector_db_singleton

def get_general_db():
    """Chroma for general Q/A feedback."""
    global _general_db_singleton
    if _general_db_singleton is not None:
        return _general_db_singleton
    from langchain_chroma import Chroma  # import lazily
    embed = get_embedding()
    _general_db_singleton = Chroma(
        persist_directory=os.getenv("CHROMA_GENERAL_DIR", "/home/prochurn/ConvoBackend/genai_project/chroma_general_db/chroma_general"),
        embedding_function=embed
    )
    return _general_db_singleton


# ✅ Helper for normalization
def normalize_question(q: str) -> str:
    """Lowercase, strip, collapse spaces, remove trailing punctuation."""
    if not q:
        return ""
    q = q.strip().lower()
    q = re.sub(r"\s+", " ", q)         # collapse multiple spaces
    q = re.sub(r"[?!.;,]+$", "", q)    # remove trailing ? . , etc.
    return q

# =====================================
# 🔹 Store General Feedback
# =====================================
def store_general_feedback(question, answer, session_id, feedback="auto"):
    try:
        q_norm = normalize_question(question)
        doc_id = f"{session_id}:{q_norm}"
        metadata = {
            "answer": answer,
            "session_id": session_id,
            "feedback": feedback,
            "doc_id": doc_id,
            "timestamp": now().isoformat()
        }
        get_general_db().add_texts(
            texts=[q_norm],
            metadatas=[metadata],
            ids=[doc_id]
        )
        print(f"💾 Stored/updated GENERAL doc_id={doc_id} (feedback={feedback})")
    except Exception as e:
        print(f"⚠️ Could not store in General DB: {e}")

# =====================================
# 🔹 Feedback View
# =====================================
@csrf_exempt
def feedback_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    try:
        data = json.loads(request.body)
        feedback = data.get("feedback")
        question = data.get("question", "")
        answer = data.get("answer", "")
        sql = data.get("sql", "")
        summary = data.get("summary", "")
        recommendation = data.get("recommendation", "")
        session_id = data.get("session_id", "")
        is_general = data.get("is_general", False)
        source = data.get("source", "")

        if not question:
            return JsonResponse({"error": "Missing question"}, status=400)

        # ✅ Normalize the question for dedup consistency
        q_norm = normalize_question(question)
        doc_id = f"{session_id}:{q_norm}"

        # ✅ Explicit rule: ask_qwen responses go to general DB
        if source == "ask_qwen":
            is_general = True

        # ✅ Fallback: no SQL/summary/recommendation → treat as general
        if not is_general and not sql and not summary and not recommendation:
            is_general = True

        if is_general:
            store_general_feedback(
                question=q_norm,
                answer=answer,
                session_id=session_id,
                feedback="positive" if feedback == "yes" else "negative"
            )
            return JsonResponse({
                "status": "stored/updated",
                "db": "general",
                "success": True
            })

        # Else → SQL feedback DB
        metadata = {
            "answer": answer,
            "sql": sql,
            "summary": summary,
            "recommendation": recommendation,
            "session_id": session_id,
            "feedback": "positive" if feedback == "yes" else "negative",
            "doc_id": doc_id,
            "timestamp": now().isoformat()
        }

        vector_db.add_texts(
            texts=[q_norm],
            metadatas=[metadata],
            ids=[doc_id]
        )

        if feedback == "yes":
            print(f"✅ Stored SQL {doc_id} as positive")
            return JsonResponse({"status": "stored/updated", "db": "sql_feedback", "success": True})
        elif feedback == "no":
            print(f"🔴 Stored SQL {doc_id} as negative")
            return JsonResponse({
                "status": "stored/updated",
                "db": "sql_feedback",
                "success": True,
                "message": "Re-run the query on frontend"
            })

        return JsonResponse({"error": "Invalid feedback option"}, status=400)

    except Exception as e:
        print("❌ Error in feedback_view:", str(e))
        return JsonResponse({"error": str(e)}, status=500)

def store_general_feedback159(question, answer, session_id, feedback="auto"):
    """Store Q/A for general questions into a separate Chroma DB"""
    try:
        doc_id = f"{session_id}:{question.lower().strip()}"
        metadata = {
            "answer": answer,
            "session_id": session_id,
            "feedback": feedback,
            "doc_id": doc_id,
            "timestamp": now().isoformat()
        }
        get_general_db().add_texts(
            texts=[question],
            metadatas=[metadata],
            ids=[doc_id]
        )
        print(f"💾 Stored/updated GENERAL doc_id={doc_id} (feedback={feedback})")
    except Exception as e:
        print(f"⚠️ Could not store in General DB: {e}")
# =====================================
# 🔹 Feedback View (SQL + General)
# =====================================
@csrf_exempt
def feedback_view159(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    try:
        data = json.loads(request.body)
        feedback = data.get("feedback")   # yes / no
        question = data.get("question", "")
        answer = data.get("answer", "")
        sql = data.get("sql", "")
        summary = data.get("summary", "")
        recommendation = data.get("recommendation", "")
        session_id = data.get("session_id", "")
        is_general = data.get("is_general", False)  # 🔹 flag for general feedback

        if not question:
            return JsonResponse({"error": "Missing question"}, status=400)

        doc_id = f"{session_id}:{question.lower().strip()}"

        if is_general:
            # store in GENERAL DB
            store_general_feedback(
                question,
                answer,
                session_id,
                feedback="positive" if feedback == "yes" else "negative"
            )
            return JsonResponse({"status": "stored/updated", "db": "general", "success": True})

        else:
            # store in SQL feedback DB
            metadata = {
                "answer": answer,
                "sql": sql,
                "summary": summary,
                "recommendation": recommendation,
                "session_id": session_id,
                "feedback": "positive" if feedback == "yes" else "negative",
                "doc_id": doc_id,
                "timestamp": now().isoformat()
            }

            vector_db.add_texts(
                texts=[question],
                metadatas=[metadata],
                ids=[doc_id]
            )

            if feedback == "yes":
                print(f"✅ Marked SQL {doc_id} as positive")
                return JsonResponse({"status": "stored/updated", "db": "sql_feedback", "success": True})
            elif feedback == "no":
                print(f"🔴 Marked SQL {doc_id} as negative")
                return JsonResponse({
                    "status": "regenerating",
                    "db": "sql_feedback",
                    "success": True,
                    "message": "Re-run the query on frontend"
                })

        return JsonResponse({"error": "Invalid feedback option"}, status=400)

    except Exception as e:
        print("❌ Error in feedback_view:", str(e))
        return JsonResponse({"error": str(e)}, status=500)

#workingcode bfr generaldb
@csrf_exempt
def feedback_view11(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    try:
        from langchain.schema import Document
        data = json.loads(request.body)
        feedback = data.get("feedback")
        question = data.get("question", "")
        answer = data.get("answer", "")
        sql = data.get("sql", "")
        summary = data.get("summary", "")
        recommendation = data.get("recommendation", "")
        session_id = data.get("session_id", "")

        if not question:
            return JsonResponse({"error": "Missing question"}, status=400)

        doc_id = f"{session_id}:{question.lower().strip()}"
        metadata = {
            "answer": answer,
            "sql": sql,
            "summary": summary,
            "recommendation": recommendation,
            "session_id": session_id,
            "feedback": "positive" if feedback == "yes" else "negative",
            "doc_id": doc_id
        }

        if feedback == "yes":
            vector_db.add_texts(
                texts=[question],
                metadatas=[metadata],
                ids=[doc_id]
            )
            print(f"✅ Marked {doc_id} as positive")
            return JsonResponse({"status": "stored/updated", "success": True})

        elif feedback == "no":
            vector_db.add_texts(
                texts=[question],
                metadatas=[metadata],
                ids=[doc_id]
            )
            print(f"🔴 Marked {doc_id} as negative")
            return JsonResponse({
                "status": "regenerating",
                "success": True,
                "message": "Re-run the query on frontend"
            })

        return JsonResponse({"error": "Invalid feedback option"}, status=400)

    except Exception as e:
        print("❌ Error in feedback_view:", str(e))
        return JsonResponse({"error": str(e)}, status=500)


# @csrf_exempt
# def feedback_view(request):
#     if request.method != "POST":
#         return JsonResponse({"error": "Invalid method"}, status=405)

#     try:
#         data = json.loads(request.body)
#         feedback = data.get("feedback")
#         question = data.get("question", "")
#         answer = data.get("answer", "")
#         sql = data.get("sql", "")
#         summary = data.get("summary", "")
#         recommendation = data.get("recommendation", "")
#         session_id = data.get("session_id", "")

#         if feedback == "yes":
#             print(f"✅ Storing feedback for question: {question}")
#             vector_db.add_texts(
#                 texts=[question],
#                 metadatas=[{
#                     "answer": answer,
#                     "sql": sql,
#                     "summary": summary,
#                     "recommendation": recommendation,
#                     "session_id": session_id,
#                     "feedback": "positive"
#                 }]
#             )
#             return JsonResponse({"status": "stored", "success": True})

#         elif feedback == "no":
#             print(f"🔁 Triggering re-generation for question: {question}")
#             return JsonResponse({
#                 "status": "regenerating",
#                 "success": True,
#                 "message": "Re-run the query on frontend"
#             })

#         return JsonResponse({"error": "Invalid feedback option"}, status=400)

#     except Exception as e:
#         print("❌ Error in feedback_view:", str(e))

#         return JsonResponse({"error": str(e)}, status=500)


#without doc id
# @csrf_exempt
# def feedback_view(request):
#     if request.method != "POST":
#         return JsonResponse({"error": "Invalid method"}, status=405)

#     try:
#         data = json.loads(request.body)
#         feedback = data.get("feedback")
#         question = data.get("question", "")
#         answer = data.get("answer", "")
#         sql = data.get("sql", "")
#         summary = data.get("summary", "")
#         recommendation = data.get("recommendation", "")
#         session_id = data.get("session_id", "")

#         if not question:
#             return JsonResponse({"error": "Missing question"}, status=400)

#         # ✅ Check if this question already exists in vector DB
#         try:
#             matches = vector_db.similarity_search(question, k=1)
#         except Exception as e:
#             print(f"⚠️ Search failed: {e}")
#             matches = []

#         if feedback == "yes":
#             if matches and matches[0].page_content.strip().lower() == question.strip().lower():
#                 # ✅ Update existing metadata (positive feedback)
#                 doc_id = matches[0].metadata.get("doc_id")
#                 if doc_id:
#                     vector_db.update_document(
#                         ids=[doc_id],
#                         documents=[Document(
#                             page_content=question,
#                             metadata={
#                                 "answer": answer,
#                                 "sql": sql,
#                                 "summary": summary,
#                                 "recommendation": recommendation,
#                                 "session_id": session_id,
#                                 "feedback": "positive"
#                             }
#                         )]
#                     )
#                     print(f"🔄 Updated existing doc {doc_id} with positive feedback")
#                 else:
#                     # fallback to add if no id
#                     vector_db.add_texts(
#                         texts=[question],
#                         metadatas=[{
#                             "answer": answer,
#                             "sql": sql,
#                             "summary": summary,
#                             "recommendation": recommendation,
#                             "session_id": session_id,
#                             "feedback": "positive"
#                         }]
#                     )
#                     print("➕ Inserted new doc (no ID found in existing)")
#             else:
#                 # ➕ Insert new doc if not found
#                 vector_db.add_texts(
#                     texts=[question],
#                     metadatas=[{
#                         "answer": answer,
#                         "sql": sql,
#                         "summary": summary,
#                         "recommendation": recommendation,
#                         "session_id": session_id,
#                         "feedback": "positive"
#                     }]
#                 )
#                 print("➕ Stored new doc with positive feedback")
#             return JsonResponse({"status": "stored/updated", "success": True})

#         elif feedback == "no":
#             if matches:
#                 doc_id = matches[0].metadata.get("doc_id")
#                 if doc_id:
#                     # ✅ Mark as negative
#                     vector_db.update_document(
#                         ids=[doc_id],
#                         documents=[Document(
#                             page_content=question,
#                             metadata={
#                                 "answer": answer,
#                                 "sql": sql,
#                                 "summary": summary,
#                                 "recommendation": recommendation,
#                                 "session_id": session_id,
#                                 "feedback": "negative"
#                             }
#                         )]
#                     )
#                     print(f"🔴 Marked doc {doc_id} as negative")
#                 else:
#                     print("⚠️ Could not update doc (no ID), keeping old one")
#             # Trigger regeneration on frontend
#             return JsonResponse({
#                 "status": "regenerating",
#                 "success": True,
#                 "message": "Re-run the query on frontend"
#             })

#         return JsonResponse({"error": "Invalid feedback option"}, status=400)

#     except Exception as e:
#         print("❌ Error in feedback_view:", str(e))
#         return JsonResponse({"error": str(e)}, status=500)
