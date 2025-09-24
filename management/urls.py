from django.urls import path
from . import views

urlpatterns = [
    # ---------------- LOGIN / LOGOUT ----------------
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ---------------- HOMEPAGES ----------------
    path('admin/home/', views.admin_home, name='admin_home'),
    path('user/home/', views.user_home, name='user_home'),

    # ---------------- MAINTENANCE (ADMIN ONLY) ----------------
    path('maintenance/', views.maintenance, name='maintenance'),
    path('maintenance/add_book/', views.add_book, name='add_book'),
    path('maintenance/update_book/', views.update_book, name='update_book'),
    path('maintenance/add_user/', views.add_user, name='add_user'),
    path('maintenance/update_user/', views.update_user, name='update_user'),

    # ---------------- REPORTS ----------------
    path('reports/', views.reports, name='reports'),

    # ---------------- TRANSACTIONS ----------------
    path('transactions/', views.transactions, name='transactions'),

    # Issue Book
    path('transactions/issue/', views.issue_book, name='issue_book'),
    path("issue-book/admin/", views.issue_book_admin, name="issue_book_admin"),
    path("issue-book/user/", views.issue_book_user, name="issue_book_user"),

    # Return Book
    path('transactions/return/', views.return_book, name='return_book'),

    # Fine Payment
    path('transactions/fine/', views.fine_payment, name='fine_payment'),
    path('transactions/fine/user/', views.user_fine_payment, name='user_fine_payment'),
    path('transactions/fine/admin-list/', views.admin_fines_list, name='admin_fines_list'),
    path('master/books/', views.master_books, name='master_books'),
    path('master/movies/', views.master_movies, name='master_movies'),

]
