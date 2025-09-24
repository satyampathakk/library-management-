from django.db import models
from django.utils import timezone
from datetime import timedelta


# --------- Helpers for defaults (instead of lambdas) --------- #
def one_year_from_now():
    return timezone.now().date() + timedelta(days=365)

def two_weeks_from_now():
    return timezone.now().date() + timedelta(days=14)


# ---------------- USER ---------------- #

class User(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('user', 'User'),
    ]

    username = models.CharField(max_length=100, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)  # store plain password
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    is_active = models.BooleanField(default=True)

    # Removed hashing – store as plain text
    def set_password(self, raw_password):
        self.password = raw_password

    def check_password(self, raw_password):
        return self.password == raw_password

    def __str__(self):
        return f"{self.username} ({self.role})"


# ---------------- MEMBERSHIP ---------------- #

class Membership(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    membership_type = models.CharField(max_length=50, default="Standard")
    start_date = models.DateField(default=timezone.now)
    end_date = models.DateField(default=one_year_from_now)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} - {self.membership_type}"


# ---------------- CATEGORY ---------------- #

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


# ---------------- BOOK ---------------- #

class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)
    is_movie = models.BooleanField(default=False)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.title} by {self.author}"

    def is_available(self):
        return self.available_copies > 0


# ---------------- ISSUE BOOK ---------------- #

class IssueBook(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    issue_date = models.DateField(default=timezone.now)
    return_date = models.DateField(default=two_weeks_from_now)

    def __str__(self):
        return f"{self.book.title} issued to {self.user.username}"

    def calculate_fine(self):
        today = timezone.now().date()
        if today > self.return_date:
            overdue_days = (today - self.return_date).days
            return overdue_days * 10  # fine = 10 per day
        return 0


# ---------------- PENDING REQUEST ---------------- #

class PendingRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    request_date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")

    def __str__(self):
        return f"Request({self.status}) - {self.user.username} -> {self.book.title}"


# ---------------- FINE PAYMENT ---------------- #

class FinePayment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=6, decimal_places=2)
    paid_date = models.DateField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} paid {self.amount} on {self.paid_date}"
