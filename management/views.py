from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.utils import timezone
from datetime import timedelta
from functools import wraps
from django.contrib import messages

from .models import User, Book, IssueBook, FinePayment, Membership, PendingRequest, Category


# =========================
# LOGIN REQUIRED DECORATOR
# =========================
def login_required(role=None):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user_id = request.session.get('user_id')
            user_role = request.session.get('role')
            if not user_id:
                return redirect('login')
            if role and user_role != role:
                return HttpResponse("Unauthorized", status=403)
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


# =========================
# LOGIN / LOGOUT
# =========================
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        try:
            user = User.objects.get(username=username)
            if not user.check_password(password):
                raise User.DoesNotExist
            request.session['user_id'] = user.id
            request.session['username'] = user.username
            request.session['role'] = user.role
            if user.role == "admin":
                return redirect("admin_home")
            else:
                return redirect("user_home")
        except User.DoesNotExist:
            return render(request, "login.html", {"error": "Invalid credentials"})
    return render(request, "login.html")


def logout_view(request):
    request.session.flush()
    return redirect('login')


# =========================
# HOMEPAGES
# =========================
@login_required(role='admin')
def admin_home(request):
    return render(request, "admin_home.html")


@login_required()
def user_home(request):
    return render(request, "user_home.html")


# =========================
# MAINTENANCE (ADMIN ONLY)
# =========================
@login_required(role='admin')
def maintenance(request):
    return render(request, "maintenance.html")


@login_required(role='admin')
def add_book(request):
    if request.method == "POST":
        title = request.POST.get("book_name")
        author = request.POST.get("author")
        category_id = request.POST.get("category")
        total_copies = int(request.POST.get("total_copies", 1))
        is_movie = request.POST.get("is_movie") == "on"

        category = Category.objects.filter(id=category_id).first() if category_id else None

        if not (title and author):
            return render(request, "add_book.html", {"error": "All fields are mandatory"})

        Book.objects.create(
            title=title,
            author=author,
            category=category,
            total_copies=total_copies,
            available_copies=total_copies,
            is_movie=is_movie
        )
        messages.success(request, f"Book '{title}' added successfully!")
        return redirect("maintenance")

    categories = Category.objects.all()
    return render(request, "add_book.html", {"categories": categories})


@login_required(role='admin')
def update_book(request):
    books = Book.objects.all()
    categories = Category.objects.all()
    if request.method == "POST":
        book_id = request.POST.get("book_id")
        new_name = request.POST.get("book_name")
        new_author = request.POST.get("author")
        category_id = request.POST.get("category")
        total_copies = request.POST.get("total_copies")
        is_movie = request.POST.get("is_movie") == "on"

        try:
            book = Book.objects.get(id=book_id)
            if new_name:
                book.title = new_name
            if new_author:
                book.author = new_author
            if category_id:
                book.category = Category.objects.get(id=category_id)
            if total_copies:
                diff = int(total_copies) - book.total_copies
                book.total_copies = int(total_copies)
                book.available_copies += diff  # adjust available copies accordingly
            book.is_movie = is_movie
            book.save()
            messages.success(request, f"Book ID {book_id} updated successfully!")
            return redirect("maintenance")
        except Book.DoesNotExist:
            return render(request, "update_book.html", {"error": "Book not found", "books": books, "categories": categories})

    return render(request, "update_book.html", {"books": books, "categories": categories})


@login_required(role='admin')
def add_user(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        role = request.POST.get("role", "user")

        if not (name and email and password):
            return render(request, "add_user.html", {"error": "All fields are mandatory"})

        try:
            user = User(username=name, email=email, role=role)
            user.set_password(password)
            user.save()
            messages.success(request, f"User '{name}' added successfully!")
            return redirect("maintenance")
        except Exception as e:
            return render(request, "add_user.html", {"error": str(e)})

    return render(request, "add_user.html")


@login_required(role='admin')
def update_user(request):
    users = User.objects.all()
    if request.method == "POST":
        user_id = request.POST.get("user_id")
        new_name = request.POST.get("name")
        new_role = request.POST.get("role")
        try:
            user = User.objects.get(id=user_id)
            if new_name:
                user.username = new_name
            if new_role:
                user.role = new_role
            user.save()
            messages.success(request, f"User ID {user_id} updated successfully!")
            return redirect("maintenance")
        except User.DoesNotExist:
            return render(request, "update_user.html", {"error": "User not found", "users": users})

    return render(request, "update_user.html", {"users": users})


# =========================
# REPORTS
# =========================
@login_required()
def reports(request):
    data = {
        "active_issues": IssueBook.objects.count(),
        "overdue_returns": sum(1 for issue in IssueBook.objects.all() if issue.calculate_fine() > 0),
        "total_books": Book.objects.count(),
    }
    return render(request, "reports.html", {"data": data})


# =========================
# TRANSACTIONS
# =========================
@login_required()
def transactions(request):
    return render(request, "transactions.html")

@login_required()
def return_book(request):
    # Get current user from session
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect("login")

    user = User.objects.get(id=user_id)

    # Get all active issues for this user
    transactions = IssueBook.objects.filter(user=user)

    if request.method == "POST":
        book_id = request.POST.get("book_id")
        try:
            issue = IssueBook.objects.get(user=user, book_id=book_id)
        except IssueBook.DoesNotExist:
            return render(request, "return_book.html", {"error": "No active issue for this book", "transactions": transactions})

        fine = issue.calculate_fine()
        request.session['return_issue_id'] = issue.id
        request.session['fine_amount'] = fine
        return redirect("fine_payment")

    return render(request, "return_book.html", {"transactions": transactions})

# ---------------------
# Redirect to fine page
# ---------------------
@login_required()
def fine_payment(request):
    role = request.session.get("role")
    if role == "admin":
        return redirect("admin_fines_list")  # updated to new view
    else:
        return redirect("user_fine_payment")


# ---------------------
# User Fine Payment
# ---------------------
@login_required()
def user_fine_payment(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect("login")

    user = User.objects.get(id=user_id)
    # Only issues for this user where fine > 0
    transactions = [issue for issue in IssueBook.objects.filter(user=user) if issue.calculate_fine() > 0]

    if request.method == "POST":
        issue_id = request.POST.get("issue_id")
        remarks = request.POST.get("remarks", "")
        fine_paid = request.POST.get("fine_paid")
        issue = get_object_or_404(IssueBook, id=issue_id, user=user)
        fine_amount = issue.calculate_fine()

        if fine_amount > 0 and fine_paid != "on":
            messages.error(request, "Please mark the fine as paid to proceed.")
            return redirect("user_fine_payment")

        if fine_amount > 0:
            FinePayment.objects.create(user=user, amount=fine_amount, remarks=remarks)

        issue.book.available_copies += 1
        issue.book.save()
        issue.delete()
        messages.success(request, "Fine cleared successfully!")
        return redirect("user_home")

    return render(request, "user_fine_payment.html", {"transactions": transactions})


# ---------------------
# Admin Fine Payment
# ---------------------
# ---------------------
# Admin Fine Payment
# ---------------------
@login_required()
def admin_fine_payment(request):
    if request.session.get('role') != "admin":
        return redirect("user_home")

    # All users who have fines
    defaulters = [issue for issue in IssueBook.objects.all() if issue.calculate_fine() > 0]

    if request.method == "POST":
        issue_id = request.POST.get("issue_id")
        remarks = request.POST.get("remarks", "")
        fine_paid = request.POST.get("fine_paid")
        issue = get_object_or_404(IssueBook, id=issue_id)
        fine_amount = issue.calculate_fine()

        if fine_amount > 0 and fine_paid != "on":
            messages.error(request, "Please mark the fine as paid to proceed.")
            return redirect("admin_fine_payment")

        if fine_amount > 0:
            FinePayment.objects.create(user=issue.user, amount=fine_amount, remarks=remarks)

        issue.book.available_copies += 1
        issue.book.save()
        issue.delete()
        messages.success(request, f"Fine cleared for {issue.user.username}")
        return redirect("admin_fine_payment")

    return render(request, "admin_fine_payment.html", {"defaulters": defaulters})


@login_required()
def issue_book(request):
    """
    Redirect users to the appropriate Issue Book page
    based on their role.
    """
    role = request.session.get('role')
    if role == "admin":
        return redirect("issue_book_admin")
    else:
        return redirect("issue_book_user")

@login_required()
def issue_book_admin(request):
    # Use session to check role
    if request.session.get('role') != "admin":
        return redirect("user_home")

    today = timezone.now().date()
    default_return = today + timedelta(days=15)
    users = User.objects.all()
    books = Book.objects.filter(available_copies__gt=0)

    if request.method == "POST":
        username = request.POST.get("username")
        book_id = request.POST.get("book_id")
        return_date = request.POST.get("return_date")

        try:
            user = User.objects.get(username=username)
            book = Book.objects.get(id=book_id, available_copies__gt=0)
        except (User.DoesNotExist, Book.DoesNotExist):
            return render(request, "issue_book_admin.html", {
                "error": "User or Book not found",
                "users": users,
                "books": books,
                "today": today,
                "default_return": default_return
            })

        return_date = timezone.datetime.strptime(return_date, "%Y-%m-%d").date() if return_date else default_return

        if return_date > default_return:
            return render(request, "issue_book_admin.html", {
                "error": "Return date cannot exceed 15 days",
                "users": users,
                "books": books,
                "today": today,
                "default_return": default_return
            })

        IssueBook.objects.create(user=user, book=book, return_date=return_date)
        book.available_copies -= 1
        book.save()
        messages.success(request, f"Book '{book.title}' issued to {user.username}")
        return redirect("transactions")

    return render(request, "issue_book_admin.html", {
        "users": users,
        "books": books,
        "today": today,
        "default_return": default_return
    })


from django.db.models import Q


@login_required()
def issue_book_user(request):
    if request.session.get('role') != "user":
        return redirect("admin_home")

    today = timezone.now().date()
    default_return = today + timedelta(days=15)
    query = request.GET.get("q", "")  # search query

    # FILTER BOOKS for search (GET)
    books = Book.objects.filter(available_copies__gt=0)
    if query:
        books = books.filter(title__icontains=query)

    if request.method == "POST":
        book_id = request.POST.get("book_id")
        return_date = request.POST.get("return_date")

        try:
            book = Book.objects.get(id=book_id, available_copies__gt=0)
        except Book.DoesNotExist:
            return render(request, "issue_book_user.html", {
                "error": "Book not available",
                "books": books,
                "today": today,
                "default_return": default_return,
                "query": query
            })

        return_date = timezone.datetime.strptime(return_date, "%Y-%m-%d").date() if return_date else default_return

        if return_date > default_return:
            return render(request, "issue_book_user.html", {
                "error": "Return date cannot exceed 15 days",
                "books": books,
                "today": today,
                "default_return": default_return,
                "query": query
            })

        user_id = request.session.get('user_id')
        user = User.objects.get(id=user_id)

        IssueBook.objects.create(user=user, book=book, return_date=return_date)
        book.available_copies -= 1
        book.save()
        messages.success(request, f"Book '{book.title}' issued to you")
        return redirect("user_home")

    # Render template for GET
    return render(request, "issue_book_user.html", {
        "books": books,
        "today": today,
        "default_return": default_return,
        "query": query
    })

@login_required(role="admin")
def admin_fines_list(request):
    """
    Display all users with pending fines and allow admin to mark them as paid.
    """
    # Aggregate fines per user
    users_with_fines = IssueBook.objects.all()
    data = {}

    for issue in users_with_fines:
        fine = issue.calculate_fine()
        if fine > 0:
            if issue.user.id not in data:
                data[issue.user.id] = {
                    "user": issue.user,
                    "total_fine": 0,
                    "issues": []
                }
            data[issue.user.id]["total_fine"] += fine
            data[issue.user.id]["issues"].append(issue)

    if request.method == "POST":
        user_id = request.POST.get("user_id")
        if not user_id:
            return HttpResponse("Invalid request")

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            messages.error(request, "User not found")
            return redirect("admin_fines_list")

        # Mark all fines for this user as paid
        user_issues = IssueBook.objects.filter(user=user)
        for issue in user_issues:
            fine_amount = issue.calculate_fine()
            if fine_amount > 0:
                # Record fine payment
                FinePayment.objects.create(user=user, amount=fine_amount)

                # Return the book
                issue.book.available_copies += 1
                issue.book.save()

                # Remove the issue record
                issue.delete()

        messages.success(request, f"All fines cleared for {user.username}")
        return redirect("admin_fines_list")

    return render(request, "admin_fines_list.html", {"users_with_fines": data.values()})

@login_required()
def master_books(request):
    """
    Display all books (excluding movies) in a master record.
    """
    books = Book.objects.filter(is_movie=False).order_by('title')
    return render(request, "master_books.html", {"books": books})


@login_required()
def master_movies(request):
    """
    Display all movies in a master record.
    """
    movies = Book.objects.filter(is_movie=True).order_by('title')
    return render(request, "master_movies.html", {"movies": movies})
