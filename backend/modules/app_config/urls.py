from django.urls import path

from modules.app_config.views import AppConfigView

urlpatterns = [
    path('config', AppConfigView.as_view(), name='app-config'),
]
