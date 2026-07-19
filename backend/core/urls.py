from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.HealthView.as_view()),
    path("categories/", views.CategoryListView.as_view()),
    path("webinars/", views.WebinarListView.as_view()),
    path("webinars/<str:slug>/", views.WebinarDetailView.as_view()),
    path("webinars/<str:slug>/reviews/", views.WebinarReviewsView.as_view()),
    path("webinars/<str:slug>/register/", views.WebinarRegisterView.as_view()),
    path("webinars/<str:slug>/meeting-link/", views.MeetingLinkView.as_view()),
    path("webinars/<str:slug>/review/", views.ReviewCreateView.as_view()),
    path("organizers/<int:pk>/", views.OrganizerPublicView.as_view()),

    path("auth/register/", views.RegisterView.as_view()),
    path("auth/login/", views.LoginView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    path("auth/password-reset/", views.PasswordResetView.as_view()),
    path("auth/password-reset/confirm/", views.PasswordResetConfirmView.as_view()),

    path("me/registrations/", views.MyRegistrationsView.as_view()),

    path("organizer/webinars/", views.OrganizerWebinarListCreateView.as_view()),
    path("organizer/webinars/<int:pk>/", views.OrganizerWebinarDetailView.as_view()),
    path("organizer/webinars/<int:pk>/registrations/", views.OrganizerRegistrationsView.as_view()),
    path("organizer/webinars/<int:pk>/send-link/", views.OrganizerSendLinkView.as_view()),
    path("organizer/webinars/<int:pk>/<str:action>/", views.OrganizerWebinarActionView.as_view()),
]
