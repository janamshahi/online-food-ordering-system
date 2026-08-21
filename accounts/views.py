from django.contrib.auth import logout
from django.shortcuts import redirect
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from .models import Customer
from django.contrib.auth.models import User
from django.contrib.auth import logout
from django.contrib.messages import get_messages

def logout_view(request):
    list(get_messages(request))
    logout(request)
    return redirect('login')

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        role = request.POST.get("role")
        user = authenticate(
            request,
            username=username,
            password=password
        )
        if user is None:
            messages.error(request, "Invalid username or password.")
            return redirect("login")
        try:
            customer = Customer.objects.get(user=user)
        except Customer.DoesNotExist:
            messages.error(request, "User profile not found.")
            return redirect("login")
        if customer.role != role:
            messages.error(
                request,
                "You selected the wrong login role."
            )

            return redirect("login")
        login(request, user)
        if customer.role == "admin":
            return redirect("dashboard")
        return redirect("home")
    return render(request, "accounts/login.html")




def register(request):
    if request.method == "POST":
        first_name = request.POST["first_name"]
        last_name = request.POST["last_name"]
        username = request.POST["username"]
        email = request.POST["email"]
        phone = request.POST["phone"]
        address = request.POST["address"]
        password = request.POST["password"]
        confirm_password = request.POST["confirm_password"]

        if password != confirm_password:

            messages.error(request, "Passwords do not match.")

            return redirect("register")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect("register")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return redirect("register")
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        Customer.objects.create(
            user=user,
            phone=phone,
            address=address,
            role="customer",
        )
        messages.success(request, "Registration successful.")
        return redirect("login")
    return render(request, "accounts/register.html")


from django.shortcuts import render
from menu.models import Menu, Category

def home(request):
    context = {
        "foods": Menu.objects.filter(is_available=True),
        "categories": Category.objects.all(),
    }
    return render(request, "home.html", context)


from django.contrib.auth.decorators import login_required
@login_required
def profile(request):

    customer = Customer.objects.get(
        user=request.user
    )

    context = {
        "customer": customer,
    }

    return render(
        request,
        "accounts/profile.html",
        context
    )