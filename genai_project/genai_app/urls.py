from django.urls import path
from . import views  # single import to avoid import-time errors

from django.views.generic import RedirectView
from django.templatetags.static import static
from django.http import JsonResponse
from django.urls import path
from .views import upload_file, ask_qwen,get_session_info,connect_database,ask_questionpdf, upload_pdf, ask_questionbot,upload_pdfbot,ask_question,check_intent,ask_question_stream,inspect_chroma
from .views import inspect_general_chroma,refresh_session,check_session,submit_feedbackview
from genai_app.feedback.feedback_view import feedback_view 
from genai_app.report.report import generate_response_report
from django.views.generic import RedirectView
from django.templatetags.static import static
from . import views


app_name = "genai_app"

def api_index(_):
    return JsonResponse({
        "ok": True,
        "message": "API root",
        "endpoints": [
            "/api/ask_question_stream/",
            "/api/ask_question/",
            "/api/check_intent/",
        ],
    })

urlpatterns = [
    path('api/', api_index, name='api_index'),

    # ✅ keep your paths, but reference through `views.`
    path('upload/', upload_file, name='upload_file'),
    path('api/ask_qwen/', ask_qwen, name='ask_qwen'),
    path('session/', views.get_session_info, name='get_session_info'),
    path('api/upload_pdf/', views.upload_pdf),
    path('api/upload_pdfbot/', views.upload_pdfbot),
    path('api/ask/', views.ask_questionpdf),
    path('api/askbot/', views.ask_questionbot),
    path('api/connect_database/', views.connect_database, name='connect_database'),
    path('api/ask_question/', views.ask_question, name='ask_question'),
    path('api/check_intent/', views.check_intent, name='check_intent'),
    path("api/feedbackcheck/", feedback_view),
    path("api/generate_response_report/", generate_response_report),
    

    path('api/ask_question_stream/', views.ask_question_stream, name='ask_question_stream'),

    path("api/inspect_chroma/", views.inspect_chroma, name="inspect_chroma"),
    path("api/inspect_general_chroma/", views.inspect_general_chroma, name="inspect_general_chroma"),
    path("favicon.ico", RedirectView.as_view(url=static("favicon.ico"))),
    path('api/register/', views.register_view, name='register'),
    path('api/login/', views.login_view, name='login'),
    path('api/logout/', views.logout_view, name='logout'),
    path('api/profile/', views.user_profile_view, name='profile'),
    path('api/refresh/', views.refresh_token_view, name='refresh'),
    path('api/refresh_session/', views.refresh_session, name='refresh_session'),
    path('api/check_session/', views.check_session, name='check_session'),


    path('api/sessions/list/', views.list_user_sessions, name='list_user_sessions'),
    path('api/sessions/delete/', views.delete_user_session, name='delete_user_session'),
    path('api/sessions/logout-all/', views.logout_all_sessions, name='logout_all_sessions'),
    path('api/sessions/health/', views.session_health_check, name='session_health_check'),
    path('api/sessions/info/', views.get_session_info, name='get_session_info'),

    path('api/feedback/', views.submit_feedbackview, name='submit_feedback'),
    
    # ✅ OPTIONAL: Corpus stats
    path('api/corpus/stats/', views.get_corpus_stats, name='corpus_stats'),
]
