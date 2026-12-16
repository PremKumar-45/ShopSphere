from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from .views import *

urlpatterns = [
    path('register/', register, name='register'),
    path('login/', login_, name='login_'),
    path('profile/', profile, name='profile'),
    path('logout/', logout_, name='logout_'),
    path('update/', update_profile, name='update'),
    path('reset/', reset_password, name='reset'),

    # ---- Forgot password (e-mails are printed in the terminal while EMAIL_BACKEND is the console backend)
    path('forgot-password/', auth_views.PasswordResetView.as_view(
        template_name='password_reset.html',
        success_url=reverse_lazy('password_reset_done')), name='password_reset'),
    path('forgot-password/sent/', auth_views.PasswordResetDoneView.as_view(
        template_name='password_reset_done.html'), name='password_reset_done'),
    path('forgot-password/confirm/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='password_reset_confirm.html',
        success_url=reverse_lazy('password_reset_complete')), name='password_reset_confirm'),
    path('forgot-password/complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='password_reset_complete.html'), name='password_reset_complete'),
]
