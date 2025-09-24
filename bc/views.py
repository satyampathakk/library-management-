from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.utils import timezone
from datetime import timedelta
from .models import User, Book, Transaction
from django.contrib import messages
from django.db.models import Count, Q

# =========================
# LOGIN
# =========================
def login_view(request):
    """
    Login using DB User model.
    """
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            user = User.objects.get(username=username, password=password)  # TODO: hash later
            if user.role == "admin":
                return redirect("admin_home")
            else:
                return redirect("user_home")
        except User.DoesNotExist:
            return render(request, "login.html", {"error": "Invalid credentials"})

    return render(request, "login.html")


# =========================
# HOMEPAGES
# =========================
def admin_home(request):
    return render(request, "admin_home.html")


def user_home(request):
    return render(request, "user_home.html")


# =========================
# MAINTENANCE (ADMIN ONLY)
# =========================
def maintenance(request):
    return render(request, "maintenance.html")


def add_book(request):
    """
    Add book into DB.
    """
    if request.method == "POST":
        title = request.POST.get("book_name")
        author = request.POST.get("author")

        if not (title and author):
            return render(request, "add_book.html", {"error": "All fields are mandatory"})

        Book.objects.create(title=title, author=author)
        messages.success(request, f"Book '{title}' added successfully!")
        return redirect("maintenance")

    return render(request, "add_book.html")


def update_book(request):
    """
    Update book details in DB.
    """
    if request.method == "POST":
        book_id = request.POST.get("book_id")
        new_name = request.POST.get("book_name")

        try:
            book = Book.objects.get(id=book_id)
            if new_name:
                book.title = new_name
            book.save()
            messages.success(request, f"Book ID {book_id} updated successfully!")
        except Book.DoesNotExist:
            return render(request, "update_book.html", {"error": "Book not found"})

        return redirect("maintenance")

    return render(request, "update_book.html")


def add_user(request):
    """
    Add a new user into DB.
    """
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        role = request.POST.get("role", "user")

        if not (name and email and password):
            return render(request, "add_user.html", {"error": "All fields are mandatory"})

        try:
            User.objects.create(username=name, email=email, password=password, role=role)
            messages.success(request, f"User '{name}' added successfully!")
        except Exception as e:
            return render(request, "add_user.html", {"error": str(e)})

        return redirect("maintenance")

    return render(request, "add_user.html")


def update_user(request):
    """
    Update existing user.
    """
    if request.method == "POST":
        user_id = request.POST.get("user_id")
        new_name = request.POST.get("name")

        try:
            user = User.objects.get(id=user_id)
            if new_name:
                user.username = new_name
            user.save()
            messages.success(request, f"User ID {user_id} updated successfully!")
        except User.DoesNotExist:
            return render(request, "update_user.html", {"error": "User not found"})

        return redirect("maintenance")

    return render(request, "update_user.html")


# =========================
# REPORTS
# =========================
def reports(request):
    """
    Show summary from DB.
    """
    data = {
        "active_issues": Transaction.objects.filter(return_date__isnull=True).count(),
        "overdue_returns": Transaction.objects.filter(
            return_date__isnull=True,
            issue_date__lt=timezone.now().date() - timedelta(days=15)
        ).count(),
        "total_books": Book.objects.count(),
    }
    return render(request, "reports.html", {"data": data})


# =========================
# TRANSACTIONS
# =========================
def transactions(request):
    return render(request, "transactions.html")


def issue_book(request):
    """
    Issue a book to a user.
    """
    today = timezone.now().date()
    default_return = today + timedelta(days=15)

    if request.method == "POST":
        username = request.POST.get("username")
        book_id = request.POST.get("book_id")
        return_date = request.POST.get("return_date")

        try:
            user = User.objects.get(username=username)
            book = Book.objects.get(id=book_id, available=True)
        except User.DoesNotExist:
            return render(request, "issue_book.html", {"error": "User not found"})
        except Book.DoesNotExist:
            return render(request, "issue_book.html", {"error": "Book not available"})

        # Ensure valid return date
        if return_date:
            return_date = timezone.datetime.strptime(return_date, "%Y-%m-%d").date()
            if return_date > default_return:
                return render(request, "issue_book.html", {"error": "Return date cannot exceed 15 days"})

        Transaction.objects.create(user=user, book=book, return_date=return_date)
        book.available = False
        book.save()

        messages.success(request, f"Book '{book.title}' issued to {user.username}")
        return redirect("transactions")

    return render(request, "issue_book.html", {"today": today, "default_return": default_return})


def return_book(request):
    """
    Return a book.
    """
    if request.method == "POST":
        book_id = request.POST.get("book_id")

        try:
            transaction = Transaction.objects.get(book_id=book_id, return_date__isnull=True)
        except Transaction.DoesNotExist:
            return render(request, "return_book.html", {"error": "No active transaction for this book"})

        # Calculate fine if overdue
        due_date = transaction.issue_date + timedelta(days=15)
        fine = 0
        if timezone.now().date() > due_date:
            fine = (timezone.now().date() - due_date).days * 10  # ₹10 per day

        transaction.fine = fine
        transaction.save()

        return redirect("fine_payment")

    return render(request, "return_book.html")


def fine_payment(request):
    """
    Handle fine payment.
    """
    transaction = Transaction.objects.filter(return_date__isnull=True).last()  # demo: pick latest pending
    if not transaction:
        return HttpResponse("No pending transactions")

    if request.method == "POST":
        fine_paid = request.POST.get("fine_paid")
        if fine_paid != "on" and transaction.fine > 0:
            return render(request, "fine_payment.html", {"error": "Please pay fine", "fine": transaction.fine})

        transaction.return_date = timezone.now().date()
        transaction.book.available = True
        transaction.book.save()
        transaction.save()

        return HttpResponse("Book returned and fine cleared successfully!")

    return render(request, "fine_payment.html", {"fine": transaction.fine})
